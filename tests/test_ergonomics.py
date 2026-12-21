"""NIOSH lifting equation, RULA and REBA.

[N1] NIOSH Applications Manual (1994/2021) example 1, loading punch press
     stock: 44 lb, H 23 in, V 15 in (origin) and 63 in (destination),
     D 48 in, A 0, F < 0.2/min, < 1 h, fair coupling. Worked on the
     Ergonomics Center single-task worksheet: origin RWL 16.03 lb, LI 2.74.
     Manual multipliers: VM .89 / .75, DM .86, CM .95 / 1.00.
[N2] Example 2, loading supply rolls: 35 lb, D 17 in, poor coupling;
     origin H 15, V 27 (HM .67, VM .98, DM .93, RWL 28.0 with the manual's
     rounded multipliers, LI 1.3); destination H 20, V 10 (HM .50, VM .85,
     RWL 18.1, LI 1.9).
[R]  Ergo Plus RULA worked example: upper arm 4, lower arm 2, wrist 4,
     twist 1 -> Table A 5; +2 force -> 7; neck 3, trunk 2, legs 1 -> Table B
     3; +2 force -> 5; RULA score 7.
[E]  Ergo Plus REBA worked example: neck 1, trunk 3, legs 1 -> Table A 2;
     load 1 -> 3; upper arm 6, lower arm 2, wrist 3 -> Table B 9; coupling 1
     -> 10; Table C 8; activity 1 -> REBA 9 (high).
     Other published Table A/B look-ups: trunk 5, neck 2, legs 2 -> 7;
     upper arm 3, lower arm 2, wrist 2 -> 5 (The Lean Suite); trunk 3,
     neck 2, legs 2 -> 5 (vivelab).
"""

import pytest

from indeng.ergonomics import (
    composite_lifting_index,
    coupling_multiplier,
    frequency_multiplier,
    load_score,
    lower_arm_score,
    neck_score,
    niosh_lift,
    reba,
    reba_legs_score,
    reba_neck_score,
    reba_risk_level,
    reba_trunk_score,
    reba_upper_arm_score,
    reba_wrist_score,
    risk_category,
    rula,
    rula_action_level,
    trunk_score,
    upper_arm_score,
    wrist_score,
)
from indeng.ergonomics.reba import REBA_TABLE_A, REBA_TABLE_B
from indeng.ergonomics.rula import RULA_TABLE_A


def test_niosh_example1_origin():
    r = niosh_lift(44, h=23, v=15, d=48, frequency=0.2, coupling="fair", units="us")
    m = r.multipliers()
    assert m["VM"] == pytest.approx(0.89, abs=0.005)
    assert m["DM"] == pytest.approx(0.86, abs=0.005)
    assert m["CM"] == 0.95 and m["FM"] == 1.0 and m["AM"] == 1.0
    assert r.rwl == pytest.approx(16.03, abs=0.005)
    assert r.li == pytest.approx(2.74, abs=0.01)
    assert risk_category(r.li) == "increased risk"


def test_niosh_example1_destination_multipliers():
    r = niosh_lift(44, h=23, v=63, d=48, coupling="fair", units="us", v_for_fm=15)
    assert r.vm == pytest.approx(0.75, abs=0.005)
    assert r.cm == 1.0  # fair coupling at V >= 30 in
    assert r.li > 3 and risk_category(r.li) == "high risk"


def test_niosh_example2():
    o = niosh_lift(35, h=15, v=27, d=17, coupling="poor", units="us")
    assert (o.hm, o.vm, o.dm) == pytest.approx((0.67, 0.98, 0.93), abs=0.005)
    rounded = niosh_lift(35, h=15, v=27, d=17, coupling="poor", units="us",
                         round_multipliers=True)
    assert rounded.rwl == pytest.approx(28.0, abs=0.05)
    assert o.li == pytest.approx(1.3, abs=0.05)
    d = niosh_lift(35, h=20, v=10, d=17, coupling="poor", units="us")
    assert (d.hm, d.vm) == pytest.approx((0.50, 0.85))
    assert d.rwl == pytest.approx(18.1, abs=0.05)
    assert d.li == pytest.approx(1.9, abs=0.05)


