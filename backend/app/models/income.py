"""The income table: one row per payment a freelancer received."""
from datetime import date, datetime
from decimal import Decimal

from sqlmodel import Field, SQLModel

from app.models.user import utc_now


class Income(SQLModel, table=True):
    __tablename__ = "income"

    id: int | None = Field(default=None, primary_key=True)
    # Every row belongs to one user. ondelete=CASCADE: deleting a user deletes their income.
    user_id: int = Field(foreign_key="users.id", index=True, ondelete="CASCADE")

    received_on: date = Field(index=True)          # decides which tax year it belongs to
    client: str = Field(max_length=120)
    description: str = Field(default="", max_length=500)

    # Money: Decimal, never float (0.1 + 0.2 != 0.3 with floats)
    amount: Decimal = Field(max_digits=14, decimal_places=2)
    currency: str = Field(max_length=3)
    # Rate SAVED at entry time — rates change, but this payment's value doesn't
    fx_rate: Decimal = Field(max_digits=12, decimal_places=4)
    amount_lkr: int                                  # amount × fx_rate, whole rupees

    is_foreign: bool = True            # client outside Sri Lanka (service export)
    remitted_via_sl_bank: bool = True  # needed for the 6%/15% concession
    source: str = Field(default="manual", max_length=20)   # manual | invoice | chat (later)

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
