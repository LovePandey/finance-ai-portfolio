"""
Seeds a synthetic but structurally realistic WerkOS demo tenant base.

One "hero" tenant (Mustermann SHK GmbH) carries full customer/job/invoice
detail for the operational dashboard. The remaining tenants are lighter-weight
but generated with the same seasonality/DSO/adoption logic so the platform-wide
tripwire metrics (payments attach, acquired-base retention, CAC payback) are
computed from real generated behavior rather than hardcoded numbers.

Modeling assumptions (tagged so they're easy to find and revisit):
  ASSUMPTION: SaaS gross margin 80%, payments gross margin 60% (Toast Q4'25 anchor
              for SaaS GM; payments GM is a placeholder, not sourced).
  ASSUMPTION: payments blended take rate 35bps (per handoff, EU IFR-capped vs Toast's 48-51bps).
  ASSUMPTION: pay-by-bank attach ramps with tenant tenure, adoption(tenure_months)
              below, loosely tracking the cockpit's [0.25, 0.6, 0.85, 1, 1] annual ramp.
"""
import random
from datetime import date, timedelta

from .database import Base, engine, SessionLocal
from .models import (
    Company, Customer, Job, Invoice,
    Trade, CustomerType, InvoiceStatus, PaymentMethod,
)

random.seed(42)

TODAY = date(2026, 7, 8)

SAAS_GM = 0.80
PAYMENTS_GM = 0.60
PAYMENTS_TAKE_RATE = 0.0035  # 35bps

JOB_TITLES = {
    Trade.shk: ["Heizungswartung", "Bad-Sanierung", "Rohrbruch-Reparatur",
                "Klimaanlage Installation", "Warmwasserspeicher Tausch", "Heizkessel Austausch"],
    Trade.elektro: ["Sicherungskasten Erneuerung", "E-Check", "Wallbox Installation",
                    "Beleuchtung Umbau", "Verteilerkasten Wartung"],
    Trade.maler: ["Fassadenanstrich", "Innenanstrich Wohnung", "Tapezierarbeiten",
                  "Waermedaemmung Fassade"],
}

JOB_VALUE_RANGE = {
    Trade.shk: (350, 2200),
    Trade.elektro: (250, 1800),
    Trade.maler: (600, 4500),
}

# Monthly demand multiplier by trade — heating trades peak in shoulder seasons,
# painters peak in summer.
SEASONALITY = {
    Trade.shk: {1: 1.3, 2: 1.2, 3: 1.0, 4: 0.8, 5: 0.8, 6: 1.0, 7: 1.1, 8: 1.0, 9: 1.0, 10: 1.2, 11: 1.4, 12: 1.3},
    Trade.elektro: {m: 1.0 for m in range(1, 13)},
    Trade.maler: {1: 0.6, 2: 0.7, 3: 0.9, 4: 1.1, 5: 1.3, 6: 1.4, 7: 1.4, 8: 1.3, 9: 1.2, 10: 1.0, 11: 0.7, 12: 0.6},
}

CITIES = ["Muenchen", "Augsburg", "Nuernberg", "Regensburg", "Ingolstadt",
          "Rosenheim", "Landshut", "Wuerzburg", "Passau", "Ulm", "Kempten", "Fuerth"]

HAUSVERWALTUNG_NAMES = ["Hausverwaltung Nordost", "WEG Verwaltung Bavaria", "Immobilien Sued Verwaltung",
                        "Hausverwaltung Altstadt", "Grund & Boden Verwaltung"]
GEWERBE_NAMES = ["Zur Post Gastronomie", "Baecker Hoffmann", "Autohaus Reiter",
                 "Hotel Alpenblick", "Kanzlei Weber", "Fitnessstudio Vital"]
PRIVAT_SURNAMES = ["Huber", "Gruber", "Wagner", "Schmid", "Bauer", "Mayer", "Fischer", "Wolf", "Vogel", "Braun"]


