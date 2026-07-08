"""
Platform-wide health tripwires — canonical thresholds carried over from the
WerkOS strategy doc / operating plan / model cockpit, computed here from the
seeded tenant base instead of hardcoded:

  - payments attach among mature tenants < 30%  -> thesis dead
  - acquired-base retention < 84% (>4%/qtr churn) -> freeze migration
  - blended CAC payback > 18 months              -> CAC broken

Payback intentionally excludes financing revenue (decision: the four revenue
layers are modeled separately, never blended into one fintech line) — it only
reflects SaaS + payments gross profit per account, per the handoff.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from ..models import Company, Invoice, InvoiceStatus, PaymentMethod
from ..seed import TODAY, SAAS_GM, PAYMENTS_GM, PAYMENTS_TAKE_RATE


def _status(value: float, green_if, amber_if) -> str:
    if green_if(value):
        return "green"
    if amber_if(value):
        return "amber"
    return "red"


def payments_attach_rate(db: Session) -> dict:
    cutoff = TODAY - timedelta(days=180)
    mature_ids = [c.id for c in db.query(Company).all()
                  if (TODAY.year - c.onboarded_at.year) * 12 + (TODAY.month - c.onboarded_at.month) >= 6]
    if not mature_ids:
        return {"value": 0.0, "status": "red", "detail": "No mature tenants yet."}

    paid = db.query(Invoice).filter(
        Invoice.company_id.in_(mature_ids), Invoice.status == InvoiceStatus.paid, Invoice.paid_date >= cutoff
    ).all()
    if not paid:
        return {"value": 0.0, "status": "red", "detail": "No paid invoices among mature tenants."}

    pbb = sum(1 for inv in paid if inv.payment_method == PaymentMethod.pay_by_bank)
    rate = pbb / len(paid)
    status = _status(rate, lambda v: v >= 0.40, lambda v: v >= 0.30)
    return {
        "value": round(rate * 100, 1),
        "status": status,
        "detail": f"{pbb}/{len(paid)} paid invoices via Pay-by-Bank across {len(mature_ids)} mature tenants (last 180d).",
    }


def acquired_base_retention(db: Session) -> dict:
    cutoff = TODAY - timedelta(days=60)
    acquired = db.query(Company).filter(Company.is_acquired_base == True).all()  # noqa: E712
    if not acquired:
        return {"value": 100.0, "status": "green", "detail": "No acquired-base tenants yet."}

    active = 0
    for c in acquired:
        has_recent = db.query(Invoice).filter(
            Invoice.company_id == c.id, Invoice.issued_date >= cutoff
        ).first() is not None
        if has_recent:
            active += 1
    rate = active / len(acquired)
    status = _status(rate, lambda v: v >= 0.90, lambda v: v >= 0.84)
    return {
        "value": round(rate * 100, 1),
        "status": status,
        "detail": f"{active}/{len(acquired)} acquired-base tenants active in the last 60 days.",
    }


def blended_cac_payback(db: Session) -> dict:
    cutoff = TODAY - timedelta(days=90)
    companies = db.query(Company).all()
    paybacks = []
    for c in companies:
        pbb_volume = db.query(Invoice).filter(
            Invoice.company_id == c.id, Invoice.status == InvoiceStatus.paid,
            Invoice.payment_method == PaymentMethod.pay_by_bank, Invoice.paid_date >= cutoff,
        ).all()
        monthly_pbb_volume = sum(inv.amount for inv in pbb_volume) / 3
        monthly_gp = c.subscription_fee * SAAS_GM + monthly_pbb_volume * PAYMENTS_TAKE_RATE * PAYMENTS_GM
        if monthly_gp > 0:
            paybacks.append(c.cac / monthly_gp)

    if not paybacks:
        return {"value": 0.0, "status": "red", "detail": "No gross profit data yet."}

    blended = sum(paybacks) / len(paybacks)
    status = _status(blended, lambda v: v <= 14, lambda v: v <= 18)
    return {
        "value": round(blended, 1),
        "status": status,
        "detail": f"Mean CAC payback across {len(paybacks)} tenants (SaaS + payments GM only, financing excluded).",
    }


def compute_tripwires(db: Session) -> list[dict]:
    attach = payments_attach_rate(db)
    retention = acquired_base_retention(db)
    payback = blended_cac_payback(db)
    return [
        {"key": "payments_attach", "label": "Payments Attach (mature tenants)", "value": attach["value"],
         "threshold": 30.0, "unit": "%", "status": attach["status"], "detail": attach["detail"]},
        {"key": "acquired_retention", "label": "Acquired-Base Retention", "value": retention["value"],
         "threshold": 84.0, "unit": "%", "status": retention["status"], "detail": retention["detail"]},
        {"key": "cac_payback", "label": "Blended CAC Payback", "value": payback["value"],
         "threshold": 18.0, "unit": "mo", "status": payback["status"], "detail": payback["detail"]},
    ]
