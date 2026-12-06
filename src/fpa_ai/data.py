"""Synthetic multi-entity GL data for a fictional group.

Shaped like a real consolidation extract: one row per entity x account x month,
with budget and actual in EUR. A handful of known anomalies are injected so the
anomaly detector and the commentary have something real to find, and the tests
can assert they are found.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ENTITIES = {
    "DE01": "Kestrel Holding GmbH",
    "DE02": "Kestrel Deutschland GmbH",
    "FR01": "Kestrel France SAS",
    "UK01": "Kestrel UK Ltd",
    "AT01": "Kestrel Austria GmbH",
    "NL01": "Kestrel Benelux BV",
    "ES01": "Kestrel Iberia SL",
    "RO01": "Kestrel Romania SRL",
    "CH01": "Kestrel Schweiz AG",
}

# account -> (name, P&L line, base monthly amount for a mid-sized entity)
ACCOUNTS = {
    "4000": ("Subscription revenue", "Revenue", 820_000),
    "4100": ("Transaction revenue", "Revenue", 410_000),
    "5000": ("Hosting & third-party fees", "COGS", 210_000),
    "5100": ("Payment processing", "COGS", 65_000),
    "6000": ("Salaries", "Personnel", 380_000),
    "6100": ("Social security", "Personnel", 78_000),
    "6500": ("Paid media", "Marketing", 55_000),
    "6600": ("Events", "Marketing", 18_000),
    "7000": ("Software licences", "IT & Software", 42_000),
    "7100": ("Cloud tooling", "IT & Software", 21_000),
    "7500": ("Rent & facilities", "Facilities", 36_000),
    "7800": ("Travel", "Travel", 14_000),
    "7900": ("Legal & audit", "Professional fees", 22_000),
}

REVENUE_LINES = frozenset({"Revenue"})

# relative size of each entity vs the base amounts
ENTITY_SCALE = {
    "DE01": 0.25,
    "DE02": 1.6,
    "FR01": 1.1,
    "UK01": 0.9,
    "AT01": 0.45,
    "NL01": 0.6,
    "ES01": 0.5,
    "RO01": 0.35,
    "CH01": 0.4,
}


@dataclass(frozen=True)
class InjectedAnomaly:
    entity: str
    account: str
    period: str  # YYYY-MM
    multiplier: float
    reason: str


INJECTED_ANOMALIES = (
    InjectedAnomaly("FR01", "7900", "2025-11", 4.2, "one-off legal settlement"),
    InjectedAnomaly("DE02", "6500", "2025-12", 2.6, "campaign invoice posted twice"),
    InjectedAnomaly("UK01", "5000", "2025-09", 0.15, "hosting invoice missing (accrual not booked)"),
    InjectedAnomaly("RO01", "7000", "2025-12", 3.8, "annual licence expensed in one month"),
)


def generate_gl(start: str = "2023-01", months: int = 36, seed: int = 7, inject: bool = True) -> pd.DataFrame:
    """Return long-format GL data: entity, account, pl_line, period, budget, actual."""
    rng = np.random.default_rng(seed)
    periods = pd.period_range(start=start, periods=months, freq="M")
    rows = []

    for entity, scale in ENTITY_SCALE.items():
        for account, (name, pl_line, base) in ACCOUNTS.items():
            is_revenue = pl_line in REVENUE_LINES
            # revenue grows faster than cost; that gap is the margin story
            growth = 0.018 if is_revenue else 0.009
            for i, period in enumerate(periods):
                season = 1 + (0.08 if is_revenue else 0.03) * np.sin(2 * np.pi * (period.month - 3) / 12)
                if pl_line == "Marketing" and period.month in (3, 9):
                    season += 0.35  # trade-fair months
                budget = base * scale * (1 + growth) ** i * season
                drift = rng.normal(0.0, 0.035)
                # a structural miss: revenue under-delivers in H2 2025, personnel runs hot
                if is_revenue and period >= pd.Period("2025-07", "M"):
                    drift -= 0.04
                if pl_line == "Personnel" and period.year == 2025:
                    drift += 0.03
                actual = budget * (1 + drift)
                rows.append((entity, ENTITIES[entity], account, name, pl_line, period, budget, actual))

    df = pd.DataFrame(
        rows,
        columns=["entity", "entity_name", "account", "account_name", "pl_line", "period", "budget", "actual"],
    )

    for a in INJECTED_ANOMALIES if inject else ():
        mask = (df.entity == a.entity) & (df.account == a.account) & (df.period == pd.Period(a.period, "M"))
        df.loc[mask, "actual"] *= a.multiplier

    df["budget"] = df["budget"].round(2)
    df["actual"] = df["actual"].round(2)
    return df
