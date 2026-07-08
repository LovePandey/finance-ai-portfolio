import enum

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Enum, Boolean
from sqlalchemy.orm import relationship

from .database import Base


class Trade(str, enum.Enum):
    shk = "SHK"  # Sanitär/Heizung/Klima
    elektro = "Elektro"
    maler = "Maler"


class CustomerType(str, enum.Enum):
    hausverwaltung = "Hausverwaltung"
    privat = "Privat"
    gewerbe = "Gewerbe"


class InvoiceStatus(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    overdue = "overdue"
    paid = "paid"
    disputed = "disputed"


class PaymentMethod(str, enum.Enum):
    pay_by_bank = "pay_by_bank"       # WerkOS-native reconciled rail
    manual_transfer = "manual_transfer"  # Überweisung outside the platform


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    trade = Column(Enum(Trade), nullable=False)
    city = Column(String, nullable=False)
    employees = Column(Integer, nullable=False)
    onboarded_at = Column(Date, nullable=False)
    is_acquired_base = Column(Boolean, default=False)  # migrated from acquisition vs organic signup
    subscription_fee = Column(Float, nullable=False, default=149.0)  # EUR/month SaaS ARPU
    cac = Column(Float, nullable=False, default=1200.0)  # assumed acquisition cost

    customers = relationship("Customer", back_populates="company")
    jobs = relationship("Job", back_populates="company")
    invoices = relationship("Invoice", back_populates="company")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String, nullable=False)
    type = Column(Enum(CustomerType), nullable=False)

    company = relationship("Company", back_populates="customers")
    jobs = relationship("Job", back_populates="customer")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    title = Column(String, nullable=False)
    scheduled_date = Column(Date, nullable=False)
    completed = Column(Boolean, default=True)

    company = relationship("Company", back_populates="jobs")
    customer = relationship("Customer", back_populates="jobs")
    invoice = relationship("Invoice", back_populates="job", uselist=False)


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)

    number = Column(String, nullable=False)  # e.g. RE-2026-0143
    issued_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)  # gross, EUR
    status = Column(Enum(InvoiceStatus), nullable=False, default=InvoiceStatus.sent)
    payment_method = Column(Enum(PaymentMethod), nullable=True)
    paid_date = Column(Date, nullable=True)
    is_xrechnung = Column(Boolean, default=True)  # e-invoicing (EN 16931 / XRechnung) compliant
    reconciled = Column(Boolean, default=True)  # False = paid but not yet bank-matched

    company = relationship("Company", back_populates="invoices")
    customer = relationship("Customer")
    job = relationship("Job", back_populates="invoice")


class FinancingOffer(Base):
    __tablename__ = "financing_offers"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    generated_at = Column(DateTime, nullable=False)

    risk_score = Column(Float, nullable=False)       # 0-100, higher = safer
    tier = Column(String, nullable=False)             # Eligible / Watch / Decline
    advance_rate = Column(Float, nullable=True)        # % of invoice value advanced
    fee_bps = Column(Integer, nullable=True)           # pricing in basis points
    offered_limit = Column(Float, nullable=True)       # EUR working-capital limit
    reasons = Column(String, nullable=False)           # comma-joined explanation tags

    company = relationship("Company")
