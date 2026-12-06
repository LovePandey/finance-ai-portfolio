"""Numeric grounding: every figure in LLM output must trace back to a source fact.

LLMs are fluent with numbers and careless with them. In finance commentary a
made-up "+7.3%" is worse than no commentary at all, because it reads as
authoritative. This check extracts every number from the generated text and
rejects the output if any of them can't be matched (within rounding) to a figure
the pipeline actually computed.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

_SCALE = {"k": 1e3, "m": 1e6, "mn": 1e6, "bn": 1e9, "b": 1e9}

_NUM = re.compile(
    r"""
    (?P<sign>[-+−–])?\s*
    (?P<cur>[€$£])?\s*
    (?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)
    \s*(?P<scale>bn|mn|k|m|b)?\b
    \s*(?P<pct>%|pp|percent)?
    """,
    re.IGNORECASE | re.VERBOSE,
)


@dataclass(frozen=True)
class ExtractedNumber:
    raw: str
    value: float
    is_pct: bool


def extract_numbers(text: str) -> list[ExtractedNumber]:
    out = []
    for m in _NUM.finditer(text):
        value = float(m.group("num").replace(",", ""))
        scale = (m.group("scale") or "").lower()
        value *= _SCALE.get(scale, 1)
        out.append(ExtractedNumber(m.group(0).strip(), value, bool(m.group("pct"))))
    return out


def _is_exempt(n: ExtractedNumber, small_int_limit: int) -> bool:
    v = n.value
    if n.is_pct:
        return False
    if v.is_integer() and 1990 <= v <= 2100:  # years
        return True
    return v.is_integer() and v <= small_int_limit  # "3 months", "Q4", "top 5"


def _matches(value: float, facts: Iterable[float], rel_tol: float, abs_tol: float) -> bool:
    for f in facts:
        f = abs(f)
        if math.isclose(value, f, rel_tol=rel_tol, abs_tol=abs_tol):
            return True
    return False


@dataclass
class GroundingReport:
    passed: bool
    checked: int
    unsupported: list[str] = field(default_factory=list)


def check_grounding(
    text: str,
    facts: Iterable[float],
    pct_facts: Iterable[float] = (),
    rel_tol: float = 0.05,
    small_int_limit: int = 12,
) -> GroundingReport:
    """Pass only if every non-exempt number in `text` matches a fact.

    rel_tol defaults to 5% so "€1.2M" matches 1,234,567 (writers round) while a
    hallucinated figure still fails. Percentages are matched against pct_facts
    with a 0.15pp absolute tolerance.
    """
    facts = [abs(f) for f in facts]
    pct_facts = [abs(p) for p in pct_facts]
    unsupported, checked = [], 0
    for n in extract_numbers(text):
        if _is_exempt(n, small_int_limit):
            continue
        checked += 1
        ok = _matches(n.value, pct_facts, 0.0, 0.15) if n.is_pct else _matches(n.value, facts, rel_tol, 0.5)
        if not ok:
            unsupported.append(n.raw)
    return GroundingReport(passed=not unsupported, checked=checked, unsupported=unsupported)
