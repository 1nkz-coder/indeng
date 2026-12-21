"""Time study, rating and allowances.

Published sources
-----------------
[S]  Stevenson, Operations Management, ch. 7 problems and solutions
     (McGraw-Hill Online Learning Center, OM7).
[W]  Westinghouse levelling table and worked example (managers-net.com,
     "Levelling"), same table as Freivalds & Niebel.
[ILO] ILO recommended allowances as reproduced in Freivalds & Niebel and
     Stevenson.
"""

import math

import numpy as np
import pytest

from indeng.workstudy import (
    Element,
    TimeStudy,
    allowance_fraction,
    classic_required_observations,
    elemental_times_from_continuous,
    ilo_allowance,
    interval_from_stats,
    mean_confidence_interval,
    normal_time,
    observations_from_stats,
    observed_time,
    required_observations,
    standard_time,
    synthetic_rating,
    weight_lifted_allowance,
    westinghouse_factor,
)

# --- Stevenson [S] --------------------------------------------------------------


def test_stevenson_normal_and_standard_time_job_basis():
    # Problem 3: OT 8.82 min, rating 125 %, 90 min of allowances in a 480 min shift
    nt = normal_time(8.82, 1.25)
    assert nt == pytest.approx(11.025)
    a = allowance_fraction(90, 480, basis="job")
    assert a == pytest.approx(0.2308, abs=5e-5)
    assert standard_time(nt, a, basis="job") == pytest.approx(13.57, abs=0.005)


def test_stevenson_standard_time_workday_basis():
    # Problem 5: same data, allowance as 18.75 % of working time
    a = allowance_fraction(90, 480, basis="workday")
    assert a == pytest.approx(0.1875)
    assert standard_time(11.025, a, basis="workday") == pytest.approx(13.57, abs=0.005)


def test_both_bases_agree_for_the_same_shift():
    nt = 7.3
    st_job = standard_time(nt, allowance_fraction(60, 480, "job"), "job")
    st_day = standard_time(nt, allowance_fraction(60, 480, "workday"), "workday")
    assert st_job == pytest.approx(st_day)


def test_stevenson_number_of_observations():
    # Problem 2: 16 readings, s = 0.7277 min, want +/- 9 s (0.15 min) at 95 %:
    # 75 more measurements, i.e. 91 in total
    n = observations_from_stats(0.7277, 0.15, 0.95)
    assert n == 91
    assert n - 16 == 75


def test_stevenson_confidence_interval():
    # Problem 6: 95 % interval for the mean is 8.46 to 9.18 min
    lo, hi = interval_from_stats(8.82, 0.7277, 16, 0.95, method="z")
    assert lo == pytest.approx(8.46, abs=0.005)
    assert hi == pytest.approx(9.18, abs=0.005)


# --- Rating [W] ----------------------------------------------------------------


def test_westinghouse_worked_example():
    f = westinghouse_factor("B1", "B1", "D", "A")
    assert f == pytest.approx(1.25)
    assert normal_time(0.50, f) == pytest.approx(0.625)


def test_westinghouse_extremes_and_average():
    assert westinghouse_factor() == 1.0
    assert westinghouse_factor("A1", "A1", "A", "A") == pytest.approx(1 + 0.15 + 0.13 + 0.06 + 0.04)
    assert westinghouse_factor("F2", "F2", "F", "F") == pytest.approx(1 - 0.22 - 0.17 - 0.07 - 0.04)
    with pytest.raises(ValueError):
        westinghouse_factor("G1")


def test_synthetic_rating():
    assert synthetic_rating(0.096, 0.08) == pytest.approx(1.2)


# --- ILO allowances --------------------------------------------------------------


def test_ilo_weight_table_rows():
    expected = {
        5: 0, 10: 1, 15: 2, 20: 3, 25: 4, 30: 5, 35: 7, 40: 9, 45: 11, 50: 13, 60: 17, 70: 22
    }
    for lb, pct in expected.items():
        assert weight_lifted_allowance(lb) == pct


def test_ilo_weight_between_rows():
    assert weight_lifted_allowance(12) == 2  # rounded up to the 15 lb row
    assert weight_lifted_allowance(12, rounding="interpolate") == pytest.approx(1.4)
    assert weight_lifted_allowance(weight_kg=9.0718474) == pytest.approx(3)  # 20 lb
    with pytest.raises(ValueError):
        weight_lifted_allowance(80)


