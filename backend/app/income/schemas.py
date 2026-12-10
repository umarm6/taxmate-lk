"""Request/response shapes for the income ledger."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.tax.rules import FX_TO_LKR


def _check_currency(v: str) -> str:
    v = v.upper().strip()
    if v not in FX_TO_LKR:
        raise ValueError(f"Unsupported currency. Use one of {sorted(FX_TO_LKR)}")
    return v


def _check_not_future(v: date) -> date:
    if v > date.today():
        raise ValueError("Payment date can't be in the future")
    return v


class IncomeCreate(BaseModel):
    received_on: date
    client: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(examples=["USD"])
    # Optional: the actual rate your bank gave you. If missing, we use our rate table.
    fx_rate: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)
    is_foreign: bool = True
    remitted_via_sl_bank: bool = True

    _currency = field_validator("currency")(_check_currency)
    _date = field_validator("received_on")(_check_not_future)


class IncomeUpdate(BaseModel):
    """PATCH: every field optional — only what you send gets changed."""
    received_on: date | None = None
    client: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    currency: str | None = None
    fx_rate: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)
    is_foreign: bool | None = None
    remitted_via_sl_bank: bool | None = None

    @field_validator("currency")
    @classmethod
    def currency_ok(cls, v):
        return None if v is None else _check_currency(v)

    @field_validator("received_on")
    @classmethod
    def date_ok(cls, v):
        return None if v is None else _check_not_future(v)


class IncomeRead(BaseModel):
    id: int
    received_on: date
    year: str                    # computed: which tax year this belongs to
    client: str
    description: str
    amount: Decimal
    currency: str
    fx_rate: Decimal
    amount_lkr: int
    is_foreign: bool
    remitted_via_sl_bank: bool
    source: str
    created_at: datetime
    updated_at: datetime


class IncomePage(BaseModel):
    items: list[IncomeRead]
    total: int                   # total rows matching the filter (for pagination)
    limit: int
    offset: int


class MonthTotal(BaseModel):
    month: str                   # "2026-04"
    amount_lkr: int


class ClientTotal(BaseModel):
    client: str
    amount_lkr: int
    payments: int


class NextInstalment(BaseModel):
    quarter: str
    due: str
    amount: int


class IncomeSummary(BaseModel):
    year: str
    entries: int
    total_lkr: int
    foreign_remitted_lkr: int    # qualifies for 6% / 15%
    other_lkr: int               # local, or foreign not remitted → normal rates
    expenses_lkr: int            # deducted from freelance income
    by_month: list[MonthTotal]   # always 12 months, April → March
    by_client: list[ClientTotal]
    months_elapsed: int
    projected_full_year_lkr: int
    tax_on_income_so_far: int
    projected_tax: int
    effective_rate_pct: float
    next_instalment: NextInstalment | None
    return_due: str
    note: str
