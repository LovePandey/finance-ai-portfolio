"""
Cash-flow forecast + underwriting engine.

This is the "moat" feature from the WerkOS strategy doc: a 13-week rolling
cash-inflow forecast built from a tenant's own invoice/payment history, plus a
risk score that turns that history into a financing decision. It is a
statistical model (trailing average + linear trend + trade seasonality), not a
trained ML model — legitimate for a portfolio demo, but should be described as
such rather than as "AI" in any real product context.
"""
import statistics
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..models import Company, Invoice, InvoiceStatus
from ..seed import SEASONALITY, TODAY


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def weekly_inflows(db: Session, company_id: int, weeks_back: int = 16) -> list[tuple[date, float]]:
    """Actual paid-invoice cash inflow bucketed by ISO week, most recent `weeks_back` weeks."""
    start = TODAY - timedelta(weeks=weeks_back)
    paid = (
        db.query(Invoice)
        .filter(Invoice.company_id == company_id, Invoice.status == InvoiceStatus.paid, Invoice.paid_date >= start)
        .all()
    )
    buckets: dict[date, float] = {}
    cursor = _week_start(start)
    while cursor <= _week_start(TODAY):
        buckets[cursor] = 0.0
        cursor += timedelta(weeks=1)
    for inv in paid:
        wk = _week_start(inv.paid_date)
        if wk in buckets:
            buckets[wk] += inv.amount
    return sorted(buckets.items())


def dso_days(db: Session, company_id: int) -> float:
    cutoff = TODAY - timedelta(days=365)
    paid = (
        db.query(Invoice)
        .filter(Invoice.company_id == company_id, Invoice.status == InvoiceStatus.paid, Invoice.paid_date >= cutoff)
        .all()
    )
    if not paid:
        return 0.0
    days = [(inv.paid_date - inv.issued_date).days for inv in paid]
    return round(statistics.mean(days), 1)


def volatility(inflows: list[tuple[date, float]]) -> float:
    """Coefficient of variation of weekly inflow (0 = perfectly stable)."""
    values = [v for _, v in inflows if v > 0]
    if len(values) < 2:
        return 0.0
    mean = statistics.mean(values)
    if mean == 0:
        return 0.0
    return round(statistics.stdev(values) / mean, 3)


def monthly_volatility(db: Session, company_id: int, months_back: int = 6) -> float:
    """Coefficient of variation of monthly paid-invoice inflow — the risk-scoring
    signal. Weekly buckets are used for the 13-week chart (`weekly_inflows`),
    but weekly totals for a small business are naturally lumpy (a handful of
    invoices per week), so scoring off weekly CoV overstates risk. Monthly
    aggregation averages over enough invoices to reflect real stability."""
    cutoff = TODAY - timedelta(days=months_back * 30)
    paid = (
        db.query(Invoice)
        .filter(Invoice.company_id == company_id, Invoice.status == InvoiceStatus.paid, Invoice.paid_date >= cutoff)
        .all()
    )
    buckets: dict[tuple[int, int], float] = {}
    for inv in paid:
        key = (inv.paid_date.year, inv.paid_date.month)
        buckets[key] = buckets.get(key, 0.0) + inv.amount
    values = list(buckets.values())
    if len(values) < 2:
        return 0.0
    mean = statistics.mean(values)
    if mean == 0:
        return 0.0
    return round(statistics.stdev(values) / mean, 3)


def customer_concentration(db: Session, company_id: int) -> float:
    """Share of last-12-month invoiced amount held by the top 3 customers."""
    cutoff = TODAY - timedelta(days=365)
    invoices = db.query(Invoice).filter(Invoice.company_id == company_id, Invoice.issued_date >= cutoff).all()
    if not invoices:
        return 0.0
    by_customer: dict[int, float] = {}
    total = 0.0
    for inv in invoices:
        by_customer[inv.customer_id] = by_customer.get(inv.customer_id, 0.0) + inv.amount
        total += inv.amount
    if total == 0:
        return 0.0
    top3 = sorted(by_customer.values(), reverse=True)[:3]
    return round(sum(top3) / total, 3)


