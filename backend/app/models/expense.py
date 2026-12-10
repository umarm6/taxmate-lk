"""The expenses table: costs of earning freelance income (deductible)."""
from datetime import date, datetime

from sqlmodel import Field, SQLModel

from app.models.user import utc_now

EXPENSE_CATEGORIES = ["platform_fees", "software", "internet", "equipment",
                      "coworking", "home_office", "other"]


class Expense(SQLModel, table=True):
    __tablename__ = "expenses"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    spent_on: date = Field(index=True)
    category: str = Field(max_length=30)
    description: str = Field(default="", max_length=300)
    amount_lkr: int                      # expenses are entered in rupees
    created_at: datetime = Field(default_factory=utc_now)
