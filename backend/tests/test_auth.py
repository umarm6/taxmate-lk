from datetime import timedelta

from app.auth.security import create_access_token

USER = {"email": "kasun@example.com", "password": "secret123", "full_name": "Kasun Perera"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**USER, **overrides})

def login(client, email=USER["email"], password=USER["password"]):
    return client.post("/api/auth/login", data={"username": email, "password": password})

def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_user_without_password(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == USER["email"]
    assert "password" not in body and "hashed_password" not in body

def test_duplicate_email_rejected(client):
    register(client)
    assert register(client).status_code == 409

def test_duplicate_email_is_case_insensitive(client):
    register(client)
    assert register(client, email="KASUN@example.com").status_code == 409

def test_short_password_rejected(client):
    assert register(client, password="123").status_code == 422

def test_login_and_me(client):
    register(client)
    r = login(client)
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    me = client.get("/api/auth/me", headers=auth(r.json()["access_token"]))
    assert me.status_code == 200 and me.json()["email"] == USER["email"]

def test_wrong_password_and_unknown_email_look_the_same(client):
    register(client)
    a, b = login(client, password="wrong-pass"), login(client, email="nobody@example.com")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()

def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401

def test_garbage_token_rejected(client):
    assert client.get("/api/auth/me", headers=auth("not-a-jwt")).status_code == 401

def test_expired_token_rejected(client):
    user_id = register(client).json()["id"]
    token = create_access_token(str(user_id), expires_delta=timedelta(minutes=-1))
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401

def test_token_for_deleted_user_rejected(client):
    token = create_access_token("999")
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401

def test_tax_endpoint_still_public(client):
    assert client.post("/api/tax/estimate", json={"foreign_income_lkr": 3_600_000}).status_code == 200