def forecast_13_week(db: Session, company: Company) -> dict:
    inflows = weekly_inflows(db, company.id, weeks_back=16)
    values = [v for _, v in inflows]
    trailing = values[-8:] if len(values) >= 8 else values
    base = statistics.mean(trailing) if trailing else 0.0

    # simple linear trend over the trailing 12 weeks
    recent = values[-12:] if len(values) >= 12 else values
    trend_per_week = 0.0
    if len(recent) >= 4:
        n = len(recent)
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(recent)
        num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(recent))
        den = sum((i - x_mean) ** 2 for i in range(n)) or 1
        trend_per_week = num / den

    vol = volatility(inflows)
    band = min(max(vol, 0.10), 0.65)  # clamp confidence band width

    weeks = []
    cursor = _week_start(TODAY) + timedelta(weeks=1)
    for i in range(13):
        month = cursor.month
        season = SEASONALITY[company.trade][month]
        expected = max(0.0, (base + trend_per_week * i) * season)
        weeks.append({
            "week_start": cursor,
            "expected_inflow": round(expected, 2),
            "low": round(expected * (1 - band), 2),
            "high": round(expected * (1 + band), 2),
        })
        cursor += timedelta(weeks=1)

    return {
        "company_id": company.id,
        "weeks": weeks,
        "dso_days": dso_days(db, company.id),
        "volatility": vol,
        "customer_concentration": customer_concentration(db, company.id),
    }


def underwrite(db: Session, company: Company) -> dict:
    """Map forecast stability signals into a financing tier + terms."""
    dso = dso_days(db, company.id)
    vol = monthly_volatility(db, company.id)
    concentration = customer_concentration(db, company.id)

    cutoff = TODAY - timedelta(days=180)
    disputed_count = (
        db.query(Invoice)
        .filter(Invoice.company_id == company.id, Invoice.status == InvoiceStatus.disputed, Invoice.issued_date >= cutoff)
        .count()
    )
    total_recent = db.query(Invoice).filter(Invoice.company_id == company.id, Invoice.issued_date >= cutoff).count()
    dispute_rate = (disputed_count / total_recent) if total_recent else 0.0

    tenure_months = (TODAY.year - company.onboarded_at.year) * 12 + (TODAY.month - company.onboarded_at.month)

    # Financing eligibility gate: 6 months of platform payment history,
    # UNLESS the tenant came in via acquisition with pre-existing payment
    # history (the v2 shortcut flagged as unvalidated in the handoff — kept
    # here, surfaced explicitly in `reasons` rather than silently assumed).
    reasons = []
    if tenure_months < 6 and not company.is_acquired_base:
        return {
            "company_id": company.id, "risk_score": 0.0, "tier": "Ineligible",
            "advance_rate": None, "fee_bps": None, "offered_limit": None,
            "reasons": ["platform_history_lt_6mo"],
        }
    if tenure_months < 6 and company.is_acquired_base:
        reasons.append("acquired_history_substituted_for_platform_tenure_unvalidated")

    score = 100.0
    score -= min(dso, 60) * 0.5                       # slower payers = higher risk
    score -= min(vol, 1.5) * 35                        # unstable monthly inflow = higher risk
    score -= max(0.0, concentration - 0.5) * 60         # penalize only concentration above 50%
    score -= dispute_rate * 120
    score = max(0.0, min(100.0, round(score, 1)))

    if dso > 45:
        reasons.append(f"dso_{round(dso)}d_above_45d_threshold")
    if vol > 0.6:
        reasons.append("inflow_volatility_high")
    if concentration > 0.65:
        reasons.append("top3_customer_concentration_above_65pct")
    if dispute_rate > 0.05:
        reasons.append("dispute_rate_above_5pct")
    if not reasons:
        reasons.append("stable_payment_history")

    inflows = weekly_inflows(db, company.id, weeks_back=16)
    avg_weekly = statistics.mean([v for _, v in inflows]) if inflows else 0.0
    monthly_volume = avg_weekly * 4.33

    if score >= 70:
        tier, advance_rate, fee_bps = "Eligible", 0.85, 180
    elif score >= 45:
        tier, advance_rate, fee_bps = "Watch", 0.70, 260
    else:
        tier, advance_rate, fee_bps = "Decline", None, None

    offered_limit = round(monthly_volume * advance_rate, 2) if advance_rate else None

    return {
        "company_id": company.id,
        "risk_score": score,
        "tier": tier,
        "advance_rate": advance_rate,
        "fee_bps": fee_bps,
        "offered_limit": offered_limit,
        "reasons": reasons,
    }
