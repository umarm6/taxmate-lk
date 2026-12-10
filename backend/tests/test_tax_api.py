from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}

def test_estimate():
    r = client.post("/api/tax/estimate", json={"foreign_income_lkr": 3_600_000})
    assert r.status_code == 200
    body = r.json()
    assert body["total_tax"] == 180_000
    assert len(body["schedule"]["instalments"]) == 4

def test_negative_income_rejected():
    assert client.post("/api/tax/estimate", json={"foreign_income_lkr": -5}).status_code == 422

def test_unknown_year_rejected():
    r = client.post("/api/tax/estimate", json={"foreign_income_lkr": 1, "year": "1999/00"})
    assert r.status_code == 422

def test_fx_unknown_currency():
    assert client.get("/api/fx/convert", params={"amount": 10, "currency": "XYZ"}).status_code == 400

def test_fx_ok():
    assert client.get("/api/fx/convert", params={"amount": 10, "currency": "usd"}).json()["lkr"] == 3000

def test_rules_endpoint():
    r = client.get("/api/tax/rules/2026/27")
    assert r.status_code == 200 and r.json()["personal_relief"] == 1_800_000
    assert client.get("/api/tax/rules/1999/00").status_code == 404
