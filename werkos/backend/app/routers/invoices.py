from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Invoice, InvoiceStatus, PaymentMethod
from ..schemas import InvoiceOut

router = APIRouter(prefix="/api/companies/{company_id}", tags=["invoices"])


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(company_id: int, status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Invoice).options(joinedload(Invoice.customer)).filter(Invoice.company_id == company_id)
    if status:
        q = q.filter(Invoice.status == status)
    return q.order_by(Invoice.issued_date.desc()).limit(150).all()


@router.get("/reconciliation-queue", response_model=list[InvoiceOut])
def reconciliation_queue(company_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Invoice)
        .options(joinedload(Invoice.customer))
        .filter(
            Invoice.company_id == company_id,
            Invoice.status == InvoiceStatus.paid,
            Invoice.payment_method == PaymentMethod.manual_transfer,
            Invoice.reconciled == False,  # noqa: E712
        )
        .order_by(Invoice.paid_date.desc())
        .all()
    )


@router.post("/invoices/{invoice_id}/reconcile", response_model=InvoiceOut)
def reconcile_invoice(company_id: int, invoice_id: int, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == company_id).first()
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    invoice.reconciled = True
    db.commit()
    db.refresh(invoice)
    return invoice
