"""Database connection + a per-request session dependency.

The tables themselves are created by Alembic migrations (see migrations/).
"""
from typing import Annotated, Callable

from fastapi import Depends
from sqlalchemy import event
from sqlmodel import Session, create_engine

from app.config import settings

is_sqlite = settings.database_url.startswith("sqlite")
# SQLite needs this flag because FastAPI may use the connection from different threads
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if is_sqlite else {},
    # Postgres: test each pooled connection before use. Serverless databases like Neon
    # close idle connections, and this reconnects instead of failing the request.
    pool_pre_ping=not is_sqlite,
)


def enable_sqlite_foreign_keys(engine_) -> None:
    """SQLite ignores FOREIGN KEY rules (incl. ON DELETE CASCADE) unless you switch them on."""
    @event.listens_for(engine_, "connect")
    def _on_connect(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


if is_sqlite:
    enable_sqlite_foreign_keys(engine)


def get_session():
    """One database session per request, closed automatically afterwards."""
    with Session(engine) as session:
        yield session


# Shortcut type: write `session: SessionDep` in any endpoint to get a session
SessionDep = Annotated[Session, Depends(get_session)]


# ─── Session factory (for code that runs OUTSIDE a single request scope) ───
# The chat stream and the AI tools open their own short sessions. Making the
# factory a dependency lets tests point it at the in-memory test database.
SessionFactory = Callable[[], Session]


def get_session_factory() -> SessionFactory:
    return lambda: Session(engine)
