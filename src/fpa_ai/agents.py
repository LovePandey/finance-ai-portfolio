"""Three-step review chain: Analyst -> Risk Reviewer -> CFO Writer.

Plain function chaining, no framework. Each step sees the previous step's output
plus its own slice of the facts, and the final briefing goes through the same
grounding check as single-shot commentary. Deliberately sequential: the value is
in each role challenging the one before, not in parallel fan-out.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .commentary import Fact, fmt_eur
from .guardrails import check_grounding
from .llm import LLMClient

ANALYST = """You are an FP&A analyst. Explain the main budget variances by P&L line and entity.
Use only the figures given. British English, under 150 words."""

RISK = """You are a financial controller reviewing an analyst's write-up and a list of GL anomalies.
Name the postings that need checking before the numbers go to the CFO, and say why.
Use only the figures given. British English, under 120 words."""

CFO = """You are a CFO's chief of staff. Combine the analysis and the risk review into a briefing:
first the result, then the drivers, then what needs checking before sign-off.
Use only the figures given. British English, under 160 words."""


@dataclass
class ChainStep:
    role: str
    output: str


@dataclass
class ChainResult:
    steps: list[ChainStep] = field(default_factory=list)
    grounded: bool = False
    unsupported: list[str] = field(default_factory=list)

    @property
    def briefing(self) -> str:
        return self.steps[-1].output if self.steps else ""


def _anomaly_lines(anomalies: pd.DataFrame, n: int = 5) -> list[str]:
    return [
        f"{r.entity} {r.account} {r.account_name} in {r.period}: actual {fmt_eur(r.actual)} "
        f"vs expected {fmt_eur(r.expected)}"
        for r in anomalies.head(n).itertuples()
    ]


def run_review_chain(
    line_facts: list[Fact],
    entity_facts: list[Fact],
    anomalies: pd.DataFrame,
    client: LLMClient,
    period: str,
) -> ChainResult:
    res = ChainResult()
    facts_txt = "\n".join(f.sentence() for f in line_facts + entity_facts)
    anomaly_txt = "\n".join(_anomaly_lines(anomalies)) or "No anomalies flagged."

    analyst_draft = f"Variances for {period}. " + " ".join(f.sentence() for f in line_facts[:4])
    a = client.complete(ANALYST, f"FACTS:\n{facts_txt}\n\n<draft>{analyst_draft}</draft>")
    res.steps.append(ChainStep("Analyst", a))

    risk_draft = "Check before sign-off: " + "; ".join(_anomaly_lines(anomalies, 3)) + "."
    r = client.complete(RISK, f"ANALYSIS:\n{a}\n\nANOMALIES:\n{anomaly_txt}\n\n<draft>{risk_draft}</draft>")
    res.steps.append(ChainStep("Risk reviewer", r))

    cfo_draft = f"{a}\n\n{r}"
    c = client.complete(CFO, f"ANALYSIS:\n{a}\n\nRISK REVIEW:\n{r}\n\n<draft>{cfo_draft}</draft>")
    res.steps.append(ChainStep("CFO writer", c))

    numbers = [n for f in line_facts + entity_facts for n in f.numbers]
    numbers += anomalies[["actual", "expected"]].head(5).to_numpy().ravel().tolist() if len(anomalies) else []
    pcts = [f.variance_pct for f in line_facts + entity_facts]
    report = check_grounding(c, numbers, pcts, small_int_limit=9999)  # account codes are 4-digit ints
    res.grounded, res.unsupported = report.passed, report.unsupported
    return res
