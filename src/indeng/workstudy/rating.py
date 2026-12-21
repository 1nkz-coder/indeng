"""Performance rating.

The Westinghouse (levelling) system rates an operator on four factors and adds
the factor values to 1. The table below is the one reproduced in Freivalds &
Niebel's *Methods, Standards, and Work Design* and in many work study texts.
"""

from __future__ import annotations

__all__ = [
    "WESTINGHOUSE_SKILL",
    "WESTINGHOUSE_EFFORT",
    "WESTINGHOUSE_CONDITIONS",
    "WESTINGHOUSE_CONSISTENCY",
    "westinghouse_factor",
    "synthetic_rating",
]

WESTINGHOUSE_SKILL: dict[str, float] = {
    "A1": 0.15, "A2": 0.13,  # superskill
    "B1": 0.11, "B2": 0.08,  # excellent
    "C1": 0.06, "C2": 0.03,  # good
    "D": 0.00,               # average
    "E1": -0.05, "E2": -0.10,  # fair
    "F1": -0.16, "F2": -0.22,  # poor
}

WESTINGHOUSE_EFFORT: dict[str, float] = {
    "A1": 0.13, "A2": 0.12,  # excessive
    "B1": 0.10, "B2": 0.08,  # excellent
    "C1": 0.05, "C2": 0.02,  # good
    "D": 0.00,               # average
    "E1": -0.04, "E2": -0.08,  # fair
    "F1": -0.12, "F2": -0.17,  # poor
}

WESTINGHOUSE_CONDITIONS: dict[str, float] = {
    "A": 0.06,   # ideal
    "B": 0.04,   # excellent
    "C": 0.02,   # good
    "D": 0.00,   # average
    "E": -0.03,  # fair
    "F": -0.07,  # poor
}

WESTINGHOUSE_CONSISTENCY: dict[str, float] = {
    "A": 0.04,   # perfect
    "B": 0.03,   # excellent
    "C": 0.01,   # good
    "D": 0.00,   # average
    "E": -0.02,  # fair
    "F": -0.04,  # poor
}


def _lookup(table: dict[str, float], grade: str, factor: str) -> float:
    key = grade.strip().upper()
    if key not in table:
        raise ValueError(f"unknown {factor} grade {grade!r}; choose from {sorted(table)}")
    return table[key]


def westinghouse_factor(
    skill: str = "D", effort: str = "D", conditions: str = "D", consistency: str = "D"
) -> float:
    """Westinghouse levelling factor, ``1 + skill + effort + conditions + consistency``.

    Grades are given as in the table, e.g. ``skill="B1"``, ``conditions="D"``.

    >>> westinghouse_factor("B1", "B1", "D", "A")
    1.25
    """
    total = (
        _lookup(WESTINGHOUSE_SKILL, skill, "skill")
        + _lookup(WESTINGHOUSE_EFFORT, effort, "effort")
        + _lookup(WESTINGHOUSE_CONDITIONS, conditions, "conditions")
        + _lookup(WESTINGHOUSE_CONSISTENCY, consistency, "consistency")
    )
    return round(1.0 + total, 10)


def synthetic_rating(predetermined_time: float, observed_time: float) -> float:
    """Synthetic rating factor ``P / A``.

    ``predetermined_time`` is the time for an element from a predetermined
    time system (or standard data) and ``observed_time`` the mean observed
    time of the same element. The factor is then applied to the manual
    elements of the study.
    """
    if predetermined_time <= 0 or observed_time <= 0:
        raise ValueError("times must be positive")
    return predetermined_time / observed_time
