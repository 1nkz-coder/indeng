"""Worker-machine relationships, incentive plans and method study.

Published sources
-----------------
[T]  Tutorial example: CNC cluster, machining 2.75 min, load/unload 25 s,
     walk 20 s, n' = 4.22, so 4 machines (Scribd, "Week 4 tutorial").
[B]  Synchronous servicing calculator example: l = 2, m = 15, w = 0.5 min,
     n' = 6.8, so 6 machines (Industrial-Engineer-Calculators).
[A]  Rowan scheme: $6 per hour, 60 min allowed, 40 min taken; bonus $1.33
     and pay $5.33 (OpenTuition ACCA forum, tutor's answer).
"""

import pytest

from indeng.workstudy import (
    FlowProcessChart,
    assign_machines,
    best_assignment,
    day_work,
    halsey,
    ideal_machines,
    piece_rate,
    rowan,
    seconds_to_tmu,
    standard_hour_plan,
    taylor_differential,
    tmu_to_hours,
    tmu_to_minutes,
    tmu_to_seconds,
)


def test_tutorial_machine_cluster():
    n = ideal_machines(25 / 60, 2.75, 20 / 60)
    assert n == pytest.approx(4.22, abs=0.005)
    a = assign_machines(25 / 60, 2.75, 20 / 60, 4)
    assert a.machine_idle == pytest.approx(0.0)
    assert a.operator_idle > 0
    assert a.cycle_time == pytest.approx(25 / 60 + 2.75)


def test_calculator_example():
    assert ideal_machines(2, 15, 0.5) == pytest.approx(6.8)


def test_machine_overload_and_cost():
    # n above n': operator-bound cycle n (l + w)
    a = assign_machines(1.0, 4.0, 0.5, 4)
    assert a.cycle_time == pytest.approx(6.0)
    assert a.operator_idle == pytest.approx(0.0)
    assert a.machine_idle == pytest.approx(1.0)
    b = assign_machines(1.0, 4.0, 0.5, 3, operator_rate=12, machine_rate=30)
    assert b.cost_per_unit == pytest.approx((12 + 3 * 30) * (5.0 / 60) / 3)
    best = best_assignment(1.0, 4.0, 0.5, 12, 30)
    assert best.n in (3, 4)
    other = assign_machines(1.0, 4.0, 0.5, 7 - best.n, 12, 30)
    assert best.cost_per_unit <= other.cost_per_unit


def test_rowan_published_example():
    e = rowan(standard=1.0, actual=40 / 60, rate=6.0)
    assert e.basic == pytest.approx(4.0)
    assert e.bonus == pytest.approx(1.33, abs=0.005)
    assert e.total == pytest.approx(5.33, abs=0.005)


def test_rowan_bonus_never_exceeds_basic():
    for actual in (0.1, 0.3, 0.5, 0.9):
        e = rowan(1.0, actual, 10)
        assert e.bonus <= e.basic + 1e-12
    # maximum bonus at half the standard time
    assert rowan(1, 0.5, 10).bonus == pytest.approx(2.5)


def test_halsey_and_standard_hour():
    assert halsey(10, 8, 5).bonus == pytest.approx(5.0)       # 50 % of 2 h at 5/h
    assert halsey(10, 8, 5, share=1 / 3).bonus == pytest.approx(10 / 3)
    assert standard_hour_plan(10, 8, 5).total == pytest.approx(50)
    # no time saved: day rate guaranteed, no bonus
    for plan in (halsey, rowan, standard_hour_plan):
        e = plan(8, 10, 5)
        assert e.bonus == 0 and e.total == pytest.approx(day_work(10, 5).total)


def test_piece_rates():
    assert piece_rate(120, 0.5, 8).total == 60
    g = piece_rate(80, 0.5, 8, guaranteed_rate=6)
    assert g.total == 48 and g.bonus == 0
    g2 = piece_rate(120, 0.5, 8, guaranteed_rate=6)
    assert g2.total == 60 and g2.bonus == pytest.approx(12)
    assert taylor_differential(100, 100, 0.4, 0.6, 8).total == pytest.approx(60)
    assert taylor_differential(99, 100, 0.4, 0.6, 8).total == pytest.approx(39.6)


def test_tmu_conversions():
    assert tmu_to_hours(100_000) == pytest.approx(1.0)
    assert tmu_to_seconds(1) == pytest.approx(0.036)
    assert tmu_to_minutes(1) == pytest.approx(0.0006)
    assert seconds_to_tmu(1) == pytest.approx(27.78, abs=0.005)


def test_flow_process_chart():
    present = FlowProcessChart("Present")
    present.add("Unload", "operation", 5)
    present.add("Move to store", "transport", 3, 40)
    present.add("Wait", "delay", 20)
    present.add("Inspect", "inspection", 4)
    present.add("Store", "storage", 0)
    proposed = FlowProcessChart("Proposed")
    proposed.add("Unload", "operation", 5)
    proposed.add("Inspect at dock", "inspection", 4)
    proposed.add("Move to line", "transport", 2, 15)
    assert present.counts() == {
        "operation": 1, "transport": 1, "inspection": 1, "delay": 1, "storage": 1
    }
    assert present.total_time == 32 and present.total_distance == 40
    assert present.value_added_ratio == pytest.approx(5 / 32)
    cmp = present.compare(proposed)
    assert cmp["time"] == (32, 11, 21)
    assert cmp["distance"] == (40, 15, 25)
    assert cmp["delay"] == (1, 0, 1)
    assert "Total time" in present.table()
    with pytest.raises(ValueError):
        present.add("Think", "pondering")
