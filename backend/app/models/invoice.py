"""Uploaded invoice images and what the vision model read from them."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.models.user import utc_now


class Invoice(SQLModel, table=True):
    __tablename__ = "invoices"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, ondelete="CASCADE")

    file_path: str = Field(max_length=300)               # where the image is saved on disk
    original_filename: str = Field(max_length=255)
    content_type: str = Field(max_length=50)

    # extracted → waiting for the user to check it; confirmed → saved as income; failed
    status: str = Field(default="extracted", max_length=20)
    error: str = Field(default="", max_length=500)

    # Fields read by the vision model (the user can correct them before confirming)
    client: str | None = Field(default=None, max_length=120)
    client_country: str | None = Field(default=None, max_length=80)
    invoice_number: str | None = Field(default=None, max_length=60)
    invoice_date: date | None = None
    currency: str | None = Field(default=None, max_length=3)
    total_amount: Decimal | None = Field(default=None, max_digits=14, decimal_places=2)
    looks_foreign: bool | None = None
    confidence: float | None = None
    raw: dict = Field(default_factory=dict, sa_column=Column(JSON))   # full model output

    income_id: int | None = Field(default=None, foreign_key="income.id", ondelete="SET NULL")
    created_at: datetime = Field(default_factory=utc_now)
