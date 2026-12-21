"""Work sampling and learning curves.

Published sources
-----------------
[S]  Stevenson, Operations Management, ch. 7 problems and solutions (OM7).
[F]  Sample size table at 95 % confidence, absolute error (fabrico.io,
     "Work sampling"), based on the NIST/SEMATECH proportion interval.
[H]  Heizer & Render, Operations Management, Module E (learning curves):
     third unit at 80 % from 100 h, coefficients for 85 %, the tugboat examples.
[C]  Chase/Jacobs, learning curves supplement, Exhibit 4A.1 (80 %, 100,000 h).
[K]  Krajewski, Operations Management, Supplement I: 38th unit and
     cumulative average factors (Table I.1).
[L]  Learning-curve review (85 % table: unit 12 coefficient 0.5584, total
     8.244; 80 %: total for 8 units 5.346).
"""

import math

import numpy as np
import pytest

from indeng.workstudy import (
    WorkSampling,
    additional_observations,
    average_time,
    confidence_interval,
    control_limits,
    first_unit_time,
    fit_learning_curve,
    learning_exponent,
    learning_rate_from_points,
    random_schedule,
    sample_size,
    standard_error,
    standard_time_from_sampling,
    total_coefficient,
    total_time,
    unit_coefficient,
    unit_time,
    units_to_reach,
)

# --- Work sampling -------------------------------------------------------------------


def test_stevenson_work_sampling():
    # Problem 1: 60 idle in 300 observations; +/- 2 points needs 1,237 more
    ws = WorkSampling({"idle": 60, "working": 240})
    assert ws.proportion("idle") == pytest.approx(0.20)
    assert ws.additional_needed("idle", 0.02) == 1237
    assert additional_observations(0.2, 300, 0.02) == 1237


@pytest.mark.parametrize(
    "p, e, n",
    [
        (0.10, 0.05, 139), (0.10, 0.03, 385), (0.10, 0.02, 865),
        (0.20, 0.05, 246), (0.20, 0.03, 683), (0.20, 0.02, 1537),
        (0.30, 0.05, 323), (0.30, 0.03, 897), (0.30, 0.02, 2017),
        (0.50, 0.05, 385), (0.50, 0.03, 1068), (0.50, 0.02, 2401),
    ],
)
def test_published_sample_size_table(p, e, n):
    assert sample_size(p, e, 0.95) == n


def test_relative_accuracy_formula():
    # n = z^2 (1 - p) / (s^2 p): p = 0.25, +/- 5 % of p at 95 %
    z2 = 1.959964**2
    assert sample_size(0.25, 0.05, relative=True) == math.ceil(z2 * 0.75 / (0.0025 * 0.25))
    # equals the absolute formula with e = s p
    assert sample_size(0.25, 0.05, relative=True) == sample_size(0.25, 0.05 * 0.25)


def test_interval_and_control_limits():
    se = standard_error(0.2, 300)
    assert se == pytest.approx(math.sqrt(0.16 / 300))
    lo, hi = confidence_interval(0.2, 300)
    assert hi - 0.2 == pytest.approx(1.959964 * se, rel=1e-6)
    lcl, ucl = control_limits(0.2, 50)
    assert ucl == pytest.approx(0.2 + 3 * math.sqrt(0.16 / 50))
    assert lcl == pytest.approx(max(0.0, 0.2 - 3 * math.sqrt(0.16 / 50)))


def test_standard_time_from_sampling():
    # 480 min, working 85 % of the time, rating 1.1, 200 pieces, 15 % allowance
    st = standard_time_from_sampling(480, 0.85, 200, rating=1.1, allowance=0.15)
    assert st == pytest.approx(480 * 0.85 * 1.1 / 200 * 1.15)


def test_random_schedule():
    t = random_schedule(0, 480, 40, seed=3, min_gap=5)
    assert len(t) == 40 and t[0] >= 0 and t[-1] <= 480
    assert np.all(np.diff(t) >= 5 - 1e-9)
    assert np.allclose(t, random_schedule(0, 480, 40, seed=3, min_gap=5))


# --- Learning curves ---------------------------------------------------------------


