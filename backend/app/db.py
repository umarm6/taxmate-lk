"""Database connection + a per-request session dependency."""
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

# SQLite needs this flag because FastAPI may use the connection from different threads
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    """Create any missing tables. (Alembic migrations replace this in milestone 3.)"""
    import app.models  # noqa: F401 — importing registers every table with SQLModel
    SQLModel.metadata.create_all(engine)


def get_session():
    """One database session per request, closed automatically afterwards."""
    with Session(engine) as session:
        yield session


# Shortcut type: write `session: SessionDep` in any endpoint to get a session
SessionDep = Annotated[Session, Depends(get_session)]
