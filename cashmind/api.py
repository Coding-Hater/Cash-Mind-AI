import csv
import io
import os
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError

from . import storage as store
from .domain import Input, Name, MAX_ROWS, Transaction, Plan, sample
from .forecast import snapshot
from .advisor import answer

WEB = Path(__file__).with_name("web")
COOKIE = "cm_session"
COLUMNS = list(Transaction.model_fields)
attempts = defaultdict(deque)
rate_lock = Lock()


@asynccontextmanager
async def lifespan(app):
    store.init()
    yield


app = FastAPI(title="CashMind AI", version="1.0", lifespan=lifespan, redoc_url=None)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in {"GET", "HEAD"}:
        origin = request.headers.get("origin")
        if (origin and urlsplit(origin).netloc != request.headers.get("host")) or request.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Yêu cầu khác nguồn."}, 403)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Cần gửi JSON."}, 415)
        if int(request.headers.get("content-length", 0)) > 2_000_000:
            return JSONResponse({"detail": "Dữ liệu quá lớn."}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path != "/docs":
        response.headers["Content-Security-Policy"] = ("default-src 'self'; object-src 'none'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    return response


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Kiểm tra lại các trường, ngày và số tiền."})


class Credentials(Input):
    email: str = Field(min_length=5, max_length=150, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=128)


class Register(Credentials):
    name: Name
    balance: int = Field(ge=-10**13, le=10**13)


class ImportFile(Input):
    content: str = Field(max_length=1_500_000)


class Question(Input):
    text: str = Field(min_length=1, max_length=500)
    days: int = 30


class Balance(Input):
    balance: int = Field(ge=-10**13, le=10**13)


def throttle(request):
    host = request.client.host if request.client else "local"
    now = time.monotonic()
    with rate_lock:
        recent = attempts[host]
        while recent and now - recent[0] > 60:
            recent.popleft()
        if len(recent) >= 20:
            raise HTTPException(429, "Thử lại sau một phút.")
        recent.append(now)


def user(request: Request):
    token = request.cookies.get(COOKIE, "")
    with store.db() as conn:
        row = conn.execute("SELECT a.id, name, balance, demo, revision FROM accounts a "
                           "JOIN sessions s ON a.id=s.owner WHERE digest=? AND expires>?",
                           (store.digest(token), time.time())).fetchone()
    if not row:
        raise HTTPException(401, "Vui lòng đăng nhập.")
    return dict(row)


def session(conn, request, response, owner):
    token = store.start_session(conn, owner, request.cookies.get(COOKIE, ""))
    response.set_cookie(COOKIE, token, max_age=store.TTL, httponly=True, samesite="strict",
                        secure=os.getenv("CASHMIND_HTTPS") == "1")
    return {"ok": True}


@app.post("/api/demo")
def demo(request: Request, response: Response):
    throttle(request)
    with store.db() as conn:
        key = conn.execute("INSERT INTO accounts(name,balance,demo) VALUES(?,?,1)",
                           ("Công ty An Nhiên", 132_000_000)).lastrowid
        store.add(conn, key, sample())
        return session(conn, request, response, key)


@app.post("/api/register")
def register(data: Register, request: Request, response: Response):
    throttle(request)
    hashed = store.hash_password(data.password)
    with store.db() as conn:
        try:
            key = conn.execute("INSERT INTO accounts(name,email,password,balance) VALUES(?,?,?,?)",
                               (data.name, data.email.casefold(), hashed, data.balance)).lastrowid
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Email đã được sử dụng.")
        return session(conn, request, response, key)


@app.post("/api/login")
def login(data: Credentials, request: Request, response: Response):
    throttle(request)
    with store.db() as conn:
        row = conn.execute("SELECT id,password FROM accounts WHERE email=?", (data.email.casefold(),)).fetchone()
        actual = store.hash_password(data.password, row["password"].split(".")[0] if row else None)
        if not row or not secrets.compare_digest(actual, row["password"]):
            raise HTTPException(401, "Email hoặc mật khẩu không đúng.")
        return session(conn, request, response, row["id"])


@app.post("/api/logout")
def logout(request: Request, response: Response, account=Depends(user)):
    with store.db() as conn:
        conn.execute("DELETE FROM sessions WHERE digest=?", (store.digest(request.cookies[COOKIE]),))
        if account["demo"]:
            conn.execute("DELETE FROM accounts WHERE id=?", (account["id"],))
    response.delete_cookie(COOKIE)
    return {"ok": True}


def read(account):
    with store.db() as conn:
        conn.execute("BEGIN")
        current = conn.execute("SELECT revision FROM accounts WHERE id=?", (account["id"],)).fetchone()
        if not current or current[0] != account["revision"]:
            raise HTTPException(409, "Sổ đã thay đổi. Vui lòng tải lại.")
        return store.load_rows(conn, account["id"])


def update(conn, account, request, change=0):
    version = request.headers.get("if-match")
    if version != str(account["revision"]):
        raise HTTPException(409, "Sổ đã thay đổi. Vui lòng tải lại.")
    cursor = conn.execute("UPDATE accounts SET revision=revision+1, balance=balance+? "
                          "WHERE id=? AND revision=?", (change, account["id"], account["revision"]))
    if not cursor.rowcount:
        raise HTTPException(409, "Sổ đã thay đổi. Vui lòng tải lại.")


@app.get("/api/state")
def state(account=Depends(user)):
    at = store.as_of(account)
    rows = read(account)
    return {"account": dict(account, date=at),
            "rows": [dict(id=key, **row.model_dump()) for key, row in rows]}


@app.post("/api/forecast")
def forecast(plan: Plan, account=Depends(user)):
    return dict(revision=account["revision"],
                **snapshot(read(account), store.as_of(account), account["balance"], plan))


@app.post("/api/ask")
def ask(data: Question, account=Depends(user)):
    if data.days not in (7, 30, 90):
        raise HTTPException(422, "Kỳ dự báo không hợp lệ.")
    return {"reply": answer(data.text, read(account), store.as_of(account), account["balance"], data.days)}


@app.put("/api/balance")
def balance(data: Balance, request: Request, account=Depends(user)):
    with store.db() as conn:
        update(conn, account, request, data.balance - account["balance"])
    return {"ok": True}


def append(items, request, account):
    with store.db() as conn:
        update(conn, account, request)
        size = conn.execute("SELECT count(*) FROM ledger WHERE owner=?", (account["id"],)).fetchone()[0]
        if not items or size + len(items) > MAX_ROWS:
            raise HTTPException(422, f"Sổ phải có dữ liệu và tối đa {MAX_ROWS} dòng.")
        store.add(conn, account["id"], items)
    return {"added": len(items)}


@app.post("/api/ledger")
def create(data: Transaction, request: Request, account=Depends(user)):
    try:
        data.check_at(store.as_of(account))
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return append([data], request, account)


@app.post("/api/import")
def import_file(data: ImportFile, request: Request, account=Depends(user)):
    reader = csv.DictReader(io.StringIO(data.content.lstrip("\ufeff")), strict=True)
    items = []
    try:
        if reader.fieldnames != COLUMNS:
            raise HTTPException(422, "Tiêu đề CSV cần đúng mẫu " + ",".join(COLUMNS))
        for row in reader:
            if len(items) >= MAX_ROWS or None in row or None in row.values():
                raise ValueError
            row["paid"] = row["paid"] or None
            item = Transaction(**row)
            item.check_at(store.as_of(account))
            items.append(item)
    except (csv.Error, ValueError, ValidationError):
        raise HTTPException(422, f"Dữ liệu sai ở dòng {reader.line_num}. Chưa nhập dòng nào.")
    return append(items, request, account)


@app.get("/api/export")
def export(account=Depends(user)):
    file = io.StringIO()
    writer = csv.DictWriter(file, fieldnames=COLUMNS)
    writer.writeheader()
    for _, item in read(account):
        line = item.model_dump(mode="json")
        for key in ["category", "party"]:
            if line[key].startswith(("=", "+", "-", "@")):
                line[key] = "'" + line[key]
        writer.writerow(line)
    return Response("\ufeff" + file.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=cashmind.csv"})


@app.post("/api/ledger/{key}/pay")
def pay(key: int, request: Request, account=Depends(user)):
    with store.db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM ledger WHERE id=? AND owner=? AND paid IS NULL",
                           (key, account["id"])).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy khoản đang mở.")
        update(conn, account, request, row["amount"] * (1 if row["kind"] == "in" else -1))
        conn.execute("UPDATE ledger SET paid=? WHERE id=?", (store.as_of(account).isoformat(), key))
    return {"ok": True}


@app.delete("/api/ledger/{key}")
def delete(key: int, request: Request, account=Depends(user)):
    with store.db() as conn:
        update(conn, account, request)
        if not conn.execute("DELETE FROM ledger WHERE id=? AND owner=?", (key, account["id"])).rowcount:
            raise HTTPException(404, "Không tìm thấy giao dịch.")
    return {"ok": True}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/static", StaticFiles(directory=WEB), name="static")
