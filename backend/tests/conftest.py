import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (registers tables)
from app.db import enable_sqlite_foreign_keys, get_session, get_session_factory
from app.main import app


@pytest.fixture
def client():
    """A test client with a fresh in-memory database for every test."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    enable_sqlite_foreign_keys(engine)
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_session_factory] = lambda: (lambda: Session(engine))
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(client):
    """Register + log in a user; returns auth headers. Usage: headers = make_user("a@x.com")"""
    def _make(email="kasun@example.com", password="secret123"):
        client.post("/api/auth/register",
                    json={"email": email, "password": password, "full_name": email.split("@")[0]})
        token = client.post("/api/auth/login",
                            data={"username": email, "password": password}).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    return _make
