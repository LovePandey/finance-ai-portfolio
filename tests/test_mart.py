"""The pack built from a kestrel-finance-dbt export instead of the generator.

The fixture is fct_budget_vs_actual for DE02, FR01 and RO01, exported from a `make all`
build of kestrel-finance-dbt with:
    copy (select * from gold.fct_budget_vs_actual where entity in ('DE02','FR01','RO01')
          order by entity, account, period) to 'budget_vs_actual_sample.parquet' (format parquet)
"""

from pathlib import Path

import pandas as pd
import pytest

from fpa_ai.cli import main
from fpa_ai.llm import OfflineClient
from fpa_ai.mart import REQUIRED_COLUMNS, latest_period, load_budget_vs_actual
from fpa_ai.report import build_month_end_pack
from fpa_ai.variance import ebitda_bridge

SAMPLE = Path(__file__).parent / "fixtures" / "budget_vs_actual_sample.parquet"


@pytest.fixture(scope="module")
def mart():
    return load_budget_vs_actual(SAMPLE)


def test_loads_with_generator_dtypes(mart):
    assert list(mart.columns) == list(REQUIRED_COLUMNS)
    assert isinstance(mart.period.dtype, pd.PeriodDtype)
    assert mart.budget.dtype == "float64" and mart.actual.dtype == "float64"
    assert sorted(mart.entity.unique()) == ["DE02", "FR01", "RO01"]
    assert latest_period(mart) == "2025-12"


def test_missing_column_is_named(tmp_path):
    bad = tmp_path / "bad.parquet"
    pd.read_parquet(SAMPLE).drop(columns="pl_line").to_parquet(bad)
    with pytest.raises(ValueError, match="pl_line"):
        load_budget_vs_actual(bad)


def test_bridge_reconciles_on_mart_data(mart):
    b = ebitda_bridge(mart, period="2025-12", ytd=True)
    assert b.amount.iloc[0] + b.amount.iloc[1:-1].sum() == pytest.approx(b.amount.iloc[-1], abs=0.01)
    # the unmapped suspense postings reach EBITDA as a cost rather than vanishing
    assert "Suspense" in set(b.step)


def test_pack_from_mart(mart):
    pack = build_month_end_pack("2025-12", df=mart, client=OfflineClient(), source="the sample")
    assert pack.commentary_grounded and pack.chain_grounded
    assert "(3 entities), from the sample" in pack.markdown
    assert "nan%" not in pack.markdown
    # the dbt data carries the same planted postings as the generator
    for entity, account in [("RO01", "7000"), ("FR01", "7900"), ("DE02", "6500")]:
        assert f"| {entity} | {account} |" in pack.markdown


def test_unknown_period_is_rejected(mart):
    with pytest.raises(ValueError, match="2026-03"):
        build_month_end_pack("2026-03", df=mart, client=OfflineClient())


def test_cli_reads_source(tmp_path, capsys):
    out = tmp_path / "pack.md"
    assert main(["demo", "--offline", "--source", str(SAMPLE), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.splitlines()[0].endswith("2025-12")
    assert "budget_vs_actual_sample.parquet" in text
    assert "grounded=True" in capsys.readouterr().out
