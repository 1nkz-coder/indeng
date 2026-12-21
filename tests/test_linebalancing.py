"""Line balancing.

[G] Groover, Work Systems / Automation, Production Systems and CIM: the
    12-element example (Twc = 4.0 min) balanced with Tc = 1.0 min. Largest
    candidate rule solution: 2-5-1-4 (1.0), 3-6 (0.81), 8-10 (0.98),
    7-9 (0.59), 11-12 (0.62); also reproduced in lecture notes (Arif Rahman,
    "The Production Systems").
[S] Stevenson, Operations Management, ch. 6 problem 1: 420 min, 300 units,
    total 9.1 min -> cycle 1.4 min and at least 7 stations.
"""

import itertools
import random

import pytest

from indeng.linebalancing import PrecedenceGraph, balance, cycle_time, theoretical_min_stations

TIMES = {1: .2, 2: .4, 3: .7, 4: .1, 5: .3, 6: .11, 7: .32, 8: .6, 9: .27, 10: .38, 11: .5,
         12: .12}
PREDS = {3: [1], 4: [1, 2], 5: [2], 6: [3], 7: [3], 8: [3, 4], 9: [6, 7, 8], 10: [5, 8],
         11: [9, 10], 12: [11]}


@pytest.fixture
def groover():
    return PrecedenceGraph(TIMES, PREDS)


def test_groover_largest_candidate_rule(groover):
    b = balance(groover, 1.0, "lcr")
    assert [s.tasks for s in b.stations] == [[2, 5, 1, 4], [3, 6], [8, 10], [7, 9], [11, 12]]
    assert [round(s.time, 2) for s in b.stations] == [1.0, 0.81, 0.98, 0.59, 0.62]
    assert groover.total_time == pytest.approx(4.0)
    assert b.efficiency == pytest.approx(0.80)
    assert b.balance_delay == pytest.approx(0.20)


def test_groover_positional_weights(groover):
    pw = groover.positional_weights()
    expected = {1: 3.30, 2: 2.67, 3: 3.00, 4: 1.97, 5: 1.30, 6: 1.00, 7: 1.21, 8: 1.87,
                9: 0.89, 10: 1.00, 11: 0.62, 12: 0.12}
    for k, v in expected.items():
        assert pw[k] == pytest.approx(v)


def test_rpw_and_kw_are_feasible_and_minimal(groover):
    for method in ("rpw", "kw", "followers", "shortest", "comsoal", "exact"):
        b = balance(groover, 1.0, method, seed=1)
        _check_feasible(groover, b, 1.0)
        assert b.n_stations == 5  # theoretical minimum is 4; 5 is optimal here
    assert balance(groover, 1.0, "exact").n_stations == 5
    # RPW leaves the largest station time at 0.92 min
    assert balance(groover, 1.0, "rpw").max_station_time == pytest.approx(0.92)


def _check_feasible(g, b, c):
    assigned = b.assignment()
    assert sorted(assigned) == sorted(g.tasks)
    for s in b.stations:
        assert s.time <= c + 1e-9
    for k, ps in g.predecessors.items():
        for p in ps:
            assert assigned[p] <= assigned[k]


def test_stevenson_cycle_and_min_stations():
    c = cycle_time(420, 300)
    assert c == pytest.approx(1.4)
    assert theoretical_min_stations(9.1, c) == 7


def test_exact_matches_bruteforce_on_random_instances():
    rng = random.Random(5)
    for _ in range(25):
        n = rng.randint(4, 7)
        times = {i: rng.randint(1, 9) for i in range(n)}
        preds = {i: [j for j in range(i) if rng.random() < 0.3] for i in range(n)}
        g = PrecedenceGraph(times, preds)
        c = max(times.values()) + rng.randint(0, 6)
        opt = balance(g, c, "exact").n_stations
        assert opt == _brute_min_stations(g, c)
        for m in ("lcr", "rpw", "kw"):
            assert balance(g, c, m).n_stations >= opt


def _brute_min_stations(g, c):
    best = len(g.tasks)
    for perm in itertools.permutations(g.tasks):
        pos = {k: i for i, k in enumerate(perm)}
        if any(pos[p] > pos[k] for k, ps in g.predecessors.items() for p in ps):
            continue
        n, load = 1, 0.0
        for k in perm:
            if load + g.times[k] > c + 1e-9:
                n, load = n + 1, 0.0
            load += g.times[k]
        best = min(best, n)
    return best


def test_measures():
    g = PrecedenceGraph({"a": 6, "b": 5, "c": 3, "d": 2, "e": 2, "f": 2})
    # the largest candidate rule takes 6 then 3 and needs a third station;
    # the exact method finds two full stations (6+2+2 and 5+3+2)
    assert [s.time for s in balance(g, 10, "lcr").stations] == [9, 9, 2]
    b = balance(g, 10, "exact")
    assert sorted(s.time for s in b.stations) == [10, 10]
    assert b.smoothness_index == 0
    g2 = PrecedenceGraph({"a": 6, "b": 5, "c": 2})
    b2 = balance(g2, 8, "lcr")
    assert [s.time for s in b2.stations] == [8, 5]
    assert b2.smoothness_index == pytest.approx(3)
    assert b2.idle_time == pytest.approx(3)
    assert "efficiency" in b2.table()


def test_errors():
    with pytest.raises(ValueError, match="cycle"):
        PrecedenceGraph({1: 1, 2: 2}, {1: [2], 2: [1]})
    g = PrecedenceGraph({1: 5})
    with pytest.raises(ValueError, match="shorter"):
        balance(g, 4)
    with pytest.raises(ValueError):
        PrecedenceGraph({1: 1}, {1: [9]})
