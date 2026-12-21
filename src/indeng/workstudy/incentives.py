"""Wage incentive plans based on time saved against a standard.

All plans use hours for times and a rate per hour. ``standard`` is the
standard (allowed) time for the work done and ``actual`` the time taken.
When the worker takes longer than the standard, the time-saved plans
(standard hour, Halsey, Rowan) guarantee the day rate. The piece-rate plans
pay only for output unless a guaranteed rate is given.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "Earnings",
    "day_work",
    "standard_hour_plan",
    "halsey",
    "rowan",
    "piece_rate",
    "taylor_differential",
]


@dataclass
class Earnings:
    """Earnings for a job or period."""

    basic: float
    bonus: float
    hours: float

    @property
    def total(self) -> float:
        return self.basic + self.bonus

    @property
    def effective_rate(self) -> float:
        """Total earnings per hour actually worked."""
        return self.total / self.hours if self.hours > 0 else float("nan")


def _check(standard: float, actual: float, rate: float) -> None:
    if standard < 0 or actual <= 0 or rate < 0:
        raise ValueError("need standard >= 0, actual > 0 and rate >= 0")


def day_work(actual: float, rate: float) -> Earnings:
    """Time rate only: ``actual x rate``."""
    _check(0.0, actual, rate)
    return Earnings(actual * rate, 0.0, actual)


def standard_hour_plan(standard: float, actual: float, rate: float) -> Earnings:
    """100 % premium (standard hour) plan: paid for standard hours earned, day rate guaranteed."""
    _check(standard, actual, rate)
    basic = actual * rate
    return Earnings(basic, max(0.0, standard - actual) * rate, actual)


def halsey(standard: float, actual: float, rate: float, share: float = 0.5) -> Earnings:
    """Halsey premium plan: bonus = ``share x time saved x rate`` (share usually 1/2 or 1/3)."""
    _check(standard, actual, rate)
    if not 0 <= share <= 1:
        raise ValueError("share must be between 0 and 1")
    return Earnings(actual * rate, share * max(0.0, standard - actual) * rate, actual)


def rowan(standard: float, actual: float, rate: float) -> Earnings:
    """Rowan plan: bonus = ``(time saved / standard) x actual x rate``.

    The bonus can never exceed the basic wage, however much time is saved.
    """
    _check(standard, actual, rate)
    if standard <= 0:
        raise ValueError("standard must be positive for the Rowan plan")
    saved = max(0.0, standard - actual)
    return Earnings(actual * rate, saved / standard * actual * rate, actual)


def piece_rate(
    units: float, rate_per_piece: float, hours: float, guaranteed_rate: float | None = None
) -> Earnings:
    """Straight piece rate, optionally with a guaranteed hourly minimum.

    Any amount above the guarantee is reported as bonus.
    """
    if units < 0 or rate_per_piece < 0 or hours <= 0:
        raise ValueError("need units >= 0, rate_per_piece >= 0 and hours > 0")
    pay = units * rate_per_piece
    if guaranteed_rate is None:
        return Earnings(pay, 0.0, hours)
    floor = guaranteed_rate * hours
    return Earnings(floor, max(0.0, pay - floor), hours) if pay >= floor else Earnings(
        floor, 0.0, hours
    )


def taylor_differential(
    units: float,
    standard_output: float,
    low_rate: float,
    high_rate: float,
    hours: float,
) -> Earnings:
    """Taylor differential piece rate.

    Every piece is paid at ``high_rate`` if output reaches ``standard_output``,
    otherwise every piece is paid at ``low_rate``.
    """
    if hours <= 0 or units < 0:
        raise ValueError("need units >= 0 and hours > 0")
    rate = high_rate if units >= standard_output else low_rate
    return Earnings(units * rate, 0.0, hours)
