from datetime import date
from decimal import Decimal

import pytest

from app.ai.vision import InvoiceExtraction, get_invoice_reader
from app.api.income import get_today
from app.config import settings
from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200      # fake image bytes — the fake reader ignores them


def good_reader(data, content_type):
    return InvoiceExtraction(invoice_number="INV-2026-014", invoice_date=date(2026, 11, 28),
                             client_name="Northwind Studio Ltd", client_country="United Kingdom",
                             currency="gbp", total_amount=Decimal("1900.00"),
                             looks_foreign=True, confidence=0.93)


def broken_reader(data, content_type):
    raise RuntimeError("model unavailable")


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path


def upload(client, headers, reader=good_reader, content=PNG, ctype="image/png"):
    app.dependency_overrides[get_invoice_reader] = lambda: reader
    return client.post("/api/invoices", files={"file": ("inv.png", content, ctype)}, headers=headers)


# ─── Invoices ────────────────────────────────────────────────────────

def test_upload_extracts_then_confirm_creates_income(client, make_user, uploads):
    h = make_user()
    inv = upload(client, h).json()
    assert inv["status"] == "extracted" and inv["currency"] == "GBP" and inv["client"] == "Northwind Studio Ltd"
    assert len(list(uploads.rglob("*.png"))) == 1                       # file saved on disk

    # Nothing is in the ledger until the user confirms (human in the loop)
    assert client.get("/api/income", headers=h).json()["total"] == 0

    body = {"received_on": "2026-11-28", "client": "Northwind Studio Ltd", "amount": "1900.00", "currency": "GBP"}
    confirmed = client.post(f"/api/invoices/{inv['id']}/confirm", json=body, headers=h).json()
    assert confirmed["status"] == "confirmed" and confirmed["income_id"]
    row = client.get(f"/api/income/{confirmed['income_id']}", headers=h).json()
    assert row["source"] == "invoice" and row["amount_lkr"] == 750_500

    assert client.post(f"/api/invoices/{inv['id']}/confirm", json=body, headers=h).status_code == 409


def test_reader_failure_keeps_upload_as_failed(client, make_user, uploads):
    inv = upload(client, make_user(), reader=broken_reader).json()
    assert inv["status"] == "failed" and "model unavailable" in inv["error"]


def test_upload_rejects_wrong_type_and_big_files(client, make_user, uploads, monkeypatch):
    h = make_user()
    assert upload(client, h, content=b"%PDF-1.7", ctype="application/pdf").status_code == 415
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    assert upload(client, h).status_code == 413


def test_invoices_are_private(client, make_user, uploads):
    kasun, nimali = make_user("kasun@example.com"), make_user("nimali@example.com")
    inv_id = upload(client, kasun).json()["id"]
    assert client.get("/api/invoices", headers=nimali).json() == []
    assert client.get(f"/api/invoices/{inv_id}/file", headers=nimali).status_code == 404
    assert client.get(f"/api/invoices/{inv_id}/file", headers=kasun).status_code == 200
    assert client.delete(f"/api/invoices/{inv_id}", headers=nimali).status_code == 404


# ─── Expenses ────────────────────────────────────────────────────────

def test_expenses_crud_and_deducted_in_summary(client, make_user):
    app.dependency_overrides[get_today] = lambda: date(2027, 3, 31)        # full year elapsed
    h = make_user()
    client.post("/api/income", headers=h, json={"received_on": "2026-06-01", "client": "Acme",
                                                 "amount": "3600000", "currency": "LKR"})
    r = client.post("/api/expenses", headers=h, json={"spent_on": "2026-06-05", "category": "software",
                                                      "description": "Figma", "amount_lkr": 800_000})
    assert r.status_code == 201
    assert client.post("/api/expenses", headers=h, json={"spent_on": "2026-06-05", "category": "pizza",
                                                         "amount_lkr": 10}).status_code == 422
    assert len(client.get("/api/expenses", params={"year": "2026/27"}, headers=h).json()) == 1

    s = client.get("/api/income/summary", headers=h).json()
    assert s["expenses_lkr"] == 800_000
    assert s["projected_tax"] == 60_000         # (3.6M − 0.8M − 1.8M relief) × 6%

    assert client.delete(f"/api/expenses/{r.json()['id']}", headers=h).status_code == 204
    assert client.get("/api/income/summary", headers=h).json()["projected_tax"] == 180_000
