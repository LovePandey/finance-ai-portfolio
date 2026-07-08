from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Company, Invoice, InvoiceStatus, PaymentMethod
from ..schemas import DashboardSummary
from ..seed import TODAY
from ..services.tripwires import compute_tripwires

router = APIRouter(prefix="/api/companies/{company_id}/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardSummary)
def get_dashboard(company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")

    invoices = db.query(Invoice).filter(Invoice.company_id == company_id).all()
    open_total = sum(i.amount for i in invoices if i.status in (InvoiceStatus.sent, InvoiceStatus.overdue))
    overdue_total = sum(i.amount for i in invoices if i.status == InvoiceStatus.overdue)
    cutoff = TODAY - timedelta(days=30)
    paid_30d = sum(i.amount for i in invoices if i.status == InvoiceStatus.paid and i.paid_date and i.paid_date >= cutoff)
    queue = sum(
        1 for i in invoices
        if i.status == InvoiceStatus.paid and i.payment_method == PaymentMethod.manual_transfer and not i.reconciled
    )

    return {
        "company": company,
        "open_invoice_total": round(open_total, 2),
        "overdue_invoice_total": round(overdue_total, 2),
        "paid_last_30d": round(paid_30d, 2),
        "reconciliation_queue": queue,
        "tripwires": compute_tripwires(db),
    }
