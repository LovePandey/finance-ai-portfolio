"""Frozen eval set for the grounding guardrail. Add a case every time it misjudges real output."""

import json
from pathlib import Path

import pytest

from fpa_ai.guardrails import check_grounding

SUITE = json.loads((Path(__file__).parents[1] / "evals/fixtures/grounding_cases.json").read_text())


@pytest.mark.parametrize("case", SUITE["cases"], ids=lambda c: c["id"])
def test_grounding_case(case):
    report = check_grounding(case["text"], SUITE["facts"], SUITE["pct_facts"])
    assert report.passed is case["expect"], report.unsupported
