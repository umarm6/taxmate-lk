"""Invoice endpoints: upload (multipart), list, confirm, view file, delete."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.ai.vision import InvoiceReader, get_invoice_reader
from app.auth.deps import CurrentUser
from app.config import settings
from app.db import SessionDep
from app.invoices import service
from app.invoices.schemas import InvoiceConfirm, InvoiceRead
from app.models.invoice import Invoice

router = APIRouter(prefix="/api/invoices", tags=["invoices"])


def owned_invoice(invoice_id: int, user: CurrentUser, session: SessionDep) -> Invoice:
    inv = service.get_invoice(session, user.id, invoice_id)
    if inv is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv


OwnedInvoice = Annotated[Invoice, Depends(owned_invoice)]


@router.post("", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
def upload(user: CurrentUser, session: SessionDep,
           reader: Annotated[InvoiceReader, Depends(get_invoice_reader)],
           file: UploadFile = File(description="JPG, PNG or WEBP, max 5 MB")):
    if file.content_type not in service.ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail="Upload a JPG, PNG or WEBP image")
    data = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)   # read at most limit+1 bytes
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Image is larger than {settings.max_upload_mb} MB")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    return service.create_from_upload(session, user.id, file.filename or "invoice",
                                      file.content_type, data, reader)


@router.get("", response_model=list[InvoiceRead])
def list_all(user: CurrentUser, session: SessionDep):
    return service.list_invoices(session, user.id)


@router.post("/{invoice_id}/confirm", response_model=InvoiceRead)
def confirm(body: InvoiceConfirm, inv: OwnedInvoice, session: SessionDep):
    if inv.status == "confirmed":
        raise HTTPException(status_code=409, detail="Invoice already saved to your ledger")
    return service.confirm(session, inv, body)


@router.get("/{invoice_id}/file")
def get_file(inv: OwnedInvoice):
    return FileResponse(inv.file_path, media_type=inv.content_type, filename=inv.original_filename)


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(inv: OwnedInvoice, session: SessionDep):
    service.delete(session, inv)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
