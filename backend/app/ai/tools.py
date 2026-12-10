"""The tools each AI agent can call.

SECURITY: tools are built PER REQUEST by `build_tools(user_id, ...)`. The user id
comes from the logged-in JWT and is captured in a closure — it is NOT a tool
argument, so the model can never read or write another user's data, whatever
the prompt says.
"""
from datetime import date
from decimal import Decimal

from langchain_core.tools import BaseTool, tool

from app.ai.knowledge import KnowledgeBase
from app.db import SessionFactory
from app.expenses import service as expense_service
from app.expenses.schemas import ExpenseCreate
from app.income import service as income_service
from app.income.schemas import IncomeCreate
from app.models.expense import EXPENSE_CATEGORIES
from app.tax.calculator import calculate_tax, convert_to_lkr, payment_schedule
from app.tax.rules import DEFAULT_YEAR
from app.tax.years import year_of


def build_tools(user_id: int, session_factory: SessionFactory, kb: KnowledgeBase,
                today: date) -> dict[str, list[BaseTool]]:
    """Return {agent_name: [tools]} for ONE user and ONE request."""

    # ─── Calculator agent: pure maths, no user data ──────────────────
    @tool
    def convert_currency(amount: float, currency: str) -> dict:
        """Convert an amount in USD/EUR/GBP/AUD/SGD/INR to Sri Lankan rupees (LKR)."""
        return convert_to_lkr(amount, currency)

    @tool
    def estimate_tax(foreign_income_lkr: int = 0, local_income_lkr: int = 0,
                     expenses_lkr: int = 0, remitted_via_sl_bank: bool = True) -> dict:
        """Estimate ANNUAL Sri Lankan income tax. All amounts are YEARLY, in LKR.
        foreign_income_lkr: fees from overseas clients. local_income_lkr: other local income.
        expenses_lkr: allowable business expenses. remitted_via_sl_bank: paid into a Sri Lankan bank."""
        return calculate_tax(foreign_income_lkr, local_income_lkr, expenses_lkr, remitted_via_sl_bank)

    @tool
    def instalment_schedule(total_tax: int) -> dict:
        """Quarterly instalment due dates/amounts and the return deadline for a yearly tax in LKR."""
        return payment_schedule(total_tax)

    # ─── Rules agent: RAG search ─────────────────────────────────────
    @tool
    def search_tax_rules(query: str) -> list[dict]:
        """Search TaxMate's Sri Lankan tax notes: relief, rates, the freelancer 15% rule, TIN,
        instalments, return deadline, deductible expenses, VAT/SSCL, Budget 2027 proposals.
        Search in English for best results."""
        return [{"source": h["source"], "section": h["section"], "text": h["text"]}
                for h in kb.search(query, k=3)]

    # ─── Bookkeeper agent: reads/writes THIS user's ledger ───────────
    @tool
    def get_my_year_summary(year: str = "") -> dict:
        """The user's saved income and expenses for a tax year (default: current), with monthly
        totals, projection for the full year, estimated tax and the next instalment."""
        with session_factory() as session:
            return income_service.summarize(session, user_id, year or year_of(today), today)

    @tool
    def list_my_recent_income(limit: int = 10) -> list[dict]:
        """The user's most recent income payments (newest first)."""
        with session_factory() as session:
            rows, _ = income_service.list_income(session, user_id, limit=min(limit, 50))
            return [{"id": r.id, "date": str(r.received_on), "client": r.client,
                     "amount": f"{r.amount} {r.currency}", "lkr": r.amount_lkr} for r in rows]

    @tool
    def record_income(received_on: str, client: str, amount: float, currency: str,
                      is_foreign: bool = True, remitted_via_sl_bank: bool = True,
                      description: str = "") -> dict:
        """Save ONE payment the user received to their ledger. received_on: YYYY-MM-DD.
        Only call this after the user has clearly confirmed the details."""
        try:
            data = IncomeCreate(received_on=received_on, client=client, amount=Decimal(str(amount)),
                                currency=currency, is_foreign=is_foreign,
                                remitted_via_sl_bank=remitted_via_sl_bank, description=description)
        except ValueError as e:                  # validation errors go back to the model
            return {"saved": False, "error": str(e)}
        with session_factory() as session:
            row = income_service.create_income(session, user_id, data, source="chat")
            return {"saved": True, "id": row.id, "amount_lkr": row.amount_lkr,
                    "year": year_of(row.received_on)}

    @tool
    def record_expense(spent_on: str, category: str, amount_lkr: int, description: str = "") -> dict:
        """Save ONE business expense in LKR. spent_on: YYYY-MM-DD.
        category: platform_fees, software, internet, equipment, coworking, home_office or other.
        Only call this after the user has clearly confirmed the details."""
        try:
            data = ExpenseCreate(spent_on=spent_on, category=category,
                                 amount_lkr=amount_lkr, description=description)
        except ValueError as e:
            return {"saved": False, "error": str(e), "categories": EXPENSE_CATEGORIES}
        with session_factory() as session:
            row = expense_service.create_expense(session, user_id, data)
            return {"saved": True, "id": row.id, "amount_lkr": row.amount_lkr}

    return {
        "calculator": [convert_currency, estimate_tax, instalment_schedule],
        "rules": [search_tax_rules],
        "bookkeeper": [get_my_year_summary, list_my_recent_income, record_income, record_expense,
                       instalment_schedule],
    }


__all__ = ["build_tools", "DEFAULT_YEAR"]
