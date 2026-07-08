from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class CustomerOut(BaseModel):
    id: int
    name: str
    type: str

    class Config:
        from_attributes = True


class CompanyOut(BaseModel):
    id: int
    name: str
    trade: str
    city: str
    employees: int
    onboarded_at: date
    is_acquired_base: bool

    class Config:
        from_attributes = True


class JobOut(BaseModel):
    id: int
    title: str
    scheduled_date: date
    completed: bool
    customer: CustomerOut

    class Config:
        from_attributes = True


class InvoiceOut(BaseModel):
    id: int
    number: str
    issued_date: date
    due_date: date
    amount: float
    status: str
    payment_method: Optional[str]
    paid_date: Optional[date]
    is_xrechnung: bool
    reconciled: bool
    customer: CustomerOut

    class Config:
        from_attributes = True


class ReconcileRequest(BaseModel):
    invoice_id: int


class ForecastWeek(BaseModel):
    week_start: date
    expected_inflow: float
    low: float
    high: float


class ForecastOut(BaseModel):
    company_id: int
    generated_at: datetime
    weeks: list[ForecastWeek]
    dso_days: float
    volatility: float
    customer_concentration: float


class FinancingOfferOut(BaseModel):
    company_id: int
    generated_at: datetime
    risk_score: float
    tier: str
    advance_rate: Optional[float]
    fee_bps: Optional[int]
    offered_limit: Optional[float]
    reasons: list[str]


class TripwireOut(BaseModel):
    key: str
    label: str
    value: float
    threshold: float
    unit: str
    status: str  # green / amber / red
    detail: str


class DashboardSummary(BaseModel):
    company: CompanyOut
    open_invoice_total: float
    overdue_invoice_total: float
    paid_last_30d: float
    reconciliation_queue: int
    tripwires: list[TripwireOut]
