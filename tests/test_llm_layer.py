from dataclasses import dataclass, field

from fpa_ai.commentary import Fact, generate_commentary
from fpa_ai.guardrails import check_grounding, extract_numbers
from fpa_ai.llm import OfflineClient
from fpa_ai.report import build_month_end_pack

FACTS = [
    Fact("Revenue", 153_810_000, 150_020_000, -3_790_000, -2.5, False),
    Fact("Personnel", 44_040_000, 45_130_000, 1_090_000, 2.5, False),
]


@dataclass
class ScriptedClient:
    """Returns canned answers in order, so we can test retry and fallback paths."""

    answers: list[str]
    name: str = "scripted"
    prompts: list[str] = field(default_factory=list)

    def complete(self, system, user, max_tokens=800):
        self.prompts.append(user)
        return self.answers[min(len(self.prompts) - 1, len(self.answers) - 1)]


def test_extracts_finance_number_formats():
    vals = {n.raw: (n.value, n.is_pct) for n in extract_numbers("€3.79M, 1,084,121, +2.5%, €168k and 0.4bn")}
    assert vals["€3.79M"] == (3_790_000, False)
    assert vals["1,084,121"] == (1_084_121, False)
    assert vals["+2.5%"] == (2.5, True)
    assert vals["€168k"] == (168_000, False)
    assert vals["0.4bn"] == (400_000_000, False)


def test_rounded_figures_pass_invented_ones_fail():
    facts = [3_790_000, 1_090_000]
    assert check_grounding("Revenue missed by €3.8M; personnel ran €1.1M over.", facts).passed
    bad = check_grounding("Revenue missed by €3.8M, driven by a €2.4M shortfall in DACH.", facts)
    assert not bad.passed and bad.unsupported == ["€2.4M"]


def test_years_and_small_counts_are_exempt():
    assert check_grounding("In Q4 2025 three of the 9 entities missed for 3 months.", []).passed


def test_percentages_checked_against_pct_facts():
    assert check_grounding("down 2.5%", [], pct_facts=[-2.5]).passed
    assert not check_grounding("down 7.3%", [], pct_facts=[-2.5]).passed


def test_offline_client_passes_first_time():
    r = generate_commentary(FACTS, OfflineClient())
    assert r.grounded and r.attempts == 1 and not r.used_fallback


def test_retry_feeds_back_the_bad_number():
    client = ScriptedClient(
        [
            "Revenue fell €3.8M, a 9.9% miss.",  # invented percentage
            "Revenue fell €3.8M (-2.5%); personnel +€1.1M.",
        ]
    )
    r = generate_commentary(FACTS, client)
    assert r.grounded and r.attempts == 2 and not r.used_fallback
    assert "9.9%" in client.prompts[1]


def test_falls_back_to_draft_when_model_keeps_inventing():
    r = generate_commentary(FACTS, ScriptedClient(["Revenue fell €7.7M."]))
    assert r.used_fallback and "€7.7M" in r.unsupported
    assert "€3.79M" in r.text  # deterministic draft shipped instead


def test_end_to_end_pack_offline():
    pack = build_month_end_pack("2025-12", client=OfflineClient())
    assert pack.commentary_grounded and pack.chain_grounded
    assert pack.anomalies_found >= 4
    assert "## EBITDA bridge" in pack.markdown
