"""GL anomaly detection: robust z-score of actual/budget per entity x account.

Scoring the ratio rather than the amount keeps trend and seasonality (already in the
budget) out of it. Median/MAD so one bad posting can't hide itself in the spread.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def detect_anomalies(
    df: pd.DataFrame,
    keys: tuple[str, ...] = ("entity", "account"),
    threshold: float = 3.5,
    min_history: int = 12,
    min_abs_deviation: float = 10_000,
) -> pd.DataFrame:
    """Return postings whose robust z-score on actual/budget exceeds `threshold`, worst first."""
    keys = list(keys)
    out = df.copy()
    out["ratio"] = out["actual"] / out["budget"].where(out["budget"] != 0)

    g = out.groupby(keys)["ratio"]
    median = g.transform("median")
    mad = g.transform(lambda s: np.median(np.abs(s - s.median())))
    count = g.transform("size")

    # 0.6745 rescales MAD to sigma under normality (Iglewicz & Hoaglin, 1993)
    out["robust_z"] = 0.6745 * (out["ratio"] - median) / mad.replace(0, np.nan)
    out["expected"] = out["budget"] * median
    out["deviation"] = out["actual"] - out["expected"]

    flagged = out[
        (out["robust_z"].abs() > threshold) & (count >= min_history) & (out["deviation"].abs() >= min_abs_deviation)
    ]
    cols = [*keys, "account_name", "period", "actual", "expected", "deviation", "robust_z"]
    cols = [c for c in cols if c in flagged.columns]
    return flagged[cols].sort_values("robust_z", key=lambda s: s.abs(), ascending=False).reset_index(drop=True)
