"""Bounded Vietnamese Q&A. No third-party AI service, external requests or SQL."""
import re
import unicodedata
from .domain import Plan
from .forecast import snapshot


def money(n):
    return f"{n:,}".replace(",", ".") + " ₫"


def when(d):
    return d.strftime("%d/%m/%Y")


def answer(question, rows, today, balance, days):
    normalized = unicodedata.normalize("NFD", question.casefold()).replace("đ", "d")
    q = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    match = re.search(r"(?:chi|mua|dau tu|nhap hang)\s+(\d{1,6})\s*(trieu|tr|ty)\b", q)
    if match:
        value = int(match[1]) * (10**9 if match[2] == "ty" else 10**6)
        if not 0 < value <= 10**12:
            return "Hãy thử một khoản chi từ 1 triệu đến 1.000 tỷ đồng."
        result = snapshot(rows, today, balance, Plan(days=days, cost=value))
        c = result["case"]
        return (f"Nếu chi {money(value)} ngày mai, tỷ lệ kịch bản có số dư âm trong {days} ngày "
                f"thay đổi từ {result['base']['risk']}% lên {c['risk']}%. "
                f"Số dư trung bình thấp nhất là {money(c['minimum'])} vào {when(c['low_date'])}.")
    data = snapshot(rows, today, balance, Plan(days=days))
    base = data["base"]
    if any(phrase in q for phrase in ["qua han", "cham", "tre", "no", "khach"]):
        overdue = [x for x in data["upcoming"] if x["kind"] == "in" and x["overdue"]]
        overdue.sort(key=lambda x: -x["amount"])
        if not overdue:
            return "Sổ hiện tại không có khoản phải thu quá hạn."
        top = " · ".join(f"{x['party']} ({money(x['amount'])})" for x in overdue[:3])
        return f"Có {len(overdue)} khoản thu quá hạn, tổng {money(sum(x['amount'] for x in overdue))}. Lớn nhất gồm {top}."
    if "luong" in q:
        payroll = [x for x in data["upcoming"] if x["kind"]=="out"
                   and "lương" in (x["category"] + x["party"]).casefold()
                   and x["expected"] <= base["series"][-1]["date"]]
        if not payroll:
            return "Chưa thấy khoản chi có chữ “lương” trong kỳ. Hãy kiểm tra sổ giao dịch."
        first = payroll[0]["expected"]
        point = next(x for x in base["series"] if x["date"] == first)
        return (f"Ngày trả lương gần nhất là {when(first)}. Đã tính cả các khoản chi trong ngày, "
                f"số dư cuối ngày trung bình là {money(point['mean'])}. "
                f"Có {point['negative']}% kịch bản kết ngày này với số dư âm.")
    if any(phrase in q for phrase in ["thieu", "rui ro", "thap", "am tien", "het tien"]):
        return (f"Trong {days} ngày, {base['risk']}% trong {base['paths']} kịch bản có ít nhất một ngày âm tiền. "
                f"Số dư trung bình chạm đáy {money(base['minimum'])} vào {when(base['low_date'])}.")
    if any(phrase in q for phrase in ["so du", "dong tien", "thu", "chi", "cuoi ky", "bao nhieu"]):
        return (f"Từ {money(balance)} hiện có, dự kiến thu {money(base['incoming'])} và chi "
                f"{money(base['outgoing'])} trong {days} ngày. Số dư cuối kỳ trung bình là {money(base['end'])}.")
    return ("Mình có thể tra số dư, dòng tiền, lương, công nợ quá hạn và rủi ro. "
            "Bạn cũng có thể thử “Nếu chi 50 triệu ngày mai thì sao?”")
