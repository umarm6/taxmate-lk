"""Ledger business logic. Routes call these; in milestone 6 the AI agents will too.

Golden rule: EVERY function takes `user_id` and filters by it. A user can only
ever see or change their own rows.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlmodel import Session, col, func, select

from app.expenses.service import total_for_year as expenses_for_year
from app.income.schemas import IncomeCreate, IncomeUpdate
from app.models.income import Income
from app.models.user import utc_now
from app.tax.calculator import calculate_tax, payment_schedule
from app.tax.rules import FX_TO_LKR
from app.tax.years import months_elapsed, months_of, year_of, year_range


def _to_lkr(amount: Decimal, rate: Decimal) -> int:
    return int((amount * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _default_rate(currency: str) -> Decimal:
    return Decimal(str(FX_TO_LKR[currency]))


def to_read(row: Income) -> dict:
    """Model → response dict, adding the computed `year` field."""
    return {**row.model_dump(), "year": year_of(row.received_on)}


# ─── CRUD ────────────────────────────────────────────────────────────

def create_income(session: Session, user_id: int, data: IncomeCreate, source: str = "manual") -> Income:
    rate = data.fx_rate or _default_rate(data.currency)
    row = Income(**data.model_dump(exclude={"fx_rate"}), fx_rate=rate,
                 amount_lkr=_to_lkr(data.amount, rate), user_id=user_id, source=source)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def get_income(session: Session, user_id: int, income_id: int) -> Income | None:
    """None if it doesn't exist OR belongs to someone else — callers can't tell which."""
    row = session.get(Income, income_id)
    return row if row and row.user_id == user_id else None


def list_income(session: Session, user_id: int, year: str | None = None,
                limit: int = 50, offset: int = 0) -> tuple[list[Income], int]:
    query = select(Income).where(Income.user_id == user_id)
    if year:
        first, last = year_range(year)
        query = query.where(Income.received_on >= first, Income.received_on <= last)

    total = session.exec(select(func.count()).select_from(query.subquery())).one()
    rows = session.exec(query.order_by(col(Income.received_on).desc(), col(Income.id).desc())
                        .offset(offset).limit(limit)).all()
    return list(rows), total


def update_income(session: Session, row: Income, data: IncomeUpdate) -> Income:
    changes = data.model_dump(exclude_unset=True)     # only fields the client actually sent
    if "currency" in changes and "fx_rate" not in changes:
        changes["fx_rate"] = _default_rate(changes["currency"])   # new currency → new rate
    for field, value in changes.items():
        setattr(row, field, value)
    row.amount_lkr = _to_lkr(row.amount, row.fx_rate)  # always recompute
    row.updated_at = utc_now()
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def delete_income(session: Session, row: Income) -> None:
    session.delete(row)
    session.commit()


# ─── Summary for the dashboard ───────────────────────────────────────

def summarize(session: Session, user_id: int, year: str, today: date) -> dict:
    rows, _ = list_income(session, user_id, year, limit=100_000)

    by_month = {m: 0 for m in months_of(year)}        # all 12 months, even empty ones
    by_client: dict[str, dict] = {}
    foreign_remitted = other = 0
    for r in rows:
        by_month[r.received_on.strftime("%Y-%m")] += r.amount_lkr
        c = by_client.setdefault(r.client, {"client": r.client, "amount_lkr": 0, "payments": 0})
        c["amount_lkr"] += r.amount_lkr
        c["payments"] += 1
        if r.is_foreign and r.remitted_via_sl_bank:
            foreign_remitted += r.amount_lkr
        else:
            other += r.amount_lkr                     # taxed at normal rates

    total = foreign_remitted + other
    expenses = expenses_for_year(session, user_id, year)
    elapsed = months_elapsed(year, today)
    # Projection: so far ÷ months that have started × 12.
    # (Dividing by ALL started months, not only months with income, avoids over-optimism.)
    scale = 12 / elapsed if elapsed else 1
    proj_foreign, proj_other = int(foreign_remitted * scale), int(other * scale)
    proj_expenses = int(expenses * scale)

    so_far = calculate_tax(foreign_income_lkr=foreign_remitted, local_income_lkr=other,
                           expenses_lkr=expenses, year=year)
    projected = calculate_tax(foreign_income_lkr=proj_foreign, local_income_lkr=proj_other,
                              expenses_lkr=proj_expenses, year=year)
    schedule = payment_schedule(projected["total_tax"], year)
    upcoming = [i for i in schedule["instalments"] if date.fromisoformat(i["due"]) >= today]

    return {
        "year": year,
        "entries": len(rows),
        "total_lkr": total,
        "foreign_remitted_lkr": foreign_remitted,
        "other_lkr": other,
        "expenses_lkr": expenses,
        "by_month": [{"month": m, "amount_lkr": v} for m, v in by_month.items()],
        "by_client": sorted(by_client.values(), key=lambda c: -c["amount_lkr"]),
        "months_elapsed": elapsed,
        "projected_full_year_lkr": proj_foreign + proj_other,
        "tax_on_income_so_far": so_far["total_tax"],
        "projected_tax": projected["total_tax"],
        "effective_rate_pct": projected["effective_rate_pct"],
        "next_instalment": upcoming[0] if upcoming else None,
        "return_due": schedule["return_due"],
        "note": "Estimate only — expenses are deducted from freelance income. Confirm with the IRD or a tax adviser.",
    }
