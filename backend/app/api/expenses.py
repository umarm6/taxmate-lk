"""Expense endpoints (login required)."""
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.income import valid_year
from app.auth.deps import CurrentUser
from app.db import SessionDep
from app.expenses import service
from app.expenses.schemas import ExpenseCreate, ExpenseRead
from app.models.expense import EXPENSE_CATEGORIES

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


@router.get("/categories", response_model=list[str])
def categories():
    return EXPENSE_CATEGORIES


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def create(body: ExpenseCreate, user: CurrentUser, session: SessionDep):
    return service.to_read(service.create_expense(session, user.id, body))


@router.get("", response_model=list[ExpenseRead])
def list_all(user: CurrentUser, session: SessionDep, year: str | None = Query(None)):
    if year:
        valid_year(year)
    return [service.to_read(r) for r in service.list_expenses(session, user.id, year)]


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(expense_id: int, user: CurrentUser, session: SessionDep):
    row = service.get_expense(session, user.id, expense_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    service.delete_expense(session, row)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
