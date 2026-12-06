import numpy as np
import pandas as pd
import pytest

from fpa_ai.anomaly import detect_anomalies
from fpa_ai.data import ACCOUNTS, ENTITIES, INJECTED_ANOMALIES, generate_gl
from fpa_ai.forecast import forecast_series
from fpa_ai.variance import MaterialityPolicy, compute_variance, ebitda_bridge


@pytest.fixture(scope="module")
def gl():
    return generate_gl()


def test_shape_and_determinism(gl):
    assert len(gl) == len(ENTITIES) * len(ACCOUNTS) * 36
    pd.testing.assert_frame_equal(gl, generate_gl())


def test_revenue_and_cost_signs():
    df = pd.DataFrame(
        {
            "pl_line": ["Revenue", "Revenue", "Personnel", "Personnel"],
            "item": ["r_up", "r_down", "c_up", "c_down"],
            "budget": [100.0, 100.0, 100.0, 100.0],
            "actual": [110.0, 90.0, 110.0, 90.0],
            "period": pd.PeriodIndex(["2025-01"] * 4, freq="M"),
        }
    )
    v = compute_variance(df, by=["pl_line", "item"]).set_index("item")
    assert v.loc["r_up", "favourable"] and not v.loc["r_down", "favourable"]
    assert not v.loc["c_up", "favourable"] and v.loc["c_down", "favourable"]


def test_materiality_needs_both_thresholds():
    df = pd.DataFrame(
        {
            "pl_line": ["Personnel"] * 3,
            "item": ["big_abs_small_pct", "small_abs_big_pct", "both"],
            "budget": [10_000_000.0, 100_000.0, 1_000_000.0],
            "actual": [10_100_000.0, 140_000.0, 1_100_000.0],
            "period": pd.PeriodIndex(["2025-01"] * 3, freq="M"),
        }
    )
    v = compute_variance(df, by=["pl_line", "item"], policy=MaterialityPolicy(50_000, 5)).set_index("item")
    assert v["material"].to_dict() == {"big_abs_small_pct": False, "small_abs_big_pct": False, "both": True}


def test_bridge_reconciles(gl):
    b = ebitda_bridge(gl, period="2025-12", ytd=True)
    steps = b.amount.iloc[1:-1].sum()
    assert b.amount.iloc[0] + steps == pytest.approx(b.amount.iloc[-1], abs=0.01)


def test_ytd_is_sum_of_months(gl):
    ytd = compute_variance(gl, period="2025-03", ytd=True).set_index("pl_line")["actual"]
    months = sum(compute_variance(gl, period=f"2025-0{m}").set_index("pl_line")["actual"] for m in (1, 2, 3))
    pd.testing.assert_series_equal(ytd.sort_index(), months.sort_index(), check_names=False)


def test_finds_every_injected_anomaly(gl):
    found = detect_anomalies(gl)
    keys = set(zip(found.entity, found.account, found.period.astype(str), strict=True))
    for a in INJECTED_ANOMALIES:
        assert (a.entity, a.account, a.period) in keys, a.reason
    # the injected ones should be the strongest signals
    top = set(zip(found.head(4).entity, found.head(4).account, strict=True))
    assert top == {(a.entity, a.account) for a in INJECTED_ANOMALIES}


def test_clean_data_is_quiet():
    assert len(detect_anomalies(generate_gl(inject=False), threshold=5)) == 0


def test_forecast_recovers_a_trend():
    s = pd.Series(100 + 5 * np.arange(30.0), index=pd.period_range("2023-01", periods=30, freq="M"))
    fc = forecast_series(s, horizon=3)
    assert fc.model == "linear_trend"
    assert fc.forecast["forecast"].tolist() == pytest.approx([250, 255, 260])
    assert str(fc.forecast.period.iloc[0]) == "2025-07"


def test_forecast_band_widens_and_contains_point(gl):
    rev = gl[gl.pl_line == "Revenue"].groupby("period")["actual"].sum()
    f = forecast_series(rev).forecast
    assert (f.lower_80 < f.forecast).all() and (f.forecast < f.upper_80).all()
    width = f.upper_80 - f.lower_80
    assert width.is_monotonic_increasing


def test_forecast_rejects_short_series():
    with pytest.raises(ValueError):
        forecast_series(pd.Series([1.0, 2.0, 3.0]))
