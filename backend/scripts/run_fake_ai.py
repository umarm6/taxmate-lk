"""Run the API with FAKE AI — no OpenRouter key, no cost. For UI development and demos.

    uv run python -m scripts.run_fake_ai          → http://localhost:8000

Chat answers come from tests/fakes.py (scripted, not smart). Invoice uploads
always "read" the same sample invoice.
"""
from datetime import date
from decimal import Decimal

import uvicorn

from app.ai.knowledge import KnowledgeBase, get_knowledge_base
from app.ai.llm import get_model_factory
from app.ai.vision import InvoiceExtraction, get_invoice_reader
from app.config import settings
from app.main import app
from tests.fakes import fake_embed, fake_model_factory


def fake_reader(data: bytes, content_type: str) -> InvoiceExtraction:
    return InvoiceExtraction(invoice_number="INV-2026-014", invoice_date=date(2026, 11, 28),
                             client_name="Northwind Studio Ltd", client_country="United Kingdom",
                             currency="GBP", total_amount=Decimal("1900.00"),
                             looks_foreign=True, confidence=0.91)


kb = KnowledgeBase(fake_embed)
app.dependency_overrides[get_model_factory] = lambda: fake_model_factory
app.dependency_overrides[get_knowledge_base] = lambda: kb
app.dependency_overrides[get_invoice_reader] = lambda: fake_reader
settings.openrouter_api_key = "fake"          # so /api/health reports AI as on

if __name__ == "__main__":
    print("⚠️  FAKE AI mode — answers are scripted, not real.")
    uvicorn.run(app, host="127.0.0.1", port=8000)
