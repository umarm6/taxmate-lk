"""Pure tax logic — no FastAPI, no database.

Because nothing here knows about HTTP, the same functions can be used by the
API, by the AI agents (milestone 6) and by tests.
"""
from app.tax.rules import DEFAULT_YEAR, FX_TO_LKR, TAX_RULES, Band


def tax_on_bands(amount: int, bands: list[Band], start: int = 0) -> tuple[int, list[dict]]:
    """Tax `amount` on progressive `bands`, starting `start` rupees up the ladder.

    `start` lets a second income continue where the first one stopped
    (so a salary doesn't get the 6% band again if freelance income used it).
    """
    tax, lines, position, left = 0.0, [], 0, amount
    for size, rate in bands:
        if left <= 0:
            break
        band_end = float("inf") if size is None else position + size
        room = max(0, band_end - max(position, start))   # unused space in this band
        used = min(left, room)
        if used > 0:
            tax += used * rate
            lines.append({"amount": int(used), "rate": rate, "tax": int(used * rate)})
            left -= used
            start += used
        position = band_end
    return int(tax), lines


def calculate_tax(foreign_income_lkr: int = 0, local_income_lkr: int = 0,
                  expenses_lkr: int = 0, remitted_via_sl_bank: bool = True,
                  year: str = DEFAULT_YEAR) -> dict:
    """Annual income tax for a Sri Lankan resident freelancer (simplified)."""
    rules = TAX_RULES[year]
    gross = foreign_income_lkr + local_income_lkr
    mixed = foreign_income_lkr > 0 and local_income_lkr > 0

    freelance = max(0, foreign_income_lkr - expenses_lkr)
    if not remitted_via_sl_bank:          # loses the 15% cap → normal rates
        local_income_lkr, freelance = local_income_lkr + freelance, 0

    # Personal relief comes off local income first, then freelance income
    relief = rules["personal_relief"]
    local_taxable = max(0, local_income_lkr - relief)
    relief_left = max(0, relief - local_income_lkr)
    freelance_taxable = max(0, freelance - relief_left)

    # Freelance income uses the shared 6% band first; local income continues above it
    f_tax, f_lines = tax_on_bands(freelance_taxable, rules["export_bands"])
    l_tax, l_lines = tax_on_bands(local_taxable, rules["normal_bands"],
                                  start=min(freelance_taxable, 1_000_000))
    total = f_tax + l_tax

    return {
        "year": year,
        "gross_income": gross,
        "expenses": expenses_lkr,
        "personal_relief": relief,
        "taxable_income": freelance_taxable + local_taxable,
        "freelance_tax": f_tax,
        "freelance_bands": f_lines,
        "local_tax": l_tax,
        "local_bands": l_lines,
        "total_tax": total,
        "effective_rate_pct": round(100 * total / gross, 2) if gross else 0.0,
        "concession_applied": remitted_via_sl_bank and foreign_income_lkr > 0,
        "mixed_income_note": ("Mixed local + foreign income: band ordering simplified — "
                              "confirm with a tax adviser.") if mixed else "",
    }


def payment_schedule(total_tax: int, year: str = DEFAULT_YEAR) -> dict:
    """Four quarterly instalments + the return deadline for a year like '2026/27'."""
    y1 = int(year[:4])
    y2 = y1 + 1
    q = total_tax // 4
    return {
        "year": year,
        "instalments": [
            {"quarter": "Q1 (Apr–Jun)", "due": f"{y1}-08-15", "amount": q},
            {"quarter": "Q2 (Jul–Sep)", "due": f"{y1}-11-15", "amount": q},
            {"quarter": "Q3 (Oct–Dec)", "due": f"{y2}-02-15", "amount": q},
            {"quarter": "Q4 (Jan–Mar)", "due": f"{y2}-05-15", "amount": total_tax - 3 * q},
        ],
        "return_due": f"{y2}-11-30",
    }


def convert_to_lkr(amount: float, currency: str) -> dict:
    """Convert a foreign amount to LKR. Returns {"error": ...} for unknown currencies."""
    cur = currency.upper().strip()
    if cur not in FX_TO_LKR:
        return {"error": f"Unknown currency {cur}. Supported: {sorted(FX_TO_LKR)}"}
    return {"amount": amount, "currency": cur, "rate": FX_TO_LKR[cur],
            "lkr": int(amount * FX_TO_LKR[cur]), "note": "Illustrative rate"}
