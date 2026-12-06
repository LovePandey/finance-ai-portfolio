"""Budget vs actual variance with sign-aware favourability and a materiality policy.

Costs are stored as positive amounts, so "actual above budget" is good for revenue
and bad for everything else. Getting that sign wrong is the most common bug in
hand-built variance reports, so it lives in exactly one place.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .data import REVENUE_LINES


@dataclass(frozen=True)
class MaterialityPolicy:
    """A line is material when it breaches BOTH thresholds (the usual controller rule)."""

    abs_eur: float = 50_000
    pct: float = 5.0


def _select(df: pd.DataFrame, period: str | None, ytd: bool) -> pd.DataFrame:
    if period is None:
        return df
    p = pd.Period(period, "M")
    if ytd:
        return df[(df.period.dt.year == p.year) & (df.period <= p)]
    return df[df.period == p]


def compute_variance(
    df: pd.DataFrame,
    by: list[str] | tuple[str, ...] = ("pl_line",),
    period: str | None = None,
    ytd: bool = False,
    policy: MaterialityPolicy = MaterialityPolicy(),
) -> pd.DataFrame:
    """Aggregate budget/actual by `by` and return variance, favourability and materiality."""
    by = list(by)
    sel = _select(df, period, ytd)
    if "pl_line" not in by:
        # favourability needs the P&L line; keep it as long as it's unique per group
        out = sel.groupby(by, as_index=False).agg(
            budget=("budget", "sum"), actual=("actual", "sum"), pl_line=("pl_line", "first")
        )
    else:
        out = sel.groupby(by, as_index=False).agg(budget=("budget", "sum"), actual=("actual", "sum"))

    out["variance"] = out["actual"] - out["budget"]
    out["variance_pct"] = (out["variance"] / out["budget"].where(out["budget"] != 0) * 100).round(1)
    is_rev = out["pl_line"].isin(REVENUE_LINES)
    out["favourable"] = (is_rev & (out["variance"] > 0)) | (~is_rev & (out["variance"] < 0))
    out["material"] = (out["variance"].abs() >= policy.abs_eur) & (out["variance_pct"].abs() >= policy.pct)
    return out.sort_values("variance", key=lambda s: s.abs(), ascending=False).reset_index(drop=True)


def ebitda_bridge(df: pd.DataFrame, period: str | None = None, ytd: bool = False) -> pd.DataFrame:
    """Budget EBITDA -> actual EBITDA, one step per P&L line, signed by EBITDA impact."""
    v = compute_variance(df, by=["pl_line"], period=period, ytd=ytd)
    sign = v["pl_line"].isin(REVENUE_LINES).map({True: 1, False: -1})
    v["ebitda_impact"] = v["variance"] * sign
    budget_ebitda = float((v["budget"] * sign).sum())
    actual_ebitda = float((v["actual"] * sign).sum())
    steps = [("Budget EBITDA", budget_ebitda)]
    steps += [(r.pl_line, float(r.ebitda_impact)) for r in v.sort_values("ebitda_impact").itertuples()]
    steps.append(("Actual EBITDA", actual_ebitda))
    return pd.DataFrame(steps, columns=["step", "amount"])
