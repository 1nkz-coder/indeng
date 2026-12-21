"""Production planning.

[H]  Heizer & Render, Operations Management, ch. 14 lot-sizing example:
     net requirements 0 30 40 0 10 40 30 0 30 55, S = $100, H = $1/unit/week.
     Lot-for-lot 7 setups, $700; part-period balancing 3 setups $300 +
     holding $190 = $490.
[A]  Dynamic lot sizing example (AUC, MENG 445): demand 10 15 12 16 15 12
     18 14 22 16, order cost $150, carrying $2 per unit per period on average
     inventory; part-period balancing total $1,022.
[R]  Recitation problem: net requirements 45 75 105 12 50, h = $2, K = $200.
     Silver-Meal orders 120, 117, 50; part-period balancing 120, 167.
[SM] Silver-Meal example: K = $80, h = $1, r = 25 5 25 30 -> lots 30, 0, 55, 0.
[L]  Liberopoulos lecture (Nahmias data): demand 20 50 10 50 50 10 20 40 20 30,
     K = 100, h = 1; lot-for-lot $1,000; fixed order period of 2 gives orders
     70 60 60 60 50 and holding 180.
[M]  MRP record example 15.1: LAPDESK, lot size multiples of 50, lead time 1,
     on hand 20, gross 0 60 0 60 0 -> net 40 and 50, receipts 50 in periods
     2 and 4, releases in periods 1 and 3.
[HS] Heizer & Render sequencing example: jobs A-E with times 6 2 8 3 9 and
     due dates 8 6 18 15 23; LPT order E-C-A-D-B.
[UK] Course example: A 20/30, B 30/50, C 10/25, D 16/80, E 18/60; FCFS mean
     flow time 60, mean lateness (tardiness) 13.8.
[J1] NPTEL lecture 15: M1 10 8 12 15 8, M2 8 10 12 9 16; Johnson sequence
     J2-J5-J3-J4-J1, makespan 63.
[J2] Johnson's rule example: J1 9/7, J2 5/4, J3 10/9, J4 1/5, J5 3/2 ->
     J4, J3, J1, J2, J5.
"""

import itertools

import pytest

from indeng.planning import (
    AggregateCosts,
    Item,
    Job,
    chase_plan,
    compare_methods,
    eoq,
    evaluate_plan,
    flow_shop_makespan,
    johnson,
    johnson_three,
    least_unit_cost,
    level_plan,
    lot_for_lot,
    low_level_codes,
    moore_hodgson,
    mrp,
    part_period_balancing,
    periodic_order_quantity,
    plan_cost,
    sequence,
    silver_meal,
    wagner_whitin,
)

HEIZER = [0, 30, 40, 0, 10, 40, 30, 0, 30, 55]


def test_heizer_lot_for_lot_and_ppb():
    l4l = lot_for_lot(HEIZER, 100, 1)
    assert l4l.n_setups == 7 and l4l.total_cost == 700
    ppb = part_period_balancing(HEIZER, 100, 1)
    assert ppb.n_setups == 3 and ppb.setup_cost == 300 and ppb.holding_cost == 190
    assert ppb.total_cost == 490


def test_wagner_whitin_is_optimal():
    ww = wagner_whitin(HEIZER, 100, 1)
    for plan in compare_methods(HEIZER, 100, 1):
        assert ww.total_cost <= plan.total_cost + 1e-9
    # brute force over every set of order periods
    n = len(HEIZER)
    best = float("inf")
    for mask in itertools.product([0, 1], repeat=n):
        q, open_ = [0.0] * n, None
        for t in range(n):
            if mask[t]:
                open_ = t
            if HEIZER[t] > 0:
                if open_ is None:
                    break
                q[open_] += HEIZER[t]
        else:
            best = min(best, plan_cost(HEIZER, q, 100, 1).total_cost)
    assert ww.total_cost == pytest.approx(best)


