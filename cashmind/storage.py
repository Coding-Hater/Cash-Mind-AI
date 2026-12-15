"""Local SQLite store, one isolated ledger per user."""
import hashlib
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .domain import DEMO_DATE, Transaction

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
 id INTEGER PRIMARY KEY,
 name TEXT NOT NULL,
 email TEXT UNIQUE,
 password TEXT,
 balance INTEGER NOT NULL,
 demo INTEGER NOT NULL DEFAULT 0,
 revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS sessions (
 digest TEXT PRIMARY KEY,
 owner INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS ledger (
 id INTEGER PRIMARY KEY,
 owner INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('in','out')),
 party TEXT NOT NULL, category TEXT NOT NULL,
 amount INTEGER NOT NULL CHECK(amount > 0),
 issued TEXT NOT NULL, due TEXT NOT NULL, paid TEXT
);
CREATE INDEX IF NOT EXISTS owned ON ledger(owner);
"""
TTL = 7 * 86400


@contextmanager
def db():
    path = Path(os.environ.get("CASHMIND_DB", "data/cashmind.sqlite3"))
    path.parent.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    with db() as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                         n=2**15, r=8, p=1, maxmem=64 * 1024**2)
    return salt + "." + key.hex()


def start_session(conn, owner, old):
    token = secrets.token_urlsafe(32)
    conn.execute("DELETE FROM sessions WHERE expires<=? OR digest=?", (time.time(), digest(old)))
    conn.execute("INSERT INTO sessions VALUES (?,?,?)", (digest(token), owner, int(time.time())+TTL))
    conn.execute("DELETE FROM accounts WHERE demo=1 AND id NOT IN (SELECT owner FROM sessions)")
    return token


def as_of(user):
    return DEMO_DATE if user["demo"] else datetime.now(timezone(timedelta(hours=7))).date()


def load_rows(conn, owner):
    result = []
    for row in conn.execute("SELECT id,kind,party,category,amount,issued,due,paid FROM ledger WHERE owner=? ORDER BY id", (owner,)):
        fields = dict(row)
        key = fields.pop("id")
        result.append((key, Transaction(**fields)))
    return result


def add(conn, owner, items):
    conn.executemany("INSERT INTO ledger(owner,kind,party,category,amount,issued,due,paid) "
                     "VALUES(:owner,:kind,:party,:category,:amount,:issued,:due,:paid)",
                     (dict(owner=owner, **item.model_dump(mode="json")) for item in items))