def _adoption_rate(tenure_months: int) -> float:
    """Pay-by-Bank attach probability as a function of tenant tenure."""
    if tenure_months <= 3:
        return 0.15
    if tenure_months <= 12:
        return 0.25 + (tenure_months - 3) * (0.35 / 9)
    if tenure_months <= 24:
        return 0.60 + (tenure_months - 12) * (0.25 / 12)
    return 0.85


def _make_customers(company: Company) -> list[Customer]:
    n = random.randint(6, 10)
    customers = []
    for _ in range(n):
        roll = random.random()
        if roll < 0.5:
            ctype = CustomerType.hausverwaltung
            name = random.choice(HAUSVERWALTUNG_NAMES) + f" {random.randint(1,9)}"
        elif roll < 0.7:
            ctype = CustomerType.gewerbe
            name = random.choice(GEWERBE_NAMES)
        else:
            ctype = CustomerType.privat
            name = f"Familie {random.choice(PRIVAT_SURNAMES)}"
        customers.append(Customer(company=company, name=name, type=ctype))
    return customers


def _generate_activity(db, company: Company, customers, churn_after_months: int | None):
    """Generate jobs + invoices from onboarding through today (or until churn)."""
    tenure_total = (TODAY.year - company.onboarded_at.year) * 12 + (TODAY.month - company.onboarded_at.month)
    active_months = churn_after_months if churn_after_months is not None else tenure_total
    active_months = max(1, min(active_months, tenure_total))

    base_jobs_per_month = max(2, company.employees // 2)
    invoice_counter = 1

    cursor = date(company.onboarded_at.year, company.onboarded_at.month, 1)
    for m in range(active_months):
        month_date = cursor
        month_num = ((cursor.month - 1 + m) % 12) + 1
        year_offset = (cursor.month - 1 + m) // 12
        month_year = cursor.year + year_offset

        seasonality = SEASONALITY[company.trade][month_num]
        n_jobs = max(1, round(base_jobs_per_month * seasonality * random.uniform(0.8, 1.2)))
        tenure_at_month = m + 1
        adoption = _adoption_rate(tenure_at_month)

        for _ in range(n_jobs):
            day = random.randint(1, 27)
            try:
                scheduled = date(month_year, month_num, day)
            except ValueError:
                continue
            if scheduled > TODAY:
                continue

            customer = random.choice(customers)
            title = random.choice(JOB_TITLES[company.trade])
            job = Job(company=company, customer=customer, title=title, scheduled_date=scheduled, completed=True)
            db.add(job)
            db.flush()

            lo, hi = JOB_VALUE_RANGE[company.trade]
            amount = round(random.uniform(lo, hi), 2)
            issued = scheduled + timedelta(days=random.randint(0, 3))

            is_b2b = customer.type in (CustomerType.hausverwaltung, CustomerType.gewerbe)
            terms_days = 14 if is_b2b else 21
            due = issued + timedelta(days=terms_days)

            method = PaymentMethod.pay_by_bank if random.random() < adoption else PaymentMethod.manual_transfer

            # DSO jitter: most pay near terms, a tail pays very late
            if random.random() < 0.06:
                status = InvoiceStatus.disputed
                paid_date = None
                reconciled = True
            else:
                dso_jitter = int(random.gauss(0, 6) + (8 if random.random() < 0.15 else 0))
                paid_date = due + timedelta(days=dso_jitter)
                if paid_date > TODAY:
                    paid_date = None
                    status = InvoiceStatus.overdue if due < TODAY else InvoiceStatus.sent
                    reconciled = True
                else:
                    status = InvoiceStatus.paid
                    recent = (TODAY - paid_date).days <= 10
                    reconciled = not (method == PaymentMethod.manual_transfer and recent and random.random() < 0.5)

            invoice = Invoice(
                company=company, customer=customer, job=job,
                number=f"RE-{month_year}-{invoice_counter:04d}",
                issued_date=issued, due_date=due, amount=amount,
                status=status,
                payment_method=method if status == InvoiceStatus.paid else (method if status != InvoiceStatus.disputed else None),
                paid_date=paid_date,
                is_xrechnung=random.random() < 0.7,
                reconciled=reconciled,
            )
            invoice_counter += 1
            db.add(invoice)


TENANTS = [
    # hero tenant — full detail, shown in the operational dashboard
    dict(name="Mustermann SHK GmbH", trade=Trade.shk, city="Muenchen", employees=14,
         onboarded_months_ago=20, is_acquired_base=False, cac=1400.0, subscription_fee=189.0, churn_after=None),

    # organic cohort
    dict(name="Elektro Baumann", trade=Trade.elektro, city="Augsburg", employees=6,
         onboarded_months_ago=16, is_acquired_base=False, cac=1100.0, subscription_fee=99.0, churn_after=None),
    dict(name="Maler Team Rosenheim", trade=Trade.maler, city="Rosenheim", employees=5,
         onboarded_months_ago=10, is_acquired_base=False, cac=950.0, subscription_fee=99.0, churn_after=None),
    dict(name="Sanitaer Nuernberg eG", trade=Trade.shk, city="Nuernberg", employees=9,
         onboarded_months_ago=7, is_acquired_base=False, cac=1250.0, subscription_fee=149.0, churn_after=None),

    # acquired (buy-and-build) cohort — 7 tenants, 2 churn mid-period to stress retention
    dict(name="Waerme & Wasser Regensburg", trade=Trade.shk, city="Regensburg", employees=11,
         onboarded_months_ago=18, is_acquired_base=True, cac=520.0, subscription_fee=149.0, churn_after=None),
    dict(name="Elektro Vogel Ingolstadt", trade=Trade.elektro, city="Ingolstadt", employees=8,
         onboarded_months_ago=18, is_acquired_base=True, cac=480.0, subscription_fee=99.0, churn_after=None),
    dict(name="Maler Landshut GmbH", trade=Trade.maler, city="Landshut", employees=4,
         onboarded_months_ago=15, is_acquired_base=True, cac=440.0, subscription_fee=99.0, churn_after=None),
    dict(name="SHK Wuerzburg Meisterbetrieb", trade=Trade.shk, city="Wuerzburg", employees=7,
         onboarded_months_ago=14, is_acquired_base=True, cac=500.0, subscription_fee=149.0, churn_after=None),
    dict(name="Elektro Passau Team", trade=Trade.elektro, city="Passau", employees=5,
         onboarded_months_ago=13, is_acquired_base=True, cac=460.0, subscription_fee=99.0, churn_after=8),   # churned
    dict(name="Ulmer Sanitaertechnik", trade=Trade.shk, city="Ulm", employees=6,
         onboarded_months_ago=12, is_acquired_base=True, cac=510.0, subscription_fee=149.0, churn_after=None),
    dict(name="Maler Kempten & Sohn", trade=Trade.maler, city="Kempten", employees=3,
         onboarded_months_ago=11, is_acquired_base=True, cac=430.0, subscription_fee=99.0, churn_after=5),    # churned

    # organic, freshly onboarded
    dict(name="Fuerther Elektro Service", trade=Trade.elektro, city="Fuerth", employees=4,
         onboarded_months_ago=4, is_acquired_base=False, cac=1050.0, subscription_fee=99.0, churn_after=None),
]


def _months_ago(n: int) -> date:
    year = TODAY.year
    month = TODAY.month - n
    while month <= 0:
        month += 12
        year -= 1
    return date(year, month, 1)


def seed_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for t in TENANTS:
            company = Company(
                name=t["name"], trade=t["trade"], city=t["city"], employees=t["employees"],
                onboarded_at=_months_ago(t["onboarded_months_ago"]),
                is_acquired_base=t["is_acquired_base"],
                subscription_fee=t["subscription_fee"], cac=t["cac"],
            )
            db.add(company)
            db.flush()
            customers = _make_customers(company)
            db.add_all(customers)
            db.flush()
            _generate_activity(db, company, customers, t["churn_after"])
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    print("WerkOS demo database seeded.")
