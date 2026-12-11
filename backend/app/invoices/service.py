"""Invoice upload → vision → user checks → confirm into the income ledger.

Human-in-the-loop: the AI only PROPOSES values. Nothing reaches the ledger
until the user reviews and confirms them.
"""
import uuid
from pathlib import Path
from app.ai.llm import friendly_ai_error

from sqlmodel import Session, col, select

from app.ai.vision import InvoiceReader
from app.config import settings
from app.income import service as income_service
from app.invoices.schemas import InvoiceConfirm
from app.models.invoice import Invoice

ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def save_upload(user_id: int, data: bytes, content_type: str) -> str:
    """Save under uploads/<user_id>/<random>.ext. Random names: users can't guess or overwrite files."""
    folder = Path(settings.upload_dir) / str(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}{ALLOWED_TYPES[content_type]}"
    path.write_bytes(data)
    return str(path)


def create_from_upload(session: Session, user_id: int, filename: str, content_type: str,
                       data: bytes, reader: InvoiceReader) -> Invoice:
    invoice = Invoice(user_id=user_id, original_filename=filename[:255], content_type=content_type,
                      file_path=save_upload(user_id, data, content_type))
    try:
        result = reader(data, content_type)
        invoice.client = result.client_name
        invoice.client_country = result.client_country
        invoice.invoice_number = result.invoice_number
        invoice.invoice_date = result.invoice_date
        invoice.currency = (result.currency or "").upper()[:3] or None
        invoice.total_amount = result.total_amount
        invoice.looks_foreign = result.looks_foreign
        invoice.confidence = result.confidence
        invoice.raw = result.model_dump(mode="json")
    except Exception as e:  # noqa: BLE001 — keep the upload, show the error to the user
        invoice.status = "failed"
        invoice.error = friendly_ai_error(e)[:500]
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return invoice


def list_invoices(session: Session, user_id: int) -> list[Invoice]:
    q = select(Invoice).where(Invoice.user_id == user_id).order_by(col(Invoice.id).desc())
    return list(session.exec(q))


def get_invoice(session: Session, user_id: int, invoice_id: int) -> Invoice | None:
    inv = session.get(Invoice, invoice_id)
    return inv if inv and inv.user_id == user_id else None


def confirm(session: Session, invoice: Invoice, data: InvoiceConfirm) -> Invoice:
    income = income_service.create_income(session, invoice.user_id, data, source="invoice")
    invoice.status = "confirmed"
    invoice.income_id = income.id
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return invoice


def delete(session: Session, invoice: Invoice) -> None:
    Path(invoice.file_path).unlink(missing_ok=True)
    session.delete(invoice)
    session.commit()
