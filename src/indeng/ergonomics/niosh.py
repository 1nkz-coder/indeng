"""Revised NIOSH lifting equation (RNLE).

``RWL = LC x HM x VM x DM x AM x FM x CM`` and ``LI = load / RWL``.

Metric (default): LC = 23 kg, HM = 25/H, VM = 1 - 0.003|V - 75|,
DM = 0.82 + 4.5/D, AM = 1 - 0.0032 A (H, V, D in cm, A in degrees).
US units (``units="us"``): LC = 51 lb, HM = 10/H, VM = 1 - 0.0075|V - 30|,
DM = 0.82 + 1.8/D (inches).

Each multiplier is set to 1 below its minimum distance and to 0 beyond its
maximum (H > 63 cm, V > 175 cm, D > 175 cm, A > 135 degrees), as the
Applications Manual specifies. Multipliers are not rounded; the manual's
worksheets round them to two decimals, which can move the RWL by a few
percent (pass ``round_multipliers=True`` to imitate the worksheets).

Reference
---------
Waters, T. R., Putz-Anderson, V. & Garg, A. *Applications Manual for the
Revised NIOSH Lifting Equation*, DHHS (NIOSH) Publication 94-110, 1994,
updated 2021 (Tables 5 and 7 for FM and CM).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

__all__ = [
    "FREQUENCY_TABLE",
    "frequency_multiplier",
    "coupling_multiplier",
    "LiftResult",
    "niosh_lift",
    "composite_lifting_index",
    "risk_category",
]

# Table 5 of the Applications Manual. Rows: lifts/min. Columns:
# (<=1 h, V<75), (<=1 h, V>=75), (<=2 h, V<75), (<=2 h, V>=75), (<=8 h, V<75), (<=8 h, V>=75)
_FREQ = np.array([0.2, 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
FREQUENCY_TABLE = np.array([
    [1.00, 1.00, 0.95, 0.95, 0.85, 0.85],
    [0.97, 0.97, 0.92, 0.92, 0.81, 0.81],
    [0.94, 0.94, 0.88, 0.88, 0.75, 0.75],
    [0.91, 0.91, 0.84, 0.84, 0.65, 0.65],
    [0.88, 0.88, 0.79, 0.79, 0.55, 0.55],
    [0.84, 0.84, 0.72, 0.72, 0.45, 0.45],
    [0.80, 0.80, 0.60, 0.60, 0.35, 0.35],
    [0.75, 0.75, 0.50, 0.50, 0.27, 0.27],
    [0.70, 0.70, 0.42, 0.42, 0.22, 0.22],
    [0.60, 0.60, 0.35, 0.35, 0.18, 0.18],
    [0.52, 0.52, 0.30, 0.30, 0.00, 0.15],
    [0.45, 0.45, 0.26, 0.26, 0.00, 0.13],
    [0.41, 0.41, 0.00, 0.23, 0.00, 0.00],
    [0.37, 0.37, 0.00, 0.21, 0.00, 0.00],
    [0.00, 0.34, 0.00, 0.00, 0.00, 0.00],
    [0.00, 0.31, 0.00, 0.00, 0.00, 0.00],
    [0.00, 0.28, 0.00, 0.00, 0.00, 0.00],
])

_LC = {"metric": 23.0, "us": 51.0}
_V_SPLIT = {"metric": 75.0, "us": 30.0}


def _duration_column(duration: str | float) -> int:
    if isinstance(duration, str):
        key = duration.lower()
        if key in ("short", "<=1h", "1h"):
            return 0
        if key in ("moderate", "<=2h", "2h"):
            return 1
        if key in ("long", "<=8h", "8h"):
            return 2
        raise ValueError("duration must be 'short', 'moderate', 'long' or hours")
    h = float(duration)
    if h <= 0 or h > 8:
        raise ValueError("lifting duration must be between 0 and 8 hours")
    return 0 if h <= 1 else 1 if h <= 2 else 2


def frequency_multiplier(
    frequency: float, duration: str | float = "short", v: float = 0.0, units: str = "metric"
) -> float:
    """FM from Table 5 of the manual, linearly interpolated between rows.

    ``frequency`` in lifts per minute (below 0.2 uses the 0.2 row; above 15
    gives 0). ``duration`` is ``"short"`` (<= 1 h), ``"moderate"`` (1 to 2 h),
    ``"long"`` (2 to 8 h) or hours. ``v`` is the vertical hand location at the
    origin, which selects the V < 75 cm (30 in) or V >= 75 cm column.
    """
    if frequency < 0:
        raise ValueError("frequency must be non-negative")
    col = 2 * _duration_column(duration) + (1 if v >= _V_SPLIT[units] else 0)
    if frequency > 15:
        return 0.0
    f = max(frequency, 0.2)
    return float(np.interp(f, _FREQ, FREQUENCY_TABLE[:, col]))


def coupling_multiplier(coupling: str, v: float, units: str = "metric") -> float:
    """CM (Table 7): good 1.00; fair 0.95 below 75 cm (30 in) else 1.00; poor 0.90."""
    c = coupling.lower()
    if c == "good":
        return 1.0
    if c == "fair":
        return 0.95 if v < _V_SPLIT[units] else 1.0
    if c == "poor":
        return 0.90
    raise ValueError("coupling must be 'good', 'fair' or 'poor'")


@dataclass
class LiftResult:
    load: float
    hm: float
    vm: float
    dm: float
    am: float
    fm: float
    cm: float
    lc: float

    @property
    def rwl(self) -> float:
        """Recommended weight limit."""
        return self.lc * self.hm * self.vm * self.dm * self.am * self.fm * self.cm

    @property
    def firwl(self) -> float:
        """Frequency-independent RWL (FM = 1)."""
        return self.rwl / self.fm if self.fm > 0 else 0.0

    @property
    def li(self) -> float:
        """Lifting index ``load / RWL`` (infinite if RWL is 0)."""
        return self.load / self.rwl if self.rwl > 0 else float("inf")

    @property
    def fili(self) -> float:
        """Frequency-independent lifting index."""
        return self.load / self.firwl if self.firwl > 0 else float("inf")

    def multipliers(self) -> dict[str, float]:
        return {"HM": self.hm, "VM": self.vm, "DM": self.dm, "AM": self.am,
                "FM": self.fm, "CM": self.cm}


def niosh_lift(
    load: float,
    h: float,
    v: float,
    d: float,
    a: float = 0.0,
    frequency: float = 0.2,
    duration: str | float = "short",
    coupling: str = "good",
    units: str = "metric",
    v_for_fm: float | None = None,
    round_multipliers: bool = False,
) -> LiftResult:
    """Recommended weight limit and lifting index for one lift.

    Parameters
    ----------
    load
        Weight of the object (kg, or lb with ``units="us"``).
    h, v
        Horizontal and vertical hand location at the point evaluated
        (origin or destination), cm or in.
    d
        Vertical travel distance between origin and destination.
    a
        Asymmetry angle in degrees.
    frequency, duration
        Lifts per minute and lifting duration (see :func:`frequency_multiplier`).
    coupling
        ``"good"``, ``"fair"`` or ``"poor"``.
    v_for_fm
        Vertical location used to choose the FM column (the manual uses the
        origin); defaults to ``v``.
    round_multipliers
        Round each multiplier to two decimals, as the manual's worksheets do.
    """
    if units not in _LC:
        raise ValueError("units must be 'metric' or 'us'")
    if min(h, v, d, a, load) < 0:
        raise ValueError("distances, angle and load must be non-negative")
    if units == "metric":
        hm = 1.0 if h <= 25 else 0.0 if h > 63 else 25.0 / h
        vm = 0.0 if v > 175 else 1.0 - 0.003 * abs(v - 75.0)
        dm = 1.0 if d <= 25 else 0.0 if d > 175 else 0.82 + 4.5 / d
    else:
        hm = 1.0 if h <= 10 else 0.0 if h > 25 else 10.0 / h
        vm = 0.0 if v > 70 else 1.0 - 0.0075 * abs(v - 30.0)
        dm = 1.0 if d <= 10 else 0.0 if d > 70 else 0.82 + 1.8 / d
    am = 0.0 if a > 135 else 1.0 - 0.0032 * a
    fm = frequency_multiplier(frequency, duration, v if v_for_fm is None else v_for_fm, units)
    cm = coupling_multiplier(coupling, v, units)
    ms = [hm, vm, dm, am, fm, cm]
    if round_multipliers:
        ms = [round(m, 2) for m in ms]
    hm, vm, dm, am, fm, cm = ms
    return LiftResult(load, hm, vm, dm, am, fm, cm, _LC[units])


def composite_lifting_index(
    tasks: Sequence[LiftResult],
    frequencies: Sequence[float],
    duration: str | float = "short",
    v_for_fm: Sequence[float] | None = None,
    units: str = "metric",
) -> float:
    """Composite lifting index (CLI) for a multi-task lifting job.

    Tasks are ranked by single-task LI (STLI = load / (FIRWL x FM(F_i))) in
    decreasing order, then
    ``CLI = STLI_1 + sum_k FILI_k (1/FM(F_1+...+F_k) - 1/FM(F_1+...+F_{k-1}))``
    (Applications Manual, section on multi-task jobs). FM for a summed
    frequency uses each task's own vertical location.
    """
    if len(tasks) != len(frequencies) or not tasks:
        raise ValueError("need one frequency per task")
    vs = list(v_for_fm) if v_for_fm is not None else [0.0] * len(tasks)
    stli = []
    for t, f, v in zip(tasks, frequencies, vs, strict=True):
        fm = frequency_multiplier(f, duration, v, units)
        stli.append(t.load / (t.firwl * fm) if t.firwl * fm > 0 else float("inf"))
    order = sorted(range(len(tasks)), key=lambda i: -stli[i])
    cli = stli[order[0]]
    cum = frequencies[order[0]]
    for i in order[1:]:
        fm_prev = frequency_multiplier(cum, duration, vs[i], units)
        cum += frequencies[i]
        fm_new = frequency_multiplier(cum, duration, vs[i], units)
        if fm_new == 0 or fm_prev == 0:
            return float("inf")
        cli += tasks[i].fili * (1.0 / fm_new - 1.0 / fm_prev)
    return cli


def risk_category(li: float) -> str:
    """Interpretation used by NIOSH and most practitioners.

    LI <= 1: nearly all healthy workers can do the task; 1 < LI <= 3: increased
    risk for some workers, consider controls; LI > 3: high risk, redesign.
    """
    if li <= 1.0:
        return "acceptable"
    if li <= 3.0:
        return "increased risk"
    return "high risk"
