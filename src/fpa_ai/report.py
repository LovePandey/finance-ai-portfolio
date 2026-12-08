"""End-to-end month-end pack: variance, bridge, anomalies, forecast, commentary, review chain."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .agents import run_review_chain
from .anomaly import detect_anomalies
from .commentary import build_facts, fmt_eur, generate_commentary
from .data import generate_gl
from .forecast import forecast_series
from .llm import LLMClient, get_client
from .variance import compute_variance, ebitda_bridge


def _table(df: pd.DataFrame, money: tuple[str, ...] = (), pct: tuple[str, ...] = ()) -> str:
    d = df.copy()
    for c in money:
        d[c] = d[c].map(lambda v: f"{v:,.0f}")
    for c in pct:
        d[c] = d[c].map(lambda v: "n/a" if pd.isna(v) else f"{v:+.1f}%")  # zero budget has no %
    header = "| " + " | ".join(d.columns) + " |"
    sep = "|" + "|".join("---" for _ in d.columns) + "|"
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False)]
    return "\n".join([header, sep, *rows])


@dataclass
class MonthEndPack:
    period: str
    markdown: str
    commentary_grounded: bool
    chain_grounded: bool
    anomalies_found: int
    model: str
    cost_eur: float


def build_month_end_pack(
    period: str = "2025-12",
    df: pd.DataFrame | None = None,
    client: LLMClient | None = None,
    source: str = "the built-in generator",
) -> MonthEndPack:
    df = generate_gl() if df is None else df
    if pd.Period(period, "M") not in set(df.period):
        raise ValueError(f"period {period} is not in the data ({df.period.min()} to {df.period.max()})")
    client = client or get_client()

    month = compute_variance(df, ["pl_line"], period=period)
    ytd = compute_variance(df, ["pl_line"], period=period, ytd=True)
    by_entity = compute_variance(df[df.pl_line != "Revenue"], ["entity", "entity_name"], period=period, ytd=True)
    bridge = ebitda_bridge(df, period=period, ytd=True)

    history = df[df.period <= pd.Period(period, "M")]
    anomalies = detect_anomalies(history)
    recent = anomalies[anomalies.period.dt.year == pd.Period(period, "M").year]

    revenue = history[history.pl_line == "Revenue"].groupby("period")["actual"].sum()
    fc = forecast_series(revenue, horizon=3)

    budget_ebitda = float(bridge.amount.iloc[0])
    actual_ebitda = float(bridge.amount.iloc[-1])
    ytd_facts = build_facts(ytd)
    commentary = generate_commentary(
        ytd_facts,
        client,
        heading=f"Year to date {period}, group P&L vs budget.",
        extra_facts={
            "budget_ebitda": budget_ebitda,
            "actual_ebitda": actual_ebitda,
            "ebitda_gap": actual_ebitda - budget_ebitda,
        },
    )
    entity_facts = build_facts(by_entity, label_col="entity_name", top_n=3)
    chain = run_review_chain(ytd_facts, entity_facts, recent, client, period)

    md = [
        f"# Month-end pack — {period}",
        "",
        f"_Synthetic data for the fictional Kestrel Group ({df.entity.nunique()} entities), from {source}. "
        f"LLM: `{client.name}`._",
        "",
        "## Commentary (YTD)",
        "",
        commentary.text,
        "",
        f"> Grounding check: {'passed' if commentary.grounded else 'FAILED'} after {commentary.attempts} "
        f"attempt(s){' — deterministic fallback used' if commentary.used_fallback else ''}.",
        "",
        "## EBITDA bridge (YTD)",
        "",
        _table(bridge, money=("amount",)),
        "",
        f"Budget EBITDA {fmt_eur(budget_ebitda)} → actual {fmt_eur(actual_ebitda)}.",
        "",
        "## Month variance by P&L line",
        "",
        _table(
            month[["pl_line", "budget", "actual", "variance", "variance_pct", "favourable", "material"]],
            money=("budget", "actual", "variance"),
            pct=("variance_pct",),
        ),
        "",
        "## GL postings to check before sign-off",
        "",
        _table(
            recent.assign(period=recent.period.astype(str), robust_z=recent.robust_z.round(1))[
                ["entity", "account", "account_name", "period", "actual", "expected", "robust_z"]
            ],
            money=("actual", "expected"),
        )
        if len(recent)
        else "None flagged.",
        "",
        f"## Revenue forecast, next 3 months (model: `{fc.model}`)",
        "",
        _table(fc.forecast.assign(period=fc.forecast.period.astype(str)), money=("forecast", "lower_80", "upper_80")),
        "",
        "Holdout MAPE by model: " + ", ".join(f"{k} {v:.1f}%" for k, v in fc.holdout_mape.items()) + ".",
        *(f"> {n}" for n in fc.notes),
        "",
        "## Review chain",
        "",
        *[f"**{s.role}.** {s.output}\n" for s in chain.steps],
        "> Final briefing grounding check: "
        + ("passed." if chain.grounded else "FAILED: " + ", ".join(chain.unsupported)),
        "",
    ]

    usage = getattr(client, "usage", None)
    return MonthEndPack(
        period=period,
        markdown="\n".join(md),
        commentary_grounded=commentary.grounded,
        chain_grounded=chain.grounded,
        anomalies_found=len(recent),
        model=client.name,
        cost_eur=usage.cost_eur if usage else 0.0,
    )
