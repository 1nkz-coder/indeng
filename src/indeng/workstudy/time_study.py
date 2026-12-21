"""Stopwatch (direct) time study.

Conventions
-----------
* Times may be in any unit (minutes are usual); results come back in the same
  unit.
* A performance rating is a factor: ``1.25`` means the operator worked at
  125 % of normal pace. Ratings above 3 are rejected because they are almost
  certainly percentages passed by mistake.
* Allowances are fractions: ``0.15`` means 15 %. Two bases are in use:

  - ``basis="job"``: allowance as a fraction of normal (job) time,
    ``ST = NT (1 + A)`` (Freivalds & Niebel; Groover; Krajewski).
  - ``basis="workday"``: allowance as a fraction of the whole working day,
    ``ST = NT / (1 - A)`` (Stevenson; Heizer & Render).

References
----------
Freivalds, A. & Niebel, B. W. *Niebel's Methods, Standards, and Work Design*.
Groover, M. P. *Work Systems: The Methods, Measurement and Management of Work*.
Stevenson, W. J. *Operations Management*, chapter 7 (work design and
measurement).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from indeng.workstudy._stats import ceil_count, t_value, z_value

__all__ = [
    "elemental_times_from_continuous",
    "observed_time",
    "normal_time",
    "standard_time",
    "allowance_fraction",
    "required_observations",
    "observations_from_stats",
    "classic_required_observations",
    "mean_confidence_interval",
    "interval_from_stats",
    "Element",
    "TimeStudy",
    "TimeStudyResult",
]


def _as_times(times: Sequence[float]) -> np.ndarray:
    arr = np.asarray(times, dtype=float)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("times must be a non-empty one-dimensional sequence")
    if np.any(arr < 0):
        raise ValueError("times must be non-negative")
    return arr


def _check_rating(rating: float) -> None:
    if rating <= 0:
        raise ValueError("rating must be positive")
    if rating > 3:
        raise ValueError(
            f"rating {rating} looks like a percentage; pass a factor (1.25 for 125 %)"
        )


def _check_allowance(allowance: float) -> None:
    if allowance < 0 or allowance >= 1:
        raise ValueError("allowance must be a fraction in [0, 1), e.g. 0.15 for 15 %")


def elemental_times_from_continuous(readings: Sequence[float], start: float = 0.0) -> np.ndarray:
    """Convert continuous (cumulative) stopwatch readings into element times.

    With the continuous method the watch runs throughout the study and the
    analyst writes down the reading at the end of every element. Each element
    time is the difference between successive readings.

    Parameters
    ----------
    readings
        Cumulative watch readings at the end of each element, in order.
    start
        Watch reading when the study began (usually 0).
    """
    r = np.asarray(readings, dtype=float)
    if r.ndim != 1 or r.size == 0:
        raise ValueError("readings must be a non-empty one-dimensional sequence")
    t = np.diff(np.concatenate(([start], r)))
    if np.any(t < 0):
        raise ValueError("readings must not decrease; check for a missed watch reset")
    return t


def observed_time(times: Sequence[float], method: str = "mean") -> float:
    """Representative observed time of an element.

    ``method`` is ``"mean"`` (the usual choice) or ``"median"`` (robust when a
    few readings are disturbed). Remove foreign elements and obvious errors
    before calling.
    """
    arr = _as_times(times)
    if method == "mean":
        return float(arr.mean())
    if method == "median":
        return float(np.median(arr))
    raise ValueError("method must be 'mean' or 'median'")


def normal_time(observed: float, rating: float = 1.0, frequency: float = 1.0) -> float:
    """Normal time ``NT = OT x rating x frequency``.

    ``frequency`` is the number of times the element occurs per cycle (0.25 for
    an element done once every four cycles). Machine-controlled elements are
    not rated: leave ``rating`` at 1.
    """
    _check_rating(rating)
    if frequency < 0:
        raise ValueError("frequency must be non-negative")
    return observed * rating * frequency


def standard_time(normal: float, allowance: float, basis: str = "job") -> float:
    """Standard time from normal time and an allowance fraction.

    ``basis="job"``: ``ST = NT (1 + A)``; ``basis="workday"``: ``ST = NT / (1 - A)``.
    See the module docstring for which textbooks use which.
    """
    _check_allowance(allowance)
    if basis == "job":
        return normal * (1.0 + allowance)
    if basis == "workday":
        return normal / (1.0 - allowance)
    raise ValueError("basis must be 'job' or 'workday'")


def allowance_fraction(allowance_time: float, shift_time: float, basis: str = "job") -> float:
    """Allowance fraction from minutes of allowance per shift.

    ``basis="job"`` returns ``a / (shift - a)`` (fraction of working time);
    ``basis="workday"`` returns ``a / shift``. Both give the same standard time
    when used with :func:`standard_time` on the matching basis.
    """
    if shift_time <= 0 or not 0 <= allowance_time < shift_time:
        raise ValueError("need 0 <= allowance_time < shift_time")
    if basis == "job":
        return allowance_time / (shift_time - allowance_time)
    if basis == "workday":
        return allowance_time / shift_time
    raise ValueError("basis must be 'job' or 'workday'")


def required_observations(
    times: Sequence[float],
    accuracy: float,
    confidence: float = 0.95,
    relative: bool = True,
    method: str = "z",
) -> int:
    """Number of cycles needed so the mean is within the stated accuracy.

    ``relative=True``: ``accuracy`` is a fraction of the mean (0.05 for
    +/- 5 %) and ``n = (z s / (a xbar))**2``.
    ``relative=False``: ``accuracy`` is an absolute error in time units and
    ``n = (z s / e)**2``.

    ``s`` is the sample standard deviation of the pilot readings. With
    ``method="t"`` the Student t value is used and the calculation is iterated
    until the degrees of freedom agree with ``n`` (Freivalds & Niebel).
    Returns the total number of observations (subtract what has been taken to
    get the additional number).
    """
    arr = _as_times(times)
    if arr.size < 2:
        raise ValueError("need at least two pilot readings to estimate variability")
    return observations_from_stats(
        float(arr.std(ddof=1)),
        accuracy,
        confidence,
        mean=float(arr.mean()) if relative else None,
        method=method,
        n_pilot=arr.size,
    )


def observations_from_stats(
    std: float,
    accuracy: float,
    confidence: float = 0.95,
    mean: float | None = None,
    method: str = "z",
    n_pilot: int = 2,
) -> int:
    """Number of cycles from a pilot standard deviation.

    If ``mean`` is given, ``accuracy`` is relative to it (0.05 for +/- 5 %);
    otherwise ``accuracy`` is an absolute error in time units. ``n_pilot`` is
    the starting sample size for the iterative t method.
    """
    if accuracy <= 0 or std < 0:
        raise ValueError("accuracy must be positive and std non-negative")
    e = accuracy * mean if mean is not None else accuracy
    if e <= 0:
        raise ValueError("mean must be positive for a relative accuracy")
    if method == "z":
        return max(1, ceil_count((z_value(confidence) * std / e) ** 2))
    if method == "t":
        n = max(2, n_pilot)
        seen: set[int] = set()
        while n not in seen:
            seen.add(n)
            n = max(2, ceil_count((t_value(confidence, n - 1) * std / e) ** 2))
        return n
    raise ValueError("method must be 'z' or 't'")


def classic_required_observations(
    times: Sequence[float], accuracy: float = 0.05, z: float = 2.0
) -> int:
    """Traditional formula ``N' = ((z/k) sqrt(N sum x^2 - (sum x)^2) / sum x)^2``.

    With the defaults (z = 2, k = 0.05) this is the familiar "40" formula for
    about 95 % confidence and +/- 5 % accuracy. It uses the population form of
    the standard deviation, so it gives slightly fewer cycles than
    :func:`required_observations`.
    """
    arr = _as_times(times)
    n = arr.size
    sx = float(arr.sum())
    sxx = float((arr**2).sum())
    if sx <= 0:
        raise ValueError("readings must not all be zero")
    root = math.sqrt(max(n * sxx - sx**2, 0.0))
    return ceil_count(((z / accuracy) * root / sx) ** 2)


def mean_confidence_interval(
    times: Sequence[float], confidence: float = 0.95, method: str = "z"
) -> tuple[float, float]:
    """Confidence interval for the true mean element time.

    ``method="z"`` uses the normal value (as in most operations management
    texts); ``method="t"`` uses Student t, which is more correct for small
    studies.
    """
    arr = _as_times(times)
    if arr.size < 2:
        raise ValueError("need at least two readings")
    return interval_from_stats(
        float(arr.mean()), float(arr.std(ddof=1)), arr.size, confidence, method
    )


def interval_from_stats(
    mean: float, std: float, n: int, confidence: float = 0.95, method: str = "z"
) -> tuple[float, float]:
    """Confidence interval for the mean from summary statistics."""
    if n < 2 or std < 0:
        raise ValueError("need n >= 2 and std >= 0")
    se = std / math.sqrt(n)
    if method == "z":
        k = z_value(confidence)
    elif method == "t":
        k = t_value(confidence, n - 1)
    else:
        raise ValueError("method must be 'z' or 't'")
    return mean - k * se, mean + k * se


@dataclass
class Element:
    """One work element of a time study.

    Parameters
    ----------
    name
        Description of the element.
    times
        Observed element times (one per occurrence).
    rating
        Performance rating factor for the element, or ``None`` to use the
        study's overall rating. Ignored for machine-controlled elements.
    frequency
        Occurrences per cycle (1 for every cycle, 0.5 for every other cycle).
    machine
        ``True`` for machine-controlled elements, which are never rated.
    allowance
        Optional element-specific allowance fraction overriding the study's.
    """

    name: str
    times: Sequence[float]
    rating: float | None = None
    frequency: float = 1.0
    machine: bool = False
    allowance: float | None = None


@dataclass
class ElementResult:
    name: str
    observed: float
    rating: float
    frequency: float
    normal: float
    allowance: float
    standard: float


@dataclass
class TimeStudyResult:
    """Element-by-element and total times from :meth:`TimeStudy.compute`."""

    elements: list[ElementResult] = field(default_factory=list)

    @property
    def normal_time(self) -> float:
        return sum(e.normal for e in self.elements)

    @property
    def standard_time(self) -> float:
        return sum(e.standard for e in self.elements)

    def output_per_hour(self, time_unit_per_hour: float = 60.0) -> float:
        """Standard output per hour (default assumes times are in minutes)."""
        return time_unit_per_hour / self.standard_time

    def table(self) -> str:
        """Plain-text summary table."""
        head = f"{'Element':<28}{'OT':>9}{'Rating':>8}{'Freq':>7}{'NT':>9}{'Allow':>7}{'ST':>9}"
        rows = [head, "-" * len(head)]
        for e in self.elements:
            rows.append(
                f"{e.name[:27]:<28}{e.observed:>9.4f}{e.rating:>8.2f}{e.frequency:>7.3f}"
                f"{e.normal:>9.4f}{e.allowance:>7.1%}{e.standard:>9.4f}"
            )
        rows.append("-" * len(head))
        rows.append(
            f"{'Total':<28}{'':>9}{'':>8}{'':>7}{self.normal_time:>9.4f}{'':>7}"
            f"{self.standard_time:>9.4f}"
        )
        return "\n".join(rows)


@dataclass
class TimeStudy:
    """A complete stopwatch time study.

    Example
    -------
    >>> study = TimeStudy(
    ...     elements=[Element("Pick part", [0.10, 0.12, 0.11], rating=1.1),
    ...               Element("Machine cut", [0.50, 0.50, 0.51], machine=True)],
    ...     allowance=0.15)
    >>> round(study.compute().standard_time, 4)
    0.718
    """

    elements: list[Element]
    allowance: float = 0.0
    rating: float = 1.0
    basis: str = "job"
    method: str = "mean"

    def compute(self) -> TimeStudyResult:
        _check_allowance(self.allowance)
        result = TimeStudyResult()
        for el in self.elements:
            ot = observed_time(el.times, self.method)
            r = 1.0 if el.machine else (el.rating if el.rating is not None else self.rating)
            nt = normal_time(ot, r, el.frequency)
            a = el.allowance if el.allowance is not None else self.allowance
            st = standard_time(nt, a, self.basis)
            result.elements.append(ElementResult(el.name, ot, r, el.frequency, nt, a, st))
        return result
