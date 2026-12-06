"""Small-model forecasting with an honest backtest.

Finance series are short (36 months is a luxury) and regime-heavy, so a model zoo
of simple baselines with a holdout test beats a single fancy model nobody can
explain to a CFO. The winner is chosen on holdout MAPE, refit on full history,
and the interval comes from its holdout residuals, not from wishful thinking.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

Model = Callable[[np.ndarray, int], np.ndarray]


def naive(y: np.ndarray, h: int) -> np.ndarray:
    return np.repeat(y[-1], h)


def moving_average(y: np.ndarray, h: int, window: int = 3) -> np.ndarray:
    return np.repeat(y[-window:].mean(), h)


def linear_trend(y: np.ndarray, h: int) -> np.ndarray:
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)
    return intercept + slope * np.arange(len(y), len(y) + h)


def seasonal_naive_with_drift(y: np.ndarray, h: int, season: int = 12) -> np.ndarray:
    """Same month last year, scaled by the year-on-year growth of the last full season."""
    if len(y) < 2 * season:
        return linear_trend(y, h)
    growth = y[-season:].sum() / y[-2 * season : -season].sum()
    return np.array([y[-season + (i % season)] * growth ** (1 + i // season) for i in range(h)])


MODELS: dict[str, Model] = {
    "naive": naive,
    "moving_average_3m": moving_average,
    "linear_trend": linear_trend,
    "seasonal_naive_drift": seasonal_naive_with_drift,
}


def mape(actual: np.ndarray, pred: np.ndarray) -> float:
    actual = np.asarray(actual, dtype=float)
    return float(np.mean(np.abs((actual - pred) / actual)) * 100)


@dataclass
class ForecastResult:
    model: str
    holdout_mape: dict[str, float]
    forecast: pd.DataFrame  # period, forecast, lower_80, upper_80
    notes: list[str] = field(default_factory=list)


def forecast_series(series: pd.Series, horizon: int = 3, holdout: int = 6) -> ForecastResult:
    """Pick the best baseline on a holdout, refit on all data, return point + 80% band."""
    y = series.to_numpy(dtype=float)
    if len(y) <= holdout + 3:
        raise ValueError(f"need more than {holdout + 3} points, got {len(y)}")

    train, test = y[:-holdout], y[-holdout:]
    scores = {name: mape(test, fn(train, holdout)) for name, fn in MODELS.items()}
    best = min(scores, key=scores.get)

    residuals = test - MODELS[best](train, holdout)
    sigma = float(np.std(residuals, ddof=1))
    point = MODELS[best](y, horizon)
    # widen with horizon; sqrt(h) is the random-walk rule of thumb
    width = 1.2816 * sigma * np.sqrt(np.arange(1, horizon + 1))

    last = series.index[-1]
    idx = pd.period_range(last + 1, periods=horizon, freq="M") if isinstance(last, pd.Period) else range(horizon)
    out = pd.DataFrame({"period": idx, "forecast": point, "lower_80": point - width, "upper_80": point + width})

    notes = []
    if scores[best] > 10:
        notes.append(f"holdout MAPE {scores[best]:.1f}% is high; treat as directional only")
    return ForecastResult(best, {k: round(v, 2) for k, v in scores.items()}, out, notes)
