"""AI-assisted FP&A toolkit: deterministic finance logic with LLM prose behind a grounding check."""

from .anomaly import detect_anomalies
from .commentary import generate_commentary
from .data import generate_gl
from .forecast import forecast_series
from .guardrails import check_grounding
from .report import build_month_end_pack
from .variance import compute_variance, ebitda_bridge

__all__ = [
    "build_month_end_pack",
    "check_grounding",
    "compute_variance",
    "detect_anomalies",
    "ebitda_bridge",
    "forecast_series",
    "generate_commentary",
    "generate_gl",
]
__version__ = "0.1.0"