def test_average_holding_convention_ppb():
    d = [10, 15, 12, 16, 15, 12, 18, 14, 22, 16]
    p = part_period_balancing(d, 150, 2, holding="average")
    assert p.orders == [37, 0, 0, 43, 0, 0, 54, 0, 0, 16]
    assert p.total_cost == pytest.approx(1022)


def test_recitation_silver_meal_and_ppb():
    r = [45, 75, 105, 12, 50]
    assert silver_meal(r, 200, 2).orders == [120, 0, 117, 0, 50]
    assert part_period_balancing(r, 200, 2).orders == [120, 0, 167, 0, 0]


def test_silver_meal_small_example():
    assert silver_meal([25, 5, 25, 30], 80, 1).orders == [30, 0, 55, 0]


def test_nahmias_l4l_and_fixed_period():
    d = [20, 50, 10, 50, 50, 10, 20, 40, 20, 30]
    assert lot_for_lot(d, 100, 1).total_cost == 1000
    p = periodic_order_quantity(d, 2, 100, 1)
    assert [x for x in p.orders if x] == [70, 60, 60, 60, 50]
    assert p.holding_cost == 180


def test_eoq_and_luc():
    assert eoq(30, 60, 1) == pytest.approx(60)
    luc = least_unit_cost(HEIZER, 100, 1)
    assert sum(luc.orders) == sum(HEIZER)
    with pytest.raises(ValueError, match="shortage"):
        plan_cost([10, 10], [10, 0], 1, 1)


def test_mrp_lot_multiple_record():
    rec = mrp([Item("LAPDESK", lead_time=1, on_hand=20, lot_rule=("MULT", 50))],
              {"LAPDESK": [0, 60, 0, 60, 0]})["LAPDESK"]
    assert rec.net == [0, 40, 0, 50, 0]
    assert rec.planned_receipts == [0, 50, 0, 50, 0]
    assert rec.planned_releases == [50, 0, 50, 0, 0]
    assert rec.on_hand == [20, 10, 10, 0, 0]


def test_mrp_explosion():
    items = [
        Item("A", lead_time=1, components={"B": 2, "C": 1}),
        Item("B", lead_time=2, on_hand=10, components={"C": 3}),
        Item("C", lead_time=1, on_hand=5, scheduled_receipts={2: 20}),
    ]
    assert low_level_codes({i.name: i for i in items}) == {"A": 0, "B": 1, "C": 2}
    r = mrp(items, {"A": [0, 0, 0, 0, 10, 0]})
    assert r["A"].planned_releases == [0, 0, 0, 10, 0, 0]
    assert r["B"].gross == [0, 0, 0, 20, 0, 0]
    assert r["B"].planned_receipts == [0, 0, 0, 10, 0, 0]
    assert r["B"].planned_releases == [0, 10, 0, 0, 0, 0]
    # C: 3 per B released in period 2, plus 1 per A released in period 4
    assert r["C"].gross == [0, 30, 0, 10, 0, 0]
    assert r["C"].net == [0, 5, 0, 10, 0, 0]
    assert r["C"].planned_releases == [5, 0, 10, 0, 0, 0]
    assert "Planned releases" in r["C"].table()


def test_mrp_poq_and_past_due():
    r = mrp([Item("X", lead_time=2, lot_rule=("POQ", 2))], {"X": [10, 0, 5, 5, 8, 2]})["X"]
    assert r.planned_receipts == [10, 0, 10, 0, 10, 0]
    assert r.past_due == 10


HJ = {"A": (6, 8), "B": (2, 6), "C": (8, 18), "D": (3, 15), "E": (9, 23)}


