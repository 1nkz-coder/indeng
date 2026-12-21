"""RULA (Rapid Upper Limb Assessment).

Tables A, B and C and the posture-scoring rules are those of McAtamney, L. &
Corlett, E. N. (1993) RULA: a survey method for the investigation of
work-related upper limb disorders, *Applied Ergonomics* 24(2) 91-99, as laid
out on the common RULA employee assessment worksheet.

Use the ``*_score`` helpers to turn joint angles into body-part scores, then
:func:`rula` to combine them.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "RULA_TABLE_A",
    "RULA_TABLE_B",
    "RULA_TABLE_C",
    "upper_arm_score",
    "lower_arm_score",
    "wrist_score",
    "neck_score",
    "trunk_score",
    "RulaResult",
    "rula",
    "rula_action_level",
]

# Table A[upper arm 1-6][lower arm 1-3] -> [wrist 1-4 x twist 1-2]
RULA_TABLE_A = [
    [[1, 2, 2, 2, 2, 3, 3, 3], [2, 2, 2, 2, 3, 3, 3, 3], [2, 3, 3, 3, 3, 3, 4, 4]],
    [[2, 3, 3, 3, 3, 4, 4, 4], [3, 3, 3, 3, 3, 4, 4, 4], [3, 4, 4, 4, 4, 4, 5, 5]],
    [[3, 3, 4, 4, 4, 4, 5, 5], [3, 4, 4, 4, 4, 4, 5, 5], [4, 4, 4, 4, 4, 5, 5, 5]],
    [[4, 4, 4, 4, 4, 5, 5, 5], [4, 4, 4, 4, 4, 5, 5, 5], [4, 4, 4, 5, 5, 5, 6, 6]],
    [[5, 5, 5, 5, 5, 6, 6, 7], [5, 6, 6, 6, 6, 7, 7, 7], [6, 6, 6, 7, 7, 7, 7, 8]],
    [[7, 7, 7, 7, 7, 8, 8, 9], [8, 8, 8, 8, 8, 9, 9, 9], [9, 9, 9, 9, 9, 9, 9, 9]],
]

# Table B[neck 1-6] -> [trunk 1-6 x legs 1-2]
RULA_TABLE_B = [
    [1, 3, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7],
    [2, 3, 2, 3, 4, 5, 5, 5, 6, 7, 7, 7],
    [3, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7],
    [5, 5, 5, 6, 6, 7, 7, 7, 7, 7, 8, 8],
    [7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8],
    [8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9],
]

# Table C[score C 1-8+][score D 1-7+]
RULA_TABLE_C = [
    [1, 2, 3, 3, 4, 5, 5],
    [2, 2, 3, 4, 4, 5, 5],
    [3, 3, 3, 4, 4, 5, 6],
    [3, 3, 3, 4, 5, 6, 6],
    [4, 4, 4, 5, 6, 7, 7],
    [4, 4, 5, 6, 6, 7, 7],
    [5, 5, 6, 6, 7, 7, 7],
    [5, 5, 6, 7, 7, 7, 7],
]


def _clip(x: int, lo: int, hi: int, name: str) -> int:
    if not lo <= x <= hi:
        raise ValueError(f"{name} score must be between {lo} and {hi}")
    return x


def upper_arm_score(
    flexion: float, shoulder_raised: bool = False, abducted: bool = False, supported: bool = False
) -> int:
    """Upper arm: ``flexion`` in degrees (negative = extension)."""
    if -20 <= flexion <= 20:
        s = 1
    elif flexion < -20 or flexion <= 45:
        s = 2
    elif flexion <= 90:
        s = 3
    else:
        s = 4
    s += int(shoulder_raised) + int(abducted) - int(supported)
    return max(1, s)


def lower_arm_score(flexion: float, across_midline_or_out: bool = False) -> int:
    """Lower arm: elbow ``flexion`` in degrees; 60 to 100 scores 1."""
    s = 1 if 60 <= flexion <= 100 else 2
    return s + int(across_midline_or_out)


def wrist_score(flexion: float, deviated: bool = False) -> int:
    """Wrist: flexion/extension magnitude in degrees; 0 neutral, up to 15, over 15."""
    m = abs(flexion)
    s = 1 if m == 0 else 2 if m <= 15 else 3
    return s + int(deviated)


def neck_score(
    flexion: float, twisted: bool = False, side_bent: bool = False
) -> int:
    """Neck: ``flexion`` in degrees, negative for extension."""
    if flexion < 0:
        s = 4
    elif flexion <= 10:
        s = 1
    elif flexion <= 20:
        s = 2
    else:
        s = 3
    return s + int(twisted) + int(side_bent)


def trunk_score(
    flexion: float, twisted: bool = False, side_bent: bool = False, well_supported: bool = False
) -> int:
    """Trunk: ``flexion`` in degrees; 1 if upright or seated and well supported."""
    if well_supported or flexion <= 0:
        s = 1
    elif flexion <= 20:
        s = 2
    elif flexion <= 60:
        s = 3
    else:
        s = 4
    return s + int(twisted) + int(side_bent)


@dataclass
class RulaResult:
    table_a: int
    score_c: int
    table_b: int
    score_d: int
    score: int

    @property
    def action_level(self) -> int:
        return rula_action_level(self.score)


def rula(
    upper_arm: int,
    lower_arm: int,
    wrist: int,
    wrist_twist: int,
    neck: int,
    trunk: int,
    legs: int,
    muscle_use_a: int = 0,
    force_a: int = 0,
    muscle_use_b: int | None = None,
    force_b: int | None = None,
) -> RulaResult:
    """Grand RULA score from body-part scores.

    ``muscle_use`` is 1 if the posture is mainly static (held over 1 min) or
    repeated more than 4 times a minute. ``force`` is 0 (< 2 kg intermittent),
    1 (2 to 10 kg intermittent), 2 (2 to 10 kg static or repeated, or over
    10 kg intermittent) or 3 (over 10 kg static or repeated, or shock).
    Group B values default to the group A ones.
    """
    ua = _clip(upper_arm, 1, 6, "upper arm")
    la = _clip(lower_arm, 1, 3, "lower arm")
    w = _clip(wrist, 1, 4, "wrist")
    wt = _clip(wrist_twist, 1, 2, "wrist twist")
    n = _clip(neck, 1, 6, "neck")
    t = _clip(trunk, 1, 6, "trunk")
    lg = _clip(legs, 1, 2, "legs")
    mb = muscle_use_a if muscle_use_b is None else muscle_use_b
    fb = force_a if force_b is None else force_b
    a = RULA_TABLE_A[ua - 1][la - 1][2 * (w - 1) + (wt - 1)]
    b = RULA_TABLE_B[n - 1][2 * (t - 1) + (lg - 1)]
    c = a + muscle_use_a + force_a
    d = b + mb + fb
    score = RULA_TABLE_C[min(c, 8) - 1][min(d, 7) - 1]
    return RulaResult(a, c, b, d, score)


def rula_action_level(score: int) -> int:
    """1: acceptable (1-2); 2: investigate, change may be needed (3-4);
    3: investigate and change soon (5-6); 4: investigate and change now (7)."""
    if score <= 2:
        return 1
    if score <= 4:
        return 2
    if score <= 6:
        return 3
    return 4
