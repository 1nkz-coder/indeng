"""Work sampling (activity sampling, ratio-delay study).

Random snapshot observations estimate the proportion ``p`` of time spent in an
activity. The binomial normal approximation gives the standard error
``sqrt(p (1 - p) / n)`` and the sample-size formulas below.

Accuracy can be stated two ways, and mixing them up changes the sample size
by a factor of up to several times:

* absolute (``relative=False``): ``p +/- e`` percentage points, as a fraction,
  ``n = z^2 p (1 - p) / e^2`` (Stevenson; Krajewski);
* relative (``relative=True``): ``p +/- s p``,
  ``n = z^2 (1 - p) / (s^2 p)`` (Freivalds & Niebel; Barnes).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from indeng.workstudy._stats import ceil_count, z_value
from indeng.workstudy.time_study import standard_time

__all__ = [
    "standard_error",
    "confidence_interval",
    "sample_size",
    "additional_observations",
    "control_limits",
    "standard_time_from_sampling",
    "random_schedule",
    "WorkSampling",
]


def _check_p(p: float) -> None:
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be a proportion between 0 and 1")


def standard_error(p: float, n: int) -> float:
    """Standard error of a sampled proportion, ``sqrt(p (1 - p) / n)``."""
    _check_p(p)
    if n < 1:
        raise ValueError("n must be at least 1")
    return math.sqrt(p * (1.0 - p) / n)


def confidence_interval(p: float, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Normal-approximation confidence interval for a proportion, clipped to [0, 1]."""
    h = z_value(confidence) * standard_error(p, n)
    return max(0.0, p - h), min(1.0, p + h)


def sample_size(
    p: float, accuracy: float, confidence: float = 0.95, relative: bool = False
) -> int:
    """Total observations needed for the stated accuracy.

    ``relative=False``: ``accuracy`` is absolute (0.02 for +/- 2 points).
    ``relative=True``: ``accuracy`` is a fraction of ``p`` (0.05 for +/- 5 % of p).
    """
    _check_p(p)
    if accuracy <= 0:
        raise ValueError("accuracy must be positive")
    z = z_value(confidence)
    if relative:
        if p == 0:
            raise ValueError("relative accuracy is undefined for p = 0")
        return ceil_count(z**2 * (1.0 - p) / (accuracy**2 * p))
    return ceil_count(z**2 * p * (1.0 - p) / accuracy**2)


def additional_observations(
    p: float, taken: int, accuracy: float, confidence: float = 0.95, relative: bool = False
) -> int:
    """Further observations needed beyond the ``taken`` pilot observations."""
    return max(0, sample_size(p, accuracy, confidence, relative) - taken)


def control_limits(p: float, n_per_subgroup: int, sigma: float = 3.0) -> tuple[float, float]:
    """p-chart limits ``p +/- sigma sqrt(p (1 - p) / n)`` for daily subgroups.

    Days whose proportion falls outside the limits are investigated and,
    if the cause is assignable, dropped from the study.
    """
    h = sigma * standard_error(p, n_per_subgroup)
    return max(0.0, p - h), min(1.0, p + h)


def standard_time_from_sampling(
    total_time: float,
    working_fraction: float,
    units_produced: float,
    rating: float = 1.0,
    allowance: float = 0.0,
    basis: str = "job",
) -> float:
    """Standard time per unit from a work sampling study.

    ``NT = total_time x working_fraction x rating / units`` and then the
    allowance is applied as in :func:`indeng.workstudy.standard_time`.
    """
    _check_p(working_fraction)
    if units_produced <= 0 or total_time <= 0:
        raise ValueError("total_time and units_produced must be positive")
    nt = total_time * working_fraction * rating / units_produced
    return standard_time(nt, allowance, basis)


def random_schedule(
    start: float, end: float, n: int, seed: int | None = None, min_gap: float = 0.0
) -> np.ndarray:
    """Random observation times between ``start`` and ``end`` (sorted).

    ``min_gap`` keeps successive observations apart (useful when the
    observer needs time to walk the route). Pass ``seed`` for a repeatable
    schedule.
    """
    if end <= start or n < 1:
        raise ValueError("need end > start and n >= 1")
    if min_gap * (n - 1) > end - start:
        raise ValueError("min_gap too large for this many observations")
    rng = np.random.default_rng(seed)
    span = (end - start) - min_gap * (n - 1)
    base = np.sort(rng.uniform(0.0, span, n))
    return start + base + min_gap * np.arange(n)


@dataclass
class WorkSampling:
    """Tally of a work sampling study.

    ``counts`` maps each activity category to the number of times it was
    observed, e.g. ``{"working": 240, "idle": 60}``.
    """

    counts: dict[str, int]

    @property
    def n(self) -> int:
        return int(sum(self.counts.values()))

    def proportion(self, activity: str) -> float:
        if self.n == 0:
            raise ValueError("no observations")
        return self.counts[activity] / self.n

    def interval(self, activity: str, confidence: float = 0.95) -> tuple[float, float]:
        return confidence_interval(self.proportion(activity), self.n, confidence)

    def additional_needed(
        self, activity: str, accuracy: float, confidence: float = 0.95, relative: bool = False
    ) -> int:
        return additional_observations(
            self.proportion(activity), self.n, accuracy, confidence, relative
        )

    def summary(self) -> dict[str, float]:
        return {k: v / self.n for k, v in self.counts.items()}