def test_niosh_metric_ideal_lift():
    r = niosh_lift(23, h=25, v=75, d=25)
    assert r.rwl == pytest.approx(23)
    assert r.li == pytest.approx(1.0)
    assert niosh_lift(10, h=70, v=75, d=25).rwl == 0  # H beyond 63 cm
    # metric and US forms agree for the same geometry (within unit rounding)
    m = niosh_lift(10, 40, 50, 60, 30, units="metric")
    u = niosh_lift(10, 40 / 2.54, 50 / 2.54, 60 / 2.54, 30, units="us")
    assert m.hm * m.vm * m.dm == pytest.approx(u.hm * u.vm * u.dm, rel=0.02)


def test_frequency_table():
    assert frequency_multiplier(0.1) == 1.0
    assert frequency_multiplier(1, "short") == 0.94
    assert frequency_multiplier(5, "long") == 0.35
    assert frequency_multiplier(9, "long", v=30) == 0.0
    assert frequency_multiplier(9, "long", v=80) == 0.15
    assert frequency_multiplier(12, "moderate", v=80) == 0.21
    assert frequency_multiplier(14, "short", v=80) == 0.31
    assert frequency_multiplier(16) == 0.0
    assert frequency_multiplier(1.5, "short") == pytest.approx((0.94 + 0.91) / 2)
    assert frequency_multiplier(3, 1.5) == 0.79
    assert coupling_multiplier("fair", 50) == 0.95


def test_composite_li_single_task_and_monotone():
    t = niosh_lift(15, 30, 60, 40, frequency=2)
    assert composite_lifting_index([t], [2]) == pytest.approx(t.li)
    t2 = niosh_lift(8, 35, 80, 30, frequency=1)
    cli = composite_lifting_index([t, t2], [2, 1], v_for_fm=[60, 80])
    assert cli > max(t.li, t2.li)


def test_rula_published_example():
    r = rula(4, 2, 4, 1, neck=3, trunk=2, legs=1, muscle_use_a=0, force_a=2)
    assert (r.table_a, r.score_c, r.table_b, r.score_d, r.score) == (5, 7, 3, 5, 7)
    assert r.action_level == 4


def test_rula_other_lookups_and_angle_rules():
    assert RULA_TABLE_A[3][1][2 * 2 + 0] == 4  # upper arm 4, lower arm 2, wrist 3, twist 1
    assert upper_arm_score(50, abducted=True) == 4
    assert lower_arm_score(50) == 2
    assert wrist_score(20, deviated=True) == 4
    assert neck_score(15, side_bent=True) == 3
    assert trunk_score(15) == 2
    assert rula(1, 1, 1, 1, 1, 1, 1).score == 1
    assert rula_action_level(3) == 2 and rula_action_level(6) == 3


def test_reba_published_example():
    r = reba(neck=1, trunk=3, legs=1, upper_arm=6, lower_arm=2, wrist=3,
             load=1, coupling=1, activity=1)
    assert (r.table_a, r.score_a, r.table_b, r.score_b, r.table_c, r.score) == (2, 3, 9, 10, 8, 9)
    assert r.risk == "high"


def test_reba_other_published_lookups():
    assert REBA_TABLE_A[5 - 1][4 * (2 - 1) + (2 - 1)] == 7
    assert REBA_TABLE_B[3 - 1][3 * (2 - 1) + (2 - 1)] == 5
    assert REBA_TABLE_A[3 - 1][4 * (2 - 1) + (2 - 1)] == 5


def test_reba_angle_rules_and_levels():
    assert reba_neck_score(10) == 1 and reba_neck_score(25, True) == 3
    assert reba_trunk_score(0) == 1 and reba_trunk_score(15, True) == 3
    assert reba_trunk_score(70) == 4
    assert reba_legs_score(True, 45) == 2 and reba_legs_score(False, 70) == 4
    assert reba_upper_arm_score(100, True, True) == 6
    assert reba_wrist_score(20, True) == 3
    assert load_score(12, shock=True) == 3
    assert [reba_risk_level(s) for s in (1, 3, 7, 10, 11)] == [
        "negligible", "low", "medium", "high", "very high"
    ]
    with pytest.raises(ValueError):
        reba(4, 1, 1, 1, 1, 1)
