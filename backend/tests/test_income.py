from datetime import date

import pytest

from app.api.income import get_today
from app.main import app
from app.tax.years import months_elapsed, months_of, parse_year, year_of

PAYMENT = {"received_on": "2026-05-20", "client": "Northwind Studio (UK)",
           "amount": "1900.00", "currency": "GBP"}


@pytest.fixture
def kasun(make_user):
    return make_user("kasun@example.com")


@pytest.fixture
def nimali(make_user):
    return make_user("nimali@example.com")


def add(http, headers, **overrides):
    """POST a payment. (`http` is the test client — `client` is also a payment field!)"""
    return http.post("/api/income", json={**PAYMENT, **overrides}, headers=headers)


# ─── Year helpers ────────────────────────────────────────────────────

def test_year_helpers():
    assert year_of(date(2026, 4, 1)) == "2026/27"
    assert year_of(date(2027, 3, 31)) == "2026/27"
    assert year_of(date(2026, 3, 31)) == "2025/26"
    assert months_of("2026/27")[0] == "2026-04" and months_of("2026/27")[-1] == "2027-03"
    assert months_elapsed("2026/27", date(2026, 12, 10)) == 9      # Apr..Dec
    assert months_elapsed("2026/27", date(2026, 3, 1)) == 0
    assert months_elapsed("2025/26", date(2026, 12, 10)) == 12
    with pytest.raises(ValueError):
        parse_year("2026/28")


# ─── Create ──────────────────────────────────────────────────────────

def test_requires_login(client):
    assert client.post("/api/income", json=PAYMENT).status_code == 401
    assert client.get("/api/income").status_code == 401


def test_create_converts_to_lkr(client, kasun):
    r = add(client, kasun)
    assert r.status_code == 201
    body = r.json()
    assert body["amount_lkr"] == 750_500          # 1900 × 395
    assert body["year"] == "2026/27"
    assert body["source"] == "manual"


def test_create_with_bank_rate(client, kasun):
    body = add(client, kasun, fx_rate="401.25").json()
    assert body["amount_lkr"] == 762_375          # 1900 × 401.25


@pytest.mark.parametrize("bad", [
    {"currency": "XYZ"},
    {"amount": "0"},
    {"amount": "-5"},
    {"received_on": "2999-01-01"},                # future
    {"client": ""},
])
def test_validation(client, kasun, bad):
    assert add(client, kasun, **bad).status_code == 422


# ─── Ownership: the most important tests in this file ───────────────

def test_users_only_see_their_own_income(client, kasun, nimali):
    add(client, kasun)
    add(client, kasun, client="Acme Pty (AU)", amount="2400", currency="AUD")
    add(client, nimali, client="Nimali's client")

    assert client.get("/api/income", headers=kasun).json()["total"] == 2
    page = client.get("/api/income", headers=nimali).json()
    assert page["total"] == 1 and page["items"][0]["client"] == "Nimali's client"


def test_cannot_read_change_or_delete_someone_elses_row(client, kasun, nimali):
    income_id = add(client, kasun).json()["id"]
    assert client.get(f"/api/income/{income_id}", headers=nimali).status_code == 404
    assert client.patch(f"/api/income/{income_id}", json={"amount": "1"}, headers=nimali).status_code == 404
    assert client.delete(f"/api/income/{income_id}", headers=nimali).status_code == 404
    # ...and Kasun's row is untouched
    assert client.get(f"/api/income/{income_id}", headers=kasun).json()["amount_lkr"] == 750_500


# ─── List, update, delete ────────────────────────────────────────────

def test_list_filters_by_year_and_paginates(client, kasun):
    add(client, kasun, received_on="2026-03-15")            # 2025/26
    for day in ("2026-04-10", "2026-06-10", "2026-08-10"):  # 2026/27
        add(client, kasun, received_on=day)

    page = client.get("/api/income", params={"year": "2026/27", "limit": 2}, headers=kasun).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert page["items"][0]["received_on"] == "2026-08-10"  # newest first
    assert client.get("/api/income", params={"year": "2026"}, headers=kasun).status_code == 422


def test_patch_recomputes_lkr(client, kasun):
    income_id = add(client, kasun).json()["id"]
    r = client.patch(f"/api/income/{income_id}", json={"amount": "1000"}, headers=kasun).json()
    assert r["amount_lkr"] == 395_000 and r["client"] == PAYMENT["client"]   # rest unchanged
    r = client.patch(f"/api/income/{income_id}", json={"currency": "USD"}, headers=kasun).json()
    assert r["fx_rate"] == "300.0000" and r["amount_lkr"] == 300_000         # new currency → new rate


def test_delete(client, kasun):
    income_id = add(client, kasun).json()["id"]
    assert client.delete(f"/api/income/{income_id}", headers=kasun).status_code == 204
    assert client.get(f"/api/income/{income_id}", headers=kasun).status_code == 404


# ─── Summary ─────────────────────────────────────────────────────────

@pytest.fixture
def on_date():
    """Pretend today is a given date (overrides the get_today dependency)."""
    def _set(d: date):
        app.dependency_overrides[get_today] = lambda: d
    yield _set
    app.dependency_overrides.pop(get_today, None)


def test_summary_projection_and_next_instalment(client, kasun, on_date):
    on_date(date(2026, 9, 30))        # 6 months of 2026/27 have started (Apr–Sep)
    for month in ("04", "05", "06", "07", "08", "09"):
        add(client, kasun, received_on=f"2026-{month}-15", amount="1000", currency="USD")  # Rs. 300,000 each
    add(client, kasun, received_on="2026-09-20", client="Local client",
        amount="100000", currency="LKR", is_foreign=False)

    s = client.get("/api/income/summary", headers=kasun).json()
    assert s["entries"] == 7
    assert s["foreign_remitted_lkr"] == 1_800_000 and s["other_lkr"] == 100_000
    assert len(s["by_month"]) == 12 and s["by_month"][0] == {"month": "2026-04", "amount_lkr": 300_000}
    assert s["by_month"][-1] == {"month": "2027-03", "amount_lkr": 0}
    assert s["months_elapsed"] == 6
    assert s["projected_full_year_lkr"] == 3_800_000        # (1.8M + 0.1M) × 2
    # Projected: foreign 3.6M, local 0.2M. Relief comes off local first (0.2M), the
    # remaining 1.6M relief off foreign → 2.0M foreign taxable: 60,000 + 15% × 1M = 210,000
    assert s["projected_tax"] == 210_000
    assert s["next_instalment"]["due"] == "2026-11-15"      # Aug 15 already passed
    assert s["by_client"][0]["client"] == "Northwind Studio (UK)"


def test_summary_empty_year(client, kasun, on_date):
    on_date(date(2026, 12, 10))
    s = client.get("/api/income/summary", headers=kasun).json()
    assert s["entries"] == 0 and s["projected_tax"] == 0
    assert client.get("/api/income/summary", params={"year": "1999/00"}, headers=kasun).status_code == 422


def test_deleting_user_cascades_to_income(client, kasun):
    """ON DELETE CASCADE works because we switched SQLite foreign keys on."""
    from sqlmodel import Session, select
    from app.db import get_session
    from app.models import Income, User

    add(client, kasun)
    session: Session = next(app.dependency_overrides[get_session]())
    user = session.exec(select(User)).first()
    session.delete(user)
    session.commit()
    assert session.exec(select(Income)).all() == []
