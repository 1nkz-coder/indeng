"""Single-facility location on the plane.

A new facility serves existing facilities at points ``(a_i, b_i)`` with
weights ``w_i`` (trips, loads or cost per unit distance).

* :func:`rectilinear_median`: minimises ``sum w_i (|x - a_i| + |y - b_i|)``;
  each coordinate is a weighted median (Francis, McGinnis & White).
* :func:`centre_of_gravity`: minimises the weighted *squared* Euclidean
  distance; the weighted mean (also the usual "centre of gravity" method).
* :func:`weiszfeld`: minimises ``sum w_i * Euclidean distance`` (the Weber
  problem) by Weiszfeld's iteration.
* :func:`rectilinear_minimax`: minimises the largest rectilinear distance.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

__all__ = [
    "weighted_median",
    "rectilinear_median",
    "centre_of_gravity",
    "weiszfeld",
    "rectilinear_minimax",
    "total_weighted_distance",
]


def _prep(points: Sequence[Sequence[float]], weights: Sequence[float] | None):
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or p.shape[0] == 0:
        raise ValueError("points must be an (n, 2) array")
    w = np.ones(len(p)) if weights is None else np.asarray(weights, dtype=float)
    if w.shape != (len(p),) or np.any(w < 0) or w.sum() <= 0:
        raise ValueError("weights must be non-negative, one per point, not all zero")
    return p, w


def weighted_median(values: Sequence[float], weights: Sequence[float]) -> tuple[float, float]:
    """Interval ``(lo, hi)`` of weighted medians (``lo == hi`` when unique).

    Any value in the interval minimises ``sum w_i |x - v_i|``.
    """
    v = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    half = w.sum() / 2.0
    cum = np.cumsum(w)
    i = int(np.searchsorted(cum, half - 1e-12))
    if abs(cum[i] - half) < 1e-12 and i + 1 < len(v):
        return float(v[i]), float(v[i + 1])
    return float(v[i]), float(v[i])


def total_weighted_distance(
    x: float, y: float, points: Sequence[Sequence[float]], weights: Sequence[float] | None = None,
    metric: str = "rectilinear",
) -> float:
    p, w = _prep(points, weights)
    if metric == "rectilinear":
        d = np.abs(p[:, 0] - x) + np.abs(p[:, 1] - y)
    elif metric == "euclidean":
        d = np.hypot(p[:, 0] - x, p[:, 1] - y)
    elif metric == "squared":
        d = (p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2
    else:
        raise ValueError("metric must be 'rectilinear', 'euclidean' or 'squared'")
    return float((w * d).sum())


def rectilinear_median(
    points: Sequence[Sequence[float]], weights: Sequence[float] | None = None
) -> tuple[float, float]:
    """Optimal location for rectilinear distance (lower end of any tie interval)."""
    p, w = _prep(points, weights)
    return weighted_median(p[:, 0], w)[0], weighted_median(p[:, 1], w)[0]


def centre_of_gravity(
    points: Sequence[Sequence[float]], weights: Sequence[float] | None = None
) -> tuple[float, float]:
    """Weighted mean location (optimal for squared Euclidean distance)."""
    p, w = _prep(points, weights)
    c = (w[:, None] * p).sum(axis=0) / w.sum()
    return float(c[0]), float(c[1])


def weiszfeld(
    points: Sequence[Sequence[float]],
    weights: Sequence[float] | None = None,
    tol: float = 1e-10,
    max_iter: int = 10_000,
) -> tuple[float, float]:
    """Weber point for Euclidean distance by Weiszfeld's algorithm.

    Starts from the centre of gravity. If an existing point is optimal (the
    weight there is at least the pull of all others) that point is returned.
    """
    p, w = _prep(points, weights)
    # check each existing point for optimality (Kuhn's condition)
    for k in range(len(p)):
        diff = p[k] - np.delete(p, k, axis=0)
        dist = np.hypot(diff[:, 0], diff[:, 1])
        mask = dist > 0
        if not mask.all():
            continue
        pull = (np.delete(w, k)[:, None] * diff / dist[:, None]).sum(axis=0)
        if math.hypot(*pull) <= w[k] + 1e-12:
            return float(p[k, 0]), float(p[k, 1])
    x = np.array(centre_of_gravity(p, w))
    for _ in range(max_iter):
        d = np.hypot(*(p - x).T)
        d = np.maximum(d, 1e-15)
        new = (w[:, None] * p / d[:, None]).sum(axis=0) / (w / d).sum()
        if np.hypot(*(new - x)) < tol:
            x = new
            break
        x = new
    return float(x[0]), float(x[1])


def rectilinear_minimax(points: Sequence[Sequence[float]]) -> tuple[tuple[float, float], float]:
    """Location minimising the maximum rectilinear distance, and that distance.

    Uses the rotated coordinates ``u = x + y``, ``v = x - y``; returns the
    midpoint of the optimal segment.
    """
    p, _ = _prep(points, None)
    u = p[:, 0] + p[:, 1]
    v = p[:, 0] - p[:, 1]
    c1, c2 = u.min(), u.max()
    c3, c4 = v.min(), v.max()
    c5 = max(c2 - c1, c4 - c3)
    uc = (c1 + c2) / 2.0
    vc = (c3 + c4) / 2.0
    return ((uc + vc) / 2.0, (uc - vc) / 2.0), c5 / 2.0
