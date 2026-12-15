"""All currency amounts are whole VND. Today's balance includes settled items."""
from datetime import date, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

DEMO_DATE = date(2026, 12, 15)
MAX_ROWS = 5000
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]
Amount = Annotated[int, Field(gt=0, le=1_000_000_000_000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Transaction(Input):
    kind: Literal["in", "out"]
    party: Name
    category: Name
    amount: Amount
    issued: date
    due: date
    paid: date | None = None

    @model_validator(mode="after")
    def valid_dates(self):
        if self.issued > self.due or (self.paid and self.paid < self.issued):
            raise ValueError("Ngày đến hạn và thực trả phải từ ngày lập trở đi.")
        return self

    def check_at(self, today):
        if self.issued > today or (self.paid and self.paid > today):
            raise ValueError("Ngày lập và ngày thực trả không được sau ngày chốt sổ.")


class Plan(Input):
    days: Literal[7, 30, 90] = 30
    cost: int = Field(default=0, ge=0, le=1_000_000_000_000)
    spend_day: int = Field(default=1, ge=1)
    haircut: int = Field(default=0, ge=0, le=100)
    shift: int = Field(default=0, ge=0, le=90)

    @model_validator(mode="after")
    def within_horizon(self):
        if self.spend_day > self.days:
            raise ValueError("Ngày chi nằm ngoài kỳ dự báo.")
        return self


def sample():
    """Reproducible artificial ledger. No future payment labels are exposed."""
    import random
    rng = random.Random(337)
    today = DEMO_DATE
    buyers = ["An Việt", "Minh Long", "Đại Dương", "Hải Nam", "Ánh Dương", "Hòa Phát Xanh",
              "Nam Sơn", "Lâm Gia", "Gia Hưng", "Đông Dương", "Thiên Phú", "Bảo An",
              "Tân Lộc", "Hồng Hà", "Gia Phúc", "Thành Công", "Phú Thịnh", "Trúc Lâm",
              "Bình Minh", "Nam Việt", "An Khang", "Việt Tín", "Tân Phát", "Minh Anh"]
    for i in range(1600):
        client = rng.randrange(len(buyers))
        term = rng.choice([7, 14, 30, 45])
        issued = today - timedelta(days=rng.randint(0, 729))
        due = issued + timedelta(days=term)
        value = rng.randrange(12, 140) * 100_000
        # Hidden client habits, ticket size and occasional unexpected delays.
        lag = max(0, round(rng.gauss((client % 6) * 2.4 - 4, 2.4)))
        lag += (value >= 10_000_000) * 5 + (term == 45) * 2
        if rng.random() < 0.05:
            lag += rng.randint(5, 14)
        paid = due + timedelta(days=lag)
        yield Transaction(kind="in", party=buyers[client], category="Bán hàng",
                          amount=value, issued=issued, due=due, paid=paid if paid <= today else None)

    # Larger orders already contracted for the second and third months.
    for i, offset in enumerate([39, 48, 52, 57, 62, 67, 74, 80, 84]):
        yield Transaction(kind="in", party=buyers[i], category="Hợp đồng",
                          amount=(30 + i % 3 * 15) * 1_000_000, issued=today,
                          due=today + timedelta(days=offset))
    for offset in range(-120, 91):
        pos = offset % 30
        if pos in [3, 10, 13, 18, 24, 28]:
            name, category, value = {
                3: ("Kho vận Sao Mai", "Vận chuyển", 28),
                10: ("Lương nhân viên", "Nhân sự", 186),
                13: ("Nhà cung cấp Khang An", "Nhập hàng", 72),
                18: ("Văn phòng Quận 3", "Mặt bằng", 45),
                24: ("Vật tư Hoàng Gia", "Nhập hàng", 86),
                28: ("Dịch vụ công nghệ", "Vận hành", 15)
            }[pos]
            due = today + timedelta(days=offset)
            yield Transaction(kind="out", party=name, category=category,
                              amount=value * 1_000_000, issued=min(due, today) - timedelta(days=6),
                              due=due, paid=due if offset <= 0 else None)
