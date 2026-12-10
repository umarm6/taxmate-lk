"""The users table."""
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)   # stored lower-case
    hashed_password: str                                          # never the real password
    full_name: str = Field(max_length=120)
    created_at: datetime = Field(default_factory=utc_now)
