"""Facility layout and location.

[T] Pairwise exchange example (Tompkins et al., Facilities Planning, as used
    in course notes, e.g. ENIE 453 lecture 11 and slidetodoc "Facility layout
    3"): four equal departments in a row, total cost 125, swapping 1 and 2
    gives 105.
"""

import itertools

import numpy as np
import pytest
from scipy.optimize import minimize

from indeng.layout import (
    BlockLayout,
    adjacency_score,
    best_assignment_bruteforce,
    corelap,
    craft,
    distance_matrix,
    layout_cost,
    pairwise_exchange,
    total_closeness_rating,
)
from indeng.location import (
    centre_of_gravity,
    rectilinear_median,
    rectilinear_minimax,
    total_weighted_distance,
    weighted_median,
    weiszfeld,
)

FLOW = [[0, 10, 15, 20], [0, 0, 10, 5], [0, 0, 0, 5], [0, 0, 0, 0]]
LINE = distance_matrix([[i, 0] for i in range(4)])


def test_tompkins_pairwise_exchange():
    assert layout_cost(FLOW, LINE) == 125
    assert layout_cost(FLOW, LINE, [1, 0, 2, 3]) == 105  # TC(1-2)
    res = pairwise_exchange(FLOW, LINE)
    assert res.history[0][1] == 125
    costs = [c for _, c in res.history]
    assert all(a > b for a, b in itertools.pairwise(costs))
    assert res.cost == 90
    assert best_assignment_bruteforce(FLOW, LINE)[1] == 90


def test_distance_metrics():
    d = distance_matrix([[0, 0], [3, 4]])
    assert d[0, 1] == 7
    assert distance_matrix([[0, 0], [3, 4]], "euclidean")[0, 1] == 5


def test_block_layout_and_craft():
    grid = [
        [0, 0, 1, 1],
        [0, 0, 1, 1],
        [2, 2, 3, 3],
        [2, 2, 3, 3],
    ]
    lay = BlockLayout(grid, cell_size=10)
    assert lay.centroid(0) == (10, 10)
    assert lay.area(3) == 400
    assert lay.adjacent(0, 1) and not lay.adjacent(0, 3)
    flow = np.zeros((4, 4))
    flow[0, 3] = 50  # heavy flow between opposite corners
    flow[1, 2] = 1
    start = lay.cost(flow)
    new, hist = craft(lay, flow)
    assert hist[0] == start and hist[-1] < start
    for d in range(4):
        assert new.area(d) == lay.area(d)
    assert new.adjacent(0, 3)


def test_craft_unequal_adjacent_swap_keeps_areas():
    grid = [
        [0, 0, 0, 1],
        [0, 0, 0, 1],
        [2, 2, 3, 3],
    ]
    lay = BlockLayout(grid)
    flow = np.zeros((4, 4))
    flow[1, 2] = 10
    flow[0, 3] = 1
    new, hist = craft(lay, flow)
    assert all(a >= b for a, b in itertools.pairwise(hist))
    for d in range(4):
        assert new.area(d) == lay.area(d)


def test_craft_fixed_department_stays():
    grid = [[0, 1, 2, 3]]
    lay = BlockLayout(grid)
    flow = np.zeros((4, 4))
    flow[0, 3] = 10
    new, _ = craft(lay, flow, fixed=[0])
    assert new.grid[0, 0] == 0


def test_rel_chart_tcr_corelap_and_adjacency():
    rel = [
        ["", "A", "E", "U"],
        ["", "", "I", "X"],
        ["", "", "", "O"],
        ["", "", "", ""],
    ]
    tcr = total_closeness_rating(rel)
    assert tcr == [6 + 5 + 2, 6 + 4 + 1, 5 + 4 + 3, 2 + 1 + 3]
    order, cells = corelap(rel)
    assert order[0] == 0  # highest TCR (13)
    assert order[1] == 1  # A relationship with department 0
    assert len(set(cells.values())) == 4
    lay = BlockLayout([[0, 1], [2, 3]])
    # adjacent pairs: 0-1 (A=4), 0-2 (E=3), 1-3 (X=-4), 2-3 (O=1)
    assert adjacency_score(lay, rel) == 4 + 3 - 4 + 1


# ---------------------------------------------------------------- location

PTS = [[2, 2], [10, 3], [4, 9], [8, 8], [1, 5]]
W = [5, 1, 3, 2, 4]


def test_weighted_median():
    assert weighted_median([1, 2, 3], [1, 1, 1]) == (2, 2)
    assert weighted_median([1, 2, 3, 4], [1, 1, 1, 1]) == (2, 3)


def test_rectilinear_median_is_optimal():
    x, y = rectilinear_median(PTS, W)
    best = total_weighted_distance(x, y, PTS, W)
    grid = np.linspace(0, 11, 111)
    brute = min(total_weighted_distance(a, b, PTS, W) for a in grid for b in grid)
    assert best <= brute + 1e-9


def test_centre_of_gravity_minimises_squared_distance():
    x, y = centre_of_gravity(PTS, W)
    res = minimize(lambda z: total_weighted_distance(z[0], z[1], PTS, W, "squared"), [0, 0])
    assert (x, y) == pytest.approx(tuple(res.x), abs=1e-5)


def test_weiszfeld_matches_numerical_optimum():
    x, y = weiszfeld(PTS, W)
    res = minimize(
        lambda z: total_weighted_distance(z[0], z[1], PTS, W, "euclidean"),
        centre_of_gravity(PTS, W), method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12},
    )
    assert total_weighted_distance(x, y, PTS, W, "euclidean") <= res.fun + 1e-7


def test_weiszfeld_dominant_point():
    assert weiszfeld([[0, 0], [1, 0], [0, 1]], [10, 1, 1]) == (0.0, 0.0)


def test_minimax():
    (x, y), r = rectilinear_minimax([[0, 0], [4, 0], [0, 4], [4, 4]])
    assert r == 4
    corners = [[0, 0], [4, 0], [0, 4], [4, 4]]
    assert max(abs(x - a) + abs(y - b) for a, b in corners) == pytest.approx(4)
