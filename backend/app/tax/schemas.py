"""Request/response shapes for the tax API.

Pydantic validates incoming JSON (like a Laravel FormRequest) and documents
the responses in /docs automatically.
"""
from pydantic import BaseModel, Field, field_validator

from app.tax.rules import DEFAULT_YEAR, TAX_RULES


class TaxEstimateRequest(BaseModel):
    foreign_income_lkr: int = Field(0, ge=0, description="Yearly fees from overseas clients")
    local_income_lkr: int = Field(0, ge=0, description="Yearly local income, e.g. salary")
    expenses_lkr: int = Field(0, ge=0, description="Yearly allowable business expenses")
    remitted_via_sl_bank: bool = Field(True, description="Foreign income paid into a Sri Lankan bank?")
    year: str = Field(DEFAULT_YEAR, examples=["2026/27"])

    @field_validator("year")
    @classmethod
    def year_must_be_known(cls, v: str) -> str:
        if v not in TAX_RULES:
            raise ValueError(f"Unknown year of assessment. Supported: {sorted(TAX_RULES)}")
        return v


class BandLine(BaseModel):
    amount: int
    rate: float
    tax: int


class Instalment(BaseModel):
    quarter: str
    due: str
    amount: int


class PaymentSchedule(BaseModel):
    year: str
    instalments: list[Instalment]
    return_due: str


class TaxEstimateResponse(BaseModel):
    year: str
    gross_income: int
    expenses: int
    personal_relief: int
    taxable_income: int
    freelance_tax: int
    freelance_bands: list[BandLine]
    local_tax: int
    local_bands: list[BandLine]
    total_tax: int
    effective_rate_pct: float
    concession_applied: bool
    mixed_income_note: str
    schedule: PaymentSchedule


class TaxRulesResponse(BaseModel):
    year: str
    personal_relief: int
    normal_bands: list[tuple[int | None, float]]
    export_bands: list[tuple[int | None, float]]


class FxResponse(BaseModel):
    amount: float
    currency: str
    rate: float
    lkr: int
    note: str