def test_exponents():
    assert learning_exponent(0.8) == pytest.approx(-0.322, abs=5e-4)
    assert learning_exponent(0.85) == pytest.approx(-0.234, abs=5e-4)
    assert learning_exponent(0.9) == pytest.approx(-0.152, abs=5e-4)
    assert learning_exponent(0.75) == pytest.approx(-0.415, abs=5e-4)


def test_heizer_third_unit():
    # [H] T3 = 100 h x 3^-0.322 = 70.2 h
    assert unit_time(100, 3, 0.8) == pytest.approx(70.2, abs=0.05)


def test_heizer_coefficients_and_tugboats():
    # [H] 85 %: unit 4 coefficient 0.723, total for 4 units 3.345
    # exact value 0.85**2 = 0.7225, which the table rounds half-up to 0.723
    assert unit_coefficient(4, 0.85) == pytest.approx(0.7225)
    assert round(unit_coefficient(4, 0.85) + 1e-12, 3) == 0.723
    assert total_coefficient(4, 0.85) == pytest.approx(3.345, abs=5e-4)
    # 125,000 h first boat: 418,125 h for all four with the rounded table value
    assert total_time(125_000, 4, 0.85) == pytest.approx(418_125, rel=2e-4)
    # third boat took 100,000 h: first boat 129,366 h (table value 0.773)
    assert first_unit_time(100_000, 3, 0.85) == pytest.approx(129_366, rel=2e-4)


def test_chase_exhibit():
    # [C] 80 %, 100,000 h: unit 2 80,000; cumulative for 4 units 314,210, average 78,553
    assert unit_time(100_000, 2, 0.8) == pytest.approx(80_000)
    assert total_time(100_000, 4, 0.8) == pytest.approx(314_210, abs=1)
    assert average_time(100_000, 4, 0.8) == pytest.approx(78_553, abs=1)


def test_krajewski():
    # [K] 38th unit at 80 % from 1,000 h: 310 h
    assert unit_time(1000, 38, 0.8) == pytest.approx(310, abs=0.5)
    # cumulative average factors: 3 units 0.83403, 10 units 0.63154, 40 units 0.42984
    assert average_time(1, 3, 0.8) == pytest.approx(0.83403, abs=1e-5)
    assert average_time(1, 10, 0.8) == pytest.approx(0.63154, abs=1e-5)
    assert average_time(1, 40, 0.8) == pytest.approx(0.42984, abs=1e-5)


def test_review_table_values():
    # [L] 85 %: unit 12 coefficient 0.5584, total 8.244; 80 %: total for 8 units 5.346
    assert unit_coefficient(12, 0.85) == pytest.approx(0.5584, abs=5e-5)
    assert total_coefficient(12, 0.85) == pytest.approx(8.244, abs=5e-4)
    assert total_coefficient(8, 0.8) == pytest.approx(5.346, abs=5e-4)


def test_wright_model_is_self_consistent():
    first, r = 50.0, 0.82
    total = total_time(first, 20, r, model="cumulative_average")
    units = sum(unit_time(first, k, r, model="cumulative_average") for k in range(1, 21))
    assert units == pytest.approx(total)
    assert average_time(first, 20, r, "cumulative_average") == pytest.approx(
        first * 20 ** learning_exponent(r)
    )


def test_doubling_property():
    for n in (1, 3, 7, 50):
        assert unit_time(10, 2 * n, 0.8) == pytest.approx(0.8 * unit_time(10, n, 0.8))


def test_rate_from_points_and_fit():
    assert learning_rate_from_points(1, 100, 3, unit_time(100, 3, 0.85)) == pytest.approx(0.85)
    n = np.arange(1, 30)
    t = np.array([unit_time(40, k, 0.78) for k in n])
    t1, r = fit_learning_curve(n, t)
    assert t1 == pytest.approx(40) and r == pytest.approx(0.78)


def test_units_to_reach():
    n = units_to_reach(50, 100, 0.8)
    assert unit_time(100, n, 0.8) <= 50 < unit_time(100, n - 1, 0.8)
    assert units_to_reach(200, 100, 0.8) == 1
    m = units_to_reach(50, 100, 0.8, model="cumulative_average")
    assert unit_time(100, m, 0.8, "cumulative_average") <= 50
    assert unit_time(100, m - 1, 0.8, "cumulative_average") > 50


def test_bad_rate():
    with pytest.raises(ValueError):
        unit_time(10, 2, 80)