@pytest.mark.parametrize(
    "rule, order, act, util, jobs, late",
    [
        ("fcfs", list("ABCDE"), 15.4, 0.364, 2.75, 2.2),
        ("spt", list("BDACE"), 13.0, 0.431, 2.32, 1.8),
        ("edd", list("BADCE"), 13.6, 0.412, 2.43, 1.2),
        ("lpt", list("ECADB"), 20.6, 0.272, 3.68, 9.6),
    ],
)
def test_heizer_sequencing(rule, order, act, util, jobs, late):
    s = sequence(HJ, rule)
    assert s.order == order
    assert s.average_completion_time == pytest.approx(act)
    assert s.utilisation == pytest.approx(util, abs=5e-4)
    assert s.average_jobs_in_system == pytest.approx(jobs, abs=5e-3)
    assert s.average_tardiness == pytest.approx(late)


def test_course_sequencing_example():
    k = {"A": (20, 30), "B": (30, 50), "C": (10, 25), "D": (16, 80), "E": (18, 60)}
    f = sequence(k, "fcfs")
    assert f.average_completion_time == 60
    assert f.average_tardiness == pytest.approx(13.8)


def test_cr_slack_and_moore():
    jobs = [Job("a", 4, 6), Job("b", 2, 5), Job("c", 6, 20), Job("d", 3, 8)]
    assert sequence(jobs, "cr").order == ["a", "b", "d", "c"]  # 1.5, 2.5, 2.67, 3.33
    assert sequence(jobs, "slack").order == ["a", "b", "d", "c"]
    m = moore_hodgson([Job(1, 4, 5), Job(2, 3, 6), Job(3, 2, 7), Job(4, 5, 8)])
    best = min(
        sum(1 for c, d in zip(*_completion(p), strict=True) if c > d)
        for p in itertools.permutations([(4, 5), (3, 6), (2, 7), (5, 8)])
    )
    assert m.late_jobs == best


def _completion(perm):
    t, c, d = 0, [], []
    for p, due in perm:
        t += p
        c.append(t)
        d.append(due)
    return c, d


def test_johnson_examples():
    order, ms = johnson({"J1": (10, 8), "J2": (8, 10), "J3": (12, 12), "J4": (15, 9),
                         "J5": (8, 16)})
    assert ms == 63
    assert order == ["J2", "J5", "J3", "J4", "J1"]
    order2, _ = johnson({"J1": (9, 7), "J2": (5, 4), "J3": (10, 9), "J4": (1, 5), "J5": (3, 2)})
    assert order2 == ["J4", "J3", "J1", "J2", "J5"]


def test_johnson_is_optimal_and_three_machine():
    t = {"a": (3, 6), "b": (7, 2), "c": (4, 4), "d": (5, 8), "e": (6, 1)}
    _, ms = johnson(t)
    assert ms == min(flow_shop_makespan(t, p)[0] for p in itertools.permutations(t))
    t3 = {"a": (8, 2, 6), "b": (7, 3, 5), "c": (9, 1, 8), "d": (6, 2, 7)}
    order, ms3, optimal = johnson_three(t3)
    assert optimal
    assert ms3 == min(flow_shop_makespan(t3, p)[0] for p in itertools.permutations(t3))


def test_aggregate_planning():
    demand = [900, 700, 800, 1200]
    c = AggregateCosts(regular_cost=10, hiring_cost=300, layoff_cost=200, holding_cost=2,
                       backorder_cost=5, units_per_worker=100)
    lvl = level_plan(demand, c)
    assert lvl.workforce == [9, 9, 9, 9]
    assert lvl.inventory == [0, 200, 300, 0]
    assert lvl.costs["holding"] == 2 * 500
    assert lvl.total_cost == 10 * 3600 + 1000
    ch = chase_plan(demand, c, initial_workforce=9)
    assert ch.workforce == [9, 7, 8, 12]
    assert ch.costs["hiring"] == 300 * (1 + 4) and ch.costs["layoffs"] == 200 * 2
    p = evaluate_plan(demand, [800] * 4, c, overtime=[0, 0, 0, 0], subcontract=[0, 0, 0, 0])
    assert p.inventory == [-100, 0, 0, -400]
    assert p.costs["backorders"] == 5 * 500
    assert "Total" in p.table()
