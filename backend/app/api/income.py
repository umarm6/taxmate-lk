"""Income ledger endpoints — every route requires login (`user: CurrentUser`)."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth.deps import CurrentUser
from app.db import SessionDep
from app.income import service
from app.income.schemas import IncomeCreate, IncomePage, IncomeRead, IncomeSummary, IncomeUpdate
from app.models.income import Income
from app.tax.rules import DEFAULT_YEAR, TAX_RULES
from app.tax.years import parse_year

router = APIRouter(prefix="/api/income", tags=["income"])


def get_today() -> date:
    """A dependency, so tests can pretend it's any date (see tests/test_income.py)."""
    return date.today()


Today = Annotated[date, Depends(get_today)]


def valid_year(year: str) -> str:
    try:
        parse_year(year)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return year


def owned_income(income_id: int, user: CurrentUser, session: SessionDep) -> Income:
    """Load one row the current user owns — or 404. Reused by GET, PATCH and DELETE."""
    row = service.get_income(session, user.id, income_id)
    if row is None:
        # 404 (not 403) for other people's rows: don't even confirm they exist
        raise HTTPException(status_code=404, detail="Income entry not found")
    return row


OwnedIncome = Annotated[Income, Depends(owned_income)]


@router.post("", response_model=IncomeRead, status_code=status.HTTP_201_CREATED)
def create(body: IncomeCreate, user: CurrentUser, session: SessionDep):
    return service.to_read(service.create_income(session, user.id, body))


@router.get("", response_model=IncomePage)
def list_entries(user: CurrentUser, session: SessionDep,
                 year: str | None = Query(None, examples=["2026/27"]),
                 limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    if year:
        valid_year(year)
    rows, total = service.list_income(session, user.id, year, limit, offset)
    return {"items": [service.to_read(r) for r in rows], "total": total,
            "limit": limit, "offset": offset}


# NOTE: /summary must be declared BEFORE /{income_id}, or FastAPI would try to
# read "summary" as an income id.
@router.get("/summary", response_model=IncomeSummary)
def summary(user: CurrentUser, session: SessionDep, today: Today,
            year: str = Query(DEFAULT_YEAR, examples=["2026/27"])):
    valid_year(year)
    if year not in TAX_RULES:
        raise HTTPException(status_code=422, detail=f"No tax rules for {year} yet")
    return service.summarize(session, user.id, year, today)


@router.get("/{income_id}", response_model=IncomeRead)
def get_one(row: OwnedIncome):
    return service.to_read(row)


@router.patch("/{income_id}", response_model=IncomeRead)
def update(body: IncomeUpdate, row: OwnedIncome, session: SessionDep):
    return service.to_read(service.update_income(session, row, body))


@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(row: OwnedIncome, session: SessionDep):
    service.delete_income(session, row)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
