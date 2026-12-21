"""Facility layout: flow and relationship charts, distance-based costs,
pairwise exchange, CRAFT and CORELAP.

Conventions
-----------
* A *flow* matrix ``F[i, j]`` holds trips (or loads) from department i to j.
  Only the total ``F[i, j] + F[j, i]`` matters for a distance-based cost.
* A *cost* matrix ``C[i, j]`` is the cost per unit distance per trip (all ones
  if omitted).
* Distances are rectilinear unless ``metric="euclidean"``.

References
----------
Tompkins, J. A. et al. *Facilities Planning*; Heragu, S. *Facilities Design*;
Armour, G. C. & Buffa, E. S. (1963) CRAFT, Management Science 9(2) 294-309;
Lee, R. C. & Moore, J. M. (1967) CORELAP, J. Ind. Eng. 18(3) 195-200.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

__all__ = [
    "distance_matrix",
    "layout_cost",
    "PairwiseExchangeResult",
    "pairwise_exchange",
    "best_assignment_bruteforce",
    "BlockLayout",
    "craft",
    "REL_WEIGHTS",
    "total_closeness_rating",
    "corelap",
    "adjacency_score",
]

Array = np.ndarray


def distance_matrix(
    points: Array | Sequence[Sequence[float]], metric: str = "rectilinear"
) -> Array:
    """Distances between centroids, rectilinear (default) or Euclidean."""
    p = np.asarray(points, dtype=float)
    if p.ndim != 2:
        raise ValueError("points must be an (n, 2) array")
    diff = p[:, None, :] - p[None, :, :]
    if metric == "rectilinear":
        return np.abs(diff).sum(axis=2)
    if metric == "euclidean":
        return np.sqrt((diff**2).sum(axis=2))
    raise ValueError("metric must be 'rectilinear' or 'euclidean'")


def layout_cost(
    flow: Array | Sequence[Sequence[float]],
    distance: Array | Sequence[Sequence[float]],
    assignment: Sequence[int] | None = None,
    cost: Array | Sequence[Sequence[float]] | None = None,
) -> float:
    """Total material handling cost ``sum f_ij c_ij d(loc_i, loc_j)``.

    ``assignment[i]`` is the location (row of ``distance``) of department i;
    default is department i at location i.
    """
    f = np.asarray(flow, dtype=float)
    d = np.asarray(distance, dtype=float)
    n = f.shape[0]
    a = np.arange(n) if assignment is None else np.asarray(assignment)
    c = np.ones_like(f) if cost is None else np.asarray(cost, dtype=float)
    return float((f * c * d[np.ix_(a, a)]).sum())


@dataclass
class PairwiseExchangeResult:
    assignment: list[int]
    cost: float
    history: list[tuple[tuple[int, int] | None, float]] = field(default_factory=list)


def pairwise_exchange(
    flow: Array | Sequence[Sequence[float]],
    distance: Array | Sequence[Sequence[float]],
    assignment: Sequence[int] | None = None,
    cost: Array | Sequence[Sequence[float]] | None = None,
) -> PairwiseExchangeResult:
    """Steepest-descent pairwise exchange (Tompkins et al.).

    Each iteration evaluates every swap of two departments' locations and
    makes the one that lowers the cost most; it stops when no swap helps.
    ``history`` lists the swap made and the cost after it (first entry is
    the starting cost). The result is a local optimum.
    """
    f = np.asarray(flow, dtype=float)
    n = f.shape[0]
    a = list(range(n)) if assignment is None else list(assignment)
    current = layout_cost(f, distance, a, cost)
    hist: list[tuple[tuple[int, int] | None, float]] = [(None, current)]
    while True:
        best_swap, best_cost = None, current
        for i, j in itertools.combinations(range(n), 2):
            b = a.copy()
            b[i], b[j] = b[j], b[i]
            c = layout_cost(f, distance, b, cost)
            if c < best_cost - 1e-12:
                best_swap, best_cost = (i, j), c
        if best_swap is None:
            break
        i, j = best_swap
        a[i], a[j] = a[j], a[i]
        current = best_cost
        hist.append((best_swap, current))
    return PairwiseExchangeResult(a, current, hist)


def best_assignment_bruteforce(
    flow: Array | Sequence[Sequence[float]],
    distance: Array | Sequence[Sequence[float]],
    cost: Array | Sequence[Sequence[float]] | None = None,
) -> tuple[list[int], float]:
    """Optimal assignment by enumerating all n! layouts (n up to 9)."""
    f = np.asarray(flow, dtype=float)
    n = f.shape[0]
    if n > 9:
        raise ValueError("enumeration is limited to 9 departments")
    best: tuple[list[int], float] | None = None
    for perm in itertools.permutations(range(n)):
        c = layout_cost(f, distance, perm, cost)
        if best is None or c < best[1] - 1e-12:
            best = (list(perm), c)
    assert best is not None
    return best


# ---------------------------------------------------------------- block layouts


class BlockLayout:
    """Grid block layout: ``grid[r, c]`` holds a department index or -1 (empty).

    Each grid cell is ``cell_size`` long on a side. Departments need not be
    rectangular. Centroids are cell-area weighted, measured in the same unit
    as ``cell_size``, with x along columns and y along rows.
    """

    def __init__(self, grid: Array | Sequence[Sequence[int]], cell_size: float = 1.0) -> None:
        self.grid = np.asarray(grid, dtype=int).copy()
        if self.grid.ndim != 2:
            raise ValueError("grid must be two-dimensional")
        self.cell_size = float(cell_size)

    @property
    def departments(self) -> list[int]:
        return sorted(int(v) for v in np.unique(self.grid) if v >= 0)

    def area(self, dept: int) -> float:
        return float((self.grid == dept).sum()) * self.cell_size**2

    def centroid(self, dept: int) -> tuple[float, float]:
        r, c = np.nonzero(self.grid == dept)
        if r.size == 0:
            raise ValueError(f"department {dept} has no cells")
        return ((c.mean() + 0.5) * self.cell_size, (r.mean() + 0.5) * self.cell_size)

    def centroids(self) -> Array:
        return np.array([self.centroid(d) for d in range(max(self.departments) + 1)])

    def adjacent(self, a: int, b: int) -> bool:
        """True if departments a and b share a cell edge."""
        g = self.grid
        h = (g[:, :-1] == a) & (g[:, 1:] == b) | (g[:, :-1] == b) & (g[:, 1:] == a)
        v = (g[:-1, :] == a) & (g[1:, :] == b) | (g[:-1, :] == b) & (g[1:, :] == a)
        return bool(h.any() or v.any())

    def cost(
        self,
        flow: Array | Sequence[Sequence[float]],
        cost: Array | Sequence[Sequence[float]] | None = None,
        metric: str = "rectilinear",
    ) -> float:
        return layout_cost(flow, distance_matrix(self.centroids(), metric), None, cost)

    def copy(self) -> BlockLayout:
        return BlockLayout(self.grid, self.cell_size)

    def __str__(self) -> str:
        width = max(2, len(str(max(self.departments, default=0))) + 1)
        return "\n".join(
            "".join(("." if v < 0 else str(v)).rjust(width) for v in row) for row in self.grid
        )


def _swap_departments(layout: BlockLayout, a: int, b: int) -> BlockLayout:
    """Exchange departments a and b, keeping each department's area.

    Equal areas: the cell sets are simply exchanged. Unequal areas (only
    attempted for adjacent departments): the combined cells are re-split so
    that b takes the cells nearest a's old centroid and a the rest.
    """
    new = layout.copy()
    g = new.grid
    ma, mb = g == a, g == b
    if ma.sum() == mb.sum():
        g[ma], g[mb] = b, a
        return new
    ca = np.array(layout.centroid(a)) / layout.cell_size - 0.5
    cells = np.argwhere(ma | mb)  # (row, col)
    xy = cells[:, ::-1].astype(float)
    order = np.argsort(np.abs(xy - ca).sum(axis=1), kind="stable")
    nb = int(mb.sum())
    for k, idx in enumerate(order):
        r, c = cells[idx]
        g[r, c] = b if k < nb else a
    return new


def craft(
    layout: BlockLayout,
    flow: Array | Sequence[Sequence[float]],
    cost: Array | Sequence[Sequence[float]] | None = None,
    fixed: Sequence[int] = (),
    metric: str = "rectilinear",
    max_iter: int = 100,
) -> tuple[BlockLayout, list[float]]:
    """CRAFT improvement by two-way exchanges.

    Candidate exchanges are pairs of departments with equal areas or a common
    border, as in the original CRAFT. Each iteration makes the exchange that
    lowers the centroid-to-centroid cost most (evaluated on the actual
    rearranged layout) and stops when none helps. Departments in ``fixed``
    (docks, columns) are never moved. Returns the final layout and the cost
    after each iteration.
    """
    current = layout.copy()
    c0 = current.cost(flow, cost, metric)
    history = [c0]
    depts = [d for d in current.departments if d not in set(fixed)]
    for _ in range(max_iter):
        best: tuple[float, BlockLayout] | None = None
        for a, b in itertools.combinations(depts, 2):
            if current.area(a) != current.area(b) and not current.adjacent(a, b):
                continue
            cand = _swap_departments(current, a, b)
            c = cand.cost(flow, cost, metric)
            if c < history[-1] - 1e-9 and (best is None or c < best[0]):
                best = (c, cand)
        if best is None:
            break
        current = best[1]
        history.append(best[0])
    return current, history


# ---------------------------------------------------------------- relationships

#: Closeness rating values used by CORELAP for the total closeness rating.
REL_WEIGHTS: dict[str, float] = {"A": 6, "E": 5, "I": 4, "O": 3, "U": 2, "X": 1}


def _rel_value(rel: Sequence[Sequence[str]], weights: dict[str, float]) -> Array:
    n = len(rel)
    v = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                code = (rel[i][j] or rel[j][i] or "U").strip().upper()
                if code not in weights:
                    raise ValueError(f"unknown closeness code {code!r}")
                v[i, j] = weights[code]
    return v


def total_closeness_rating(
    rel: Sequence[Sequence[str]], weights: dict[str, float] | None = None
) -> list[float]:
    """Total closeness rating (TCR) of each department from an REL chart.

    ``rel[i][j]`` is one of ``A E I O U X`` (only one triangle need be
    filled; the diagonal is ignored).
    """
    v = _rel_value(rel, weights or REL_WEIGHTS)
    return [float(x) for x in v.sum(axis=1)]


def corelap(
    rel: Sequence[Sequence[str]],
    weights: dict[str, float] | None = None,
) -> tuple[list[int], dict[int, tuple[int, int]]]:
    """CORELAP construction for unit-area departments.

    Placement order: the department with the highest TCR first; then, at each
    step, the unplaced department with the strongest relationship to any
    placed department (ties: higher TCR, then lower index). Each department
    is put in the free grid cell (8-neighbourhood) that maximises the sum of
    closeness values to its placed neighbours. Returns the placement order
    and ``{department: (row, col)}`` with the first department at (0, 0).
    """
    w = weights or REL_WEIGHTS
    v = _rel_value(rel, w)
    n = v.shape[0]
    tcr = v.sum(axis=1)
    order = [int(np.argmax(tcr))]
    placed = {order[0]: (0, 0)}
    while len(order) < n:
        rest = [k for k in range(n) if k not in placed]
        k = max(rest, key=lambda r: (max(v[r, p] for p in placed), tcr[r], -r))
        cells = {
            (r + dr, c + dc)
            for (r, c) in placed.values()
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
        } - set(placed.values())

        def score(cell: tuple[int, int], k: int = k) -> tuple[float, int]:
            s = 0.0
            for p, (r, c) in placed.items():
                if max(abs(r - cell[0]), abs(c - cell[1])) == 1:
                    s += v[k, p]
            return (s, -(abs(cell[0]) + abs(cell[1])))

        cell = max(sorted(cells), key=score)
        placed[k] = cell
        order.append(k)
    return order, placed


def adjacency_score(
    layout: BlockLayout,
    rel: Sequence[Sequence[str]],
    weights: dict[str, float] | None = None,
) -> float:
    """Sum of relationship values over pairs of departments that share a border.

    Default weights here are the adjacency-score values A=4, E=3, I=2, O=1,
    U=0, X=-4 (pass ``weights`` to use another scale).
    """
    w = weights or {"A": 4, "E": 3, "I": 2, "O": 1, "U": 0, "X": -4}
    v = _rel_value(rel, w)
    total = 0.0
    for a, b in itertools.combinations(layout.departments, 2):
        if layout.adjacent(a, b):
            total += v[a, b]
    return total
