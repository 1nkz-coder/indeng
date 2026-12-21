"""Learning (improvement) curves.

Two models are in common use; both have exponent ``b = log(r) / log(2)`` for
learning rate ``r`` (0.8 for an 80 % curve):

* ``model="unit"`` (Crawford): the time of the n-th unit is ``T1 n**b``. This
  is the model behind the "unit" and "total" coefficient tables in Heizer &
  Render, Stevenson, Chase and Krajewski.
* ``model="cumulative_average"`` (Wright): the *average* time of the first n
  units is ``T1 n**b``, so the total is ``T1 n**(b + 1)``.

Every function takes ``model`` so the two are not confused.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

__all__ = [
    "learning_exponent",
    "unit_time",
    "total_time",
    "average_time",
    "unit_coefficient",
    "total_coefficient",
    "first_unit_time",
    "learning_rate_from_points",
    "fit_learning_curve",
    "units_to_reach",
]

_MODELS = ("unit", "cumulative_average")


def _check(rate: float, model: str) -> None:
    if not 0.0 < rate <= 1.0:
        raise ValueError("learning rate must be a fraction in (0, 1], e.g. 0.8 for 80 %")
    if model not in _MODELS:
        raise ValueError(f"model must be one of {_MODELS}")


def _check_n(n: float) -> None:
    if n < 1:
        raise ValueError("unit number must be at least 1")


def learning_exponent(rate: float) -> float:
    """``b = log(rate) / log(2)`` (-0.3219 for an 80 % curve)."""
    _check(rate, "unit")
    return math.log(rate) / math.log(2.0)


def unit_time(first: float, n: int, rate: float, model: str = "unit") -> float:
    """Time of the n-th unit."""
    _check(rate, model)
    _check_n(n)
    b = learning_exponent(rate)
    if model == "unit":
        return first * n**b
    return first * (n ** (b + 1) - (n - 1) ** (b + 1))


def total_time(first: float, n: int, rate: float, model: str = "unit") -> float:
    """Cumulative time for units 1 to n.

    For the unit model the sum is evaluated exactly (vectorised) up to ten
    million units.
    """
    _check(rate, model)
    _check_n(n)
    b = learning_exponent(rate)
    if model == "cumulative_average":
        return first * n ** (b + 1)
    n = int(n)
    if n > 10_000_000:
        raise ValueError("n too large for an exact sum; use the cumulative_average model")
    k = np.arange(1, n + 1, dtype=float)
    return float(first * np.sum(k**b))


def average_time(first: float, n: int, rate: float, model: str = "unit") -> float:
    """Cumulative average time per unit over the first n units."""
    return total_time(first, n, rate, model) / n


def unit_coefficient(n: int, rate: float, model: str = "unit") -> float:
    """Learning-curve table coefficient for unit time (time with ``T1 = 1``)."""
    return unit_time(1.0, n, rate, model)


def total_coefficient(n: int, rate: float, model: str = "unit") -> float:
    """Learning-curve table coefficient for total time (time with ``T1 = 1``)."""
    return total_time(1.0, n, rate, model)


def first_unit_time(time_n: float, n: int, rate: float, model: str = "unit") -> float:
    """Back out the first-unit time from the time of the n-th unit."""
    return time_n / unit_coefficient(n, rate, model)


def learning_rate_from_points(n1: float, t1: float, n2: float, t2: float) -> float:
    """Learning rate implied by two (unit number, time) points on a unit curve.

    ``r = 2 ** (log(t2 / t1) / log(n2 / n1))``.
    """
    if min(n1, n2, t1, t2) <= 0 or n1 == n2:
        raise ValueError("need two distinct positive unit numbers and positive times")
    b = math.log(t2 / t1) / math.log(n2 / n1)
    return float(2.0**b)


def fit_learning_curve(units: Sequence[float], times: Sequence[float]) -> tuple[float, float]:
    """Least-squares fit of ``T = T1 n**b`` on log-log axes.

    Returns ``(first_unit_time, learning_rate)``. Pass unit times to fit the
    unit model, or cumulative average times to fit the Wright model.
    """
    x = np.asarray(units, dtype=float)
    y = np.asarray(times, dtype=float)
    if x.shape != y.shape or x.size < 2:
        raise ValueError("need at least two (unit, time) pairs of equal length")
    if np.any(x <= 0) or np.any(y <= 0):
        raise ValueError("units and times must be positive")
    b, ln_t1 = np.polyfit(np.log(x), np.log(y), 1)
    return float(math.exp(ln_t1)), float(2.0**b)


def units_to_reach(target: float, first: float, rate: float, model: str = "unit") -> int:
    """Smallest unit number whose unit time is at or below ``target``."""
    _check(rate, model)
    if target >= first:
        return 1
    if rate == 1.0:
        raise ValueError("with a 100 % rate the time never falls")
    b = learning_exponent(rate)
    # unit model closed form, then step to the exact integer for either model
    n = max(1, int(math.floor((target / first) ** (1.0 / b))))
    while n > 1 and unit_time(first, n - 1, rate, model) <= target:
        n -= 1
    while unit_time(first, n, rate, model) > target:
        n += 1
    return n
