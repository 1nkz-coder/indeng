"""REBA (Rapid Entire Body Assessment).

Tables A, B and C and the scoring rules are those of Hignett, S. &
McAtamney, L. (2000) Rapid Entire Body Assessment (REBA), *Applied
Ergonomics* 31 201-205, as laid out on the common REBA worksheet.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "REBA_TABLE_A",
    "REBA_TABLE_B",
    "REBA_TABLE_C",
    "reba_neck_score",
    "reba_trunk_score",
    "reba_legs_score",
    "reba_upper_arm_score",
    "reba_lower_arm_score",
    "reba_wrist_score",
    "load_score",
    "RebaResult",
    "reba",
    "reba_risk_level",
]

# Table A[trunk 1-5] -> [neck 1-3 x legs 1-4]
REBA_TABLE_A = [
    [1, 2, 3, 4, 1, 2, 3, 4, 3, 3, 5, 6],
    [2, 3, 4, 5, 3, 4, 5, 6, 4, 5, 6, 7],
    [2, 4, 5, 6, 4, 5, 6, 7, 5, 6, 7, 8],
    [3, 5, 6, 7, 5, 6, 7, 8, 6, 7, 8, 9],
    [4, 6, 7, 8, 6, 7, 8, 9, 7, 8, 9, 9],
]

# Table B[upper arm 1-6] -> [lower arm 1-2 x wrist 1-3]
REBA_TABLE_B = [
    [1, 2, 2, 1, 2, 3],
    [1, 2, 3, 2, 3, 4],
    [3, 4, 5, 4, 5, 5],
    [4, 5, 5, 5, 6, 7],
    [6, 7, 8, 7, 8, 8],
    [7, 8, 8, 8, 9, 9],
]

# Table C[score A 1-12][score B 1-12]
REBA_TABLE_C = [
    [1, 1, 1, 2, 3, 3, 4, 5, 6, 7, 7, 7],
    [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 7, 8],
    [2, 3, 3, 3, 4, 5, 6, 7, 7, 8, 8, 8],
    [3, 4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9],
    [4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9, 9],
    [6, 6, 6, 7, 8, 8, 9, 9, 10, 10, 10, 10],
    [7, 7, 7, 8, 9, 9, 9, 10, 10, 11, 11, 11],
    [8, 8, 8, 9, 10, 10, 10, 10, 10, 11, 11, 11],
    [9, 9, 9, 10, 10, 10, 11, 11, 11, 12, 12, 12],
    [10, 10, 10, 11, 11, 11, 11, 12, 12, 12, 12, 12],
    [11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 12, 12],
    [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12],
]


def _check(x: int, lo: int, hi: int, name: str) -> int:
    if not lo <= x <= hi:
        raise ValueError(f"{name} score must be between {lo} and {hi}")
    return x


def reba_neck_score(flexion: float, twisted_or_side_bent: bool = False) -> int:
    """Neck: 0 to 20 degrees flexion scores 1; over 20 or any extension scores 2."""
    s = 1 if 0 <= flexion <= 20 else 2
    return s + int(twisted_or_side_bent)


def reba_trunk_score(flexion: float, twisted_or_side_bent: bool = False) -> int:
    """Trunk: ``flexion`` in degrees, negative for extension."""
    if flexion == 0:
        s = 1
    elif -20 <= flexion <= 20:
        s = 2
    elif flexion < -20 or flexion <= 60:
        s = 3
    else:
        s = 4
    return s + int(twisted_or_side_bent)


def reba_legs_score(
    bilateral: bool = True, knee_flexion: float = 0.0, sitting: bool = False
) -> int:
    """Legs: 1 bilateral weight bearing (or walking/sitting), 2 unilateral;
    +1 for 30 to 60 degrees of knee flexion, +2 over 60 (not when sitting)."""
    s = 1 if bilateral else 2
    if not sitting:
        if knee_flexion > 60:
            s += 2
        elif knee_flexion >= 30:
            s += 1
    return s


def reba_upper_arm_score(
    flexion: float, shoulder_raised: bool = False, abducted: bool = False, supported: bool = False
) -> int:
    if -20 <= flexion <= 20:
        s = 1
    elif flexion < -20 or flexion <= 45:
        s = 2
    elif flexion <= 90:
        s = 3
    else:
        s = 4
    return max(1, s + int(shoulder_raised) + int(abducted) - int(supported))


def reba_lower_arm_score(flexion: float) -> int:
    return 1 if 60 <= flexion <= 100 else 2


def reba_wrist_score(flexion: float, deviated_or_twisted: bool = False) -> int:
    return (1 if abs(flexion) <= 15 else 2) + int(deviated_or_twisted)


def load_score(load_kg: float, shock: bool = False) -> int:
    """Load/force: < 5 kg 0, 5 to 10 kg 1, > 10 kg 2; +1 for shock or rapid build-up."""
    s = 0 if load_kg < 5 else 1 if load_kg <= 10 else 2
    return s + int(shock)


@dataclass
class RebaResult:
    table_a: int
    score_a: int
    table_b: int
    score_b: int
    table_c: int
    score: int

    @property
    def risk(self) -> str:
        return reba_risk_level(self.score)


def reba(
    neck: int,
    trunk: int,
    legs: int,
    upper_arm: int,
    lower_arm: int,
    wrist: int,
    load: int = 0,
    coupling: int = 0,
    activity: int = 0,
) -> RebaResult:
    """REBA score from body-part scores.

    ``load`` is the load/force score (see :func:`load_score`), ``coupling``
    0 good, 1 fair, 2 poor, 3 unacceptable, and ``activity`` 0 to 3 (+1 each
    for a static hold over 1 min, repeated small-range actions more than 4
    times a minute, and rapid large changes in posture or an unstable base).
    """
    n = _check(neck, 1, 3, "neck")
    t = _check(trunk, 1, 5, "trunk")
    lg = _check(legs, 1, 4, "legs")
    ua = _check(upper_arm, 1, 6, "upper arm")
    la = _check(lower_arm, 1, 2, "lower arm")
    w = _check(wrist, 1, 3, "wrist")
    _check(load, 0, 3, "load")
    _check(coupling, 0, 3, "coupling")
    _check(activity, 0, 3, "activity")
    a = REBA_TABLE_A[t - 1][4 * (n - 1) + (lg - 1)]
    b = REBA_TABLE_B[ua - 1][3 * (la - 1) + (w - 1)]
    sa = min(a + load, 12)
    sb = min(b + coupling, 12)
    c = REBA_TABLE_C[sa - 1][sb - 1]
    return RebaResult(a, sa, b, sb, c, c + activity)


def reba_risk_level(score: int) -> str:
    """1 negligible, 2-3 low, 4-7 medium, 8-10 high, 11-15 very high."""
    if score <= 1:
        return "negligible"
    if score <= 3:
        return "low"
    if score <= 7:
        return "medium"
    if score <= 10:
        return "high"
    return "very high"
