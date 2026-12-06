"""Variance commentary: deterministic numbers, LLM prose, grounding check in between.

The split of responsibilities is the whole design:
  - pandas computes every figure (auditable, testable, reproducible)
  - the LLM only rewrites a factual draft into readable management prose
  - the guardrail rejects any output that introduces a number it wasn't given
  - after one failed retry we ship the deterministic draft, flagged, rather than
    a fluent paragraph with an invented figure in it
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import pandas as pd

from .guardrails import check_grounding
from .llm import LLMClient


def fmt_eur(x: float) -> str:
    a = abs(x)
    if a >= 1e6:
        return f"€{a / 1e6:.2f}M"
    if a >= 1e3:
        return f"€{a / 1e3:.0f}k"
    return f"€{a:.0f}"


@dataclass(frozen=True)
class Fact:
    label: str
    budget: float
    actual: float
    variance: float
    variance_pct: float
    favourable: bool

    @property
    def numbers(self) -> list[float]:
        return [self.budget, self.actual, self.variance]

    def sentence(self) -> str:
        direction = "above" if self.variance > 0 else "below"
        tone = "favourable" if self.favourable else "adverse"
        return (
            f"{self.label}: actual {fmt_eur(self.actual)} vs budget {fmt_eur(self.budget)}, "
            f"{fmt_eur(self.variance)} {direction} plan ({self.variance_pct:+.1f}%), {tone}."
        )


def build_facts(variance_df: pd.DataFrame, label_col: str = "pl_line", top_n: int = 6) -> list[Fact]:
    rows = variance_df.head(top_n)
    return [
        Fact(
            str(r[label_col]),
            float(r.budget),
            float(r.actual),
            float(r.variance),
            float(r.variance_pct),
            bool(r.favourable),
        )
        for _, r in rows.iterrows()
    ]


def draft_commentary(facts: list[Fact], heading: str) -> str:
    material = [f for f in facts if abs(f.variance_pct) >= 2]
    body = " ".join(f.sentence() for f in (material or facts[:3]))
    return f"{heading} {body}"


SYSTEM = """You are a senior FP&A business partner writing month-end commentary for a CFO.
Rules:
- Use ONLY the figures in the FACTS block. Never compute, estimate or introduce new numbers.
- You may round (e.g. €1.23M -> €1.2M) but not change a figure.
- Lead with what matters most to EBITDA. Say favourable/adverse plainly.
- British English. 90-140 words. No headings, no bullet points, no filler."""


@dataclass
class CommentaryResult:
    text: str
    grounded: bool
    attempts: int
    used_fallback: bool
    unsupported: list[str] = field(default_factory=list)
    model: str = ""


def generate_commentary(
    facts: list[Fact],
    client: LLMClient,
    heading: str = "Group P&L vs budget.",
    extra_facts: dict[str, float] | None = None,
    max_attempts: int = 2,
) -> CommentaryResult:
    draft = draft_commentary(facts, heading)
    numbers = [n for f in facts for n in f.numbers] + list((extra_facts or {}).values())
    pcts = [f.variance_pct for f in facts]
    payload = {
        "facts": [f.__dict__ for f in facts],
        "extra": extra_facts or {},
    }
    user = f"FACTS:\n{json.dumps(payload, indent=1, default=float)}\n\n<draft>{draft}</draft>\n\nRewrite the draft."

    feedback = ""
    for attempt in range(1, max_attempts + 1):
        text = client.complete(SYSTEM, user + feedback)
        report = check_grounding(text, numbers, pcts)
        if report.passed:
            return CommentaryResult(text, True, attempt, False, model=client.name)
        feedback = (
            f"\n\nYour previous answer used figures not in FACTS: {', '.join(report.unsupported)}. "
            "Remove or correct them."
        )

    return CommentaryResult(draft, True, max_attempts, True, report.unsupported, model=client.name)
