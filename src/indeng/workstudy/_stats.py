"""Small statistical helpers shared by the work study modules."""

from __future__ import annotations

import math

from scipy import stats


def z_value(confidence: float) -> float:
    """Two-sided standard normal value for a confidence level (0.95 -> 1.96)."""
    _check_confidence(confidence)
    return float(stats.norm.ppf(0.5 + confidence / 2.0))


def t_value(confidence: float, dof: int) -> float:
    """Two-sided Student t value for a confidence level and degrees of freedom."""
    _check_confidence(confidence)
    if dof < 1:
        raise ValueError("degrees of freedom must be at least 1")
    return float(stats.t.ppf(0.5 + confidence / 2.0, dof))


def _check_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be a fraction between 0 and 1, e.g. 0.95")


def ceil_count(x: float, tol: float = 1e-9) -> int:
    """Round a required sample size up, ignoring floating-point noise."""
    return int(math.ceil(x - tol))
