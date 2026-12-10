"""Expense business logic — same rules as income: every query is filtered by user_id."""
from sqlmodel import Session, col, func, select

from app.expenses.schemas import ExpenseCreate
from app.models.expense import Expense
from app.tax.years import year_of, year_range


def to_read(row: Expense) -> dict:
    return {**row.model_dump(), "year": year_of(row.spent_on)}


def create_expense(session: Session, user_id: int, data: ExpenseCreate) -> Expense:
    row = Expense(**data.model_dump(), user_id=user_id)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def list_expenses(session: Session, user_id: int, year: str | None = None) -> list[Expense]:
    query = select(Expense).where(Expense.user_id == user_id)
    if year:
        first, last = year_range(year)
        query = query.where(Expense.spent_on >= first, Expense.spent_on <= last)
    return list(session.exec(query.order_by(col(Expense.spent_on).desc(), col(Expense.id).desc())))


def total_for_year(session: Session, user_id: int, year: str) -> int:
    first, last = year_range(year)
    total = session.exec(select(func.coalesce(func.sum(Expense.amount_lkr), 0)).where(
        Expense.user_id == user_id, Expense.spent_on >= first, Expense.spent_on <= last)).one()
    return int(total)


def get_expense(session: Session, user_id: int, expense_id: int) -> Expense | None:
    row = session.get(Expense, expense_id)
    return row if row and row.user_id == user_id else None


def delete_expense(session: Session, row: Expense) -> None:
    session.delete(row)
    session.commit()