def test_ilo_combination_from_textbook_problem():
    # Stevenson/Niebel-style problem: lifting 45 lb, standing, slightly awkward,
    # very inadequate light, intermittent very loud noise.
    # Table: 5 + 4 + 2 + 0 + 11 + 5 + 5 = 32 %
    a = ilo_allowance(
        standing=True,
        position="slightly awkward",
        weight_lb=45,
        light="very inadequate",
        noise="intermittent very loud",
    )
    assert a.total == pytest.approx(32)
    assert a.fraction == pytest.approx(0.32)


def test_ilo_constant_only_and_every_level():
    assert ilo_allowance().total == 9
    assert ilo_allowance(include_constant=False).total == 0
    a = ilo_allowance(
        position="very_awkward", atmosphere=10, attention="very_fine",
        mental_strain="very_complex", monotony="high", tediousness="very_tedious",
        include_constant=False,
    )
    assert a.total == 7 + 10 + 5 + 8 + 4 + 5
    with pytest.raises(ValueError):
        ilo_allowance(light="dark")


# --- Mechanics of a study ----------------------------------------------------------


def test_continuous_readings():
    t = elemental_times_from_continuous([0.12, 0.33, 0.81, 0.93, 1.15])
    assert np.allclose(t, [0.12, 0.21, 0.48, 0.12, 0.22])
    with pytest.raises(ValueError):
        elemental_times_from_continuous([0.5, 0.4])


def test_time_study_class_matches_hand_calculation():
    study = TimeStudy(
        elements=[
            Element("Pick", [0.10, 0.12, 0.11], rating=1.1),
            Element("Cut", [0.50, 0.50, 0.51], machine=True, rating=0.8),  # rating ignored
            Element("Change tool", [2.0], rating=1.0, frequency=0.05),
        ],
        allowance=0.15,
    )
    r = study.compute()
    nt = 0.11 * 1.1 + (1.51 / 3) + 2.0 * 0.05
    assert r.normal_time == pytest.approx(nt)
    assert r.standard_time == pytest.approx(nt * 1.15)
    assert r.output_per_hour() == pytest.approx(60 / (nt * 1.15))
    assert "Total" in r.table()


def test_rating_given_as_percent_is_rejected():
    with pytest.raises(ValueError, match="percentage"):
        normal_time(1.0, 125)


def test_required_observations_relative_and_absolute_agree():
    rng = np.random.default_rng(1)
    x = rng.normal(2.0, 0.2, 20)
    m, s = x.mean(), x.std(ddof=1)
    n_rel = required_observations(x, 0.05, 0.95, relative=True)
    n_abs = required_observations(x, 0.05 * m, 0.95, relative=False)
    assert n_rel == n_abs == math.ceil((1.959964 * s / (0.05 * m)) ** 2 - 1e-9)


def test_t_method_needs_at_least_as_many_as_z():
    x = [0.41, 0.45, 0.39, 0.44, 0.47, 0.42, 0.40, 0.46]
    nz = required_observations(x, 0.05, method="z")
    nt = required_observations(x, 0.05, method="t")
    assert nt >= nz


def test_classic_formula_uses_population_sd():
    x = np.array([0.41, 0.45, 0.39, 0.44, 0.47, 0.42, 0.40, 0.46])
    n = classic_required_observations(x)  # z = 2, k = 0.05, the "40" formula
    expected = (40 * math.sqrt(len(x) * (x**2).sum() - x.sum() ** 2) / x.sum()) ** 2
    assert n == math.ceil(expected)
    # same as (z * sigma_pop / (k * mean))^2
    assert expected == pytest.approx((2 * x.std(ddof=0) / (0.05 * x.mean())) ** 2)


def test_t_interval_is_wider_than_z():
    x = [8.1, 9.0, 8.7, 9.4, 8.8, 9.1]
    zl, zh = mean_confidence_interval(x, method="z")
    tl, th = mean_confidence_interval(x, method="t")
    assert tl < zl < zh < th


def test_observed_time_median():
    assert observed_time([1, 2, 10], "median") == 2
    assert observed_time([1, 2, 3]) == 2
