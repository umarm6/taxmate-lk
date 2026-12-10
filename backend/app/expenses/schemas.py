"""Request/response shapes for expenses."""
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.expense import EXPENSE_CATEGORIES


class ExpenseCreate(BaseModel):
    spent_on: date
    category: str = Field(examples=["software"])
    description: str = Field(default="", max_length=300)
    amount_lkr: int = Field(gt=0)

    @field_validator("category")
    @classmethod
    def known_category(cls, v: str) -> str:
        if v not in EXPENSE_CATEGORIES:
            raise ValueError(f"Category must be one of {EXPENSE_CATEGORIES}")
        return v

    @field_validator("spent_on")
    @classmethod
    def not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Expense date can't be in the future")
        return v


class ExpenseRead(BaseModel):
    id: int
    spent_on: date
    year: str
    category: str
    description: str
    amount_lkr: int
    created_at: datetime
