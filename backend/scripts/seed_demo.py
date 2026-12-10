"""Create a demo user with a realistic year of data.

    uv run python -m scripts.seed_demo
    → log in as demo@taxmate.lk / demo1234
"""
from datetime import date
from decimal import Decimal

from sqlmodel import Session, select

from app.auth.security import hash_password
from app.db import engine
from app.expenses.schemas import ExpenseCreate
from app.expenses.service import create_expense
from app.income.schemas import IncomeCreate
from app.income.service import create_income
from app.models import User

EMAIL, PASSWORD = "demo@taxmate.lk", "demo1234"

PAYMENTS = [  # (date, client, amount, currency)
    ("2026-04-28", "Northwind Studio (UK)", "1800", "GBP"),
    ("2026-05-30", "Northwind Studio (UK)", "1900", "GBP"),
    ("2026-06-15", "Acme Pty (AU)", "2400", "AUD"),
    ("2026-06-29", "Northwind Studio (UK)", "1900", "GBP"),
    ("2026-07-31", "Fjord Apps AS (NO)", "1650", "EUR"),
    ("2026-08-30", "Northwind Studio (UK)", "1900", "GBP"),
    ("2026-09-25", "Acme Pty (AU)", "1200", "AUD"),
    ("2026-10-30", "Northwind Studio (UK)", "2100", "GBP"),
    ("2026-11-28", "Fjord Apps AS (NO)", "1650", "EUR"),
]
EXPENSES = [  # (date, category, description, LKR)
    ("2026-04-05", "software", "Figma + GitHub (yearly)", 96_000),
    ("2026-05-10", "platform_fees", "Upwork service fees", 42_000),
    ("2026-08-01", "internet", "Fibre — 6 months", 36_000),
]


def main() -> None:
    with Session(engine) as session:
        if session.exec(select(User).where(User.email == EMAIL)).first():
            print(f"Demo user already exists → {EMAIL} / {PASSWORD}")
            return
        user = User(email=EMAIL, full_name="Kasun Perera", hashed_password=hash_password(PASSWORD))
        session.add(user)
        session.commit()
        session.refresh(user)
        for d, client, amount, cur in PAYMENTS:
            create_income(session, user.id, IncomeCreate(received_on=date.fromisoformat(d), client=client,
                                                        amount=Decimal(amount), currency=cur))
        for d, cat, desc, lkr in EXPENSES:
            create_expense(session, user.id, ExpenseCreate(spent_on=date.fromisoformat(d), category=cat,
                                                          description=desc, amount_lkr=lkr))
    print(f"✅ Demo data created → log in as {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
