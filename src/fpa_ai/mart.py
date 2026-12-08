"""Read the `fct_budget_vs_actual` mart from kestrel-finance-dbt into the frame the pack expects.

The mart already has the right columns. The work here is types: the warehouse gives a DATE
for the month and DECIMAL for amounts, while the toolkit uses a monthly Period and floats.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ("entity", "entity_name", "account", "account_name", "pl_line", "period", "budget", "actual")


def load_budget_vs_actual(path: str | Path) -> pd.DataFrame:
    """Load a parquet export of the mart and return it with the generator's dtypes."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"no such file: {path}")
    try:
        df = pd.read_parquet(path)
    except ImportError as e:
        raise ImportError('reading parquet needs pyarrow: pip install -e ".[parquet]"') from e

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name} is missing columns {missing}; expected the fct_budget_vs_actual contract")

    out = df[list(REQUIRED_COLUMNS)].copy()
    for c in ("entity", "entity_name", "account", "account_name", "pl_line"):
        out[c] = out[c].astype(str)
    out["period"] = pd.to_datetime(out["period"]).dt.to_period("M")
    # DECIMAL arrives as Python Decimal objects; nulls mean nothing was budgeted or posted
    for c in ("budget", "actual"):
        out[c] = out[c].astype("float64").fillna(0.0)
    return out.sort_values(["entity", "account", "period"]).reset_index(drop=True)


def latest_period(df: pd.DataFrame) -> str:
    """Most recent month in the data, as YYYY-MM."""
    return str(df["period"].max())
