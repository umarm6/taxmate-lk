"""Read an invoice image with a vision model → structured data."""
import base64
from datetime import date
from decimal import Decimal
from typing import Callable

from fastapi import Depends
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.ai.llm import ModelFactory, get_model_factory


class InvoiceExtraction(BaseModel):
    invoice_number: str | None = Field(description="Invoice number, or null")
    invoice_date: date | None = Field(description="Invoice or payment date, or null")
    client_name: str | None = Field(description="Who the invoice is billed to")
    client_country: str | None = Field(description="Client's country, if visible")
    currency: str | None = Field(description="ISO code like USD, GBP, EUR, AUD, LKR")
    total_amount: Decimal | None = Field(description="The total due/paid, as a number")
    looks_foreign: bool | None = Field(description="True if the client is outside Sri Lanka")
    confidence: float = Field(description="0–1: how clearly the key numbers could be read")


PROMPT = ("You read freelancers' invoices and payment receipts. Extract the fields. "
          "Use null for anything you cannot read clearly. Never invent numbers. "
          "Lower `confidence` if the image is blurry, cropped or handwritten.")

InvoiceReader = Callable[[bytes, str], InvoiceExtraction]


def make_reader(model_factory: ModelFactory) -> InvoiceReader:
    def read_invoice(image: bytes, content_type: str) -> InvoiceExtraction:
        data_url = f"data:{content_type};base64,{base64.b64encode(image).decode()}"
        model = model_factory("vision").with_structured_output(InvoiceExtraction)
        return model.invoke([HumanMessage(content=[
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": data_url}},
        ])])
    return read_invoice


def get_invoice_reader(model_factory: ModelFactory = Depends(get_model_factory)) -> InvoiceReader:
    """FastAPI dependency (tests override it with a fake reader)."""
    return make_reader(model_factory)
