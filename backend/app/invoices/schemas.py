"""Response shape for invoices and the body for confirming one."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.income.schemas import IncomeCreate


class InvoiceRead(BaseModel):
    id: int
    original_filename: str
    status: str                     # extracted | confirmed | failed
    error: str
    client: str | None
    client_country: str | None
    invoice_number: str | None
    invoice_date: date | None
    currency: str | None
    total_amount: Decimal | None
    looks_foreign: bool | None
    confidence: float | None
    income_id: int | None
    created_at: datetime


class InvoiceConfirm(IncomeCreate):
    """The (possibly corrected) values the user approves → becomes an income entry."""
