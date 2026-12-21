# Work study

```python
from indeng import workstudy as ws
```

## Time study

Convert continuous watch readings, rate the operator, add allowances and get the standard time.

```python
times = ws.elemental_times_from_continuous([0.12, 0.33, 0.81, 0.93, 1.15])

rating = ws.westinghouse_factor(skill="C1", effort="C2", conditions="D", consistency="C")
allow = ws.ilo_allowance(standing=True, weight_kg=9, light="well_below")
print(allow.table())

nt = ws.normal_time(ws.observed_time([0.21, 0.20, 0.22, 0.21]), rating)
st = ws.standard_time(nt, allow.fraction, basis="job")
```

Two allowance conventions exist. `basis="job"` gives ST = NT(1 + A), with A a fraction of the working time. `basis="workday"` gives ST = NT / (1 − A), with A a fraction of the whole shift. `allowance_fraction(minutes, shift, basis)` converts minutes of allowance per shift into the matching fraction, and the two routes give the same standard time.

How many cycles to time:

```python
pilot = [0.41, 0.45, 0.39, 0.44, 0.47, 0.42, 0.40, 0.46]
ws.required_observations(pilot, accuracy=0.05, confidence=0.95)          # z, +/-5 % of the mean
ws.required_observations(pilot, accuracy=0.05, method="t")               # Student t, iterated
ws.classic_required_observations(pilot)                                  # the "40" formula
```

For a whole study, use `TimeStudy` with a list of `Element`s. Machine-controlled elements are never rated, and irregular elements take a `frequency` (1/25 for once every 25 cycles).

## Work sampling

```python
study = ws.WorkSampling({"working": 240, "idle": 60})
study.proportion("idle")                  # 0.20
study.interval("idle")                    # 95 % interval
study.additional_needed("idle", 0.02)     # 1237 more for +/-2 points

ws.sample_size(0.2, 0.05, relative=True)  # +/-5 % of p instead of +/-5 points
ws.random_schedule(0, 480, 40, seed=1, min_gap=5)
```

## Learning curves

```python
ws.unit_time(100, 3, 0.8)                               # 70.2 h for the third unit
ws.total_time(125_000, 4, 0.85)                         # hours for the first four units
ws.average_time(1000, 40, 0.8)                          # cumulative average
ws.total_time(50, 20, 0.82, model="cumulative_average")  # Wright's model
ws.fit_learning_curve(units, hours)                     # (T1, rate) from data
```

The default `model="unit"` (Crawford) matches the coefficient tables in most operations management textbooks. Wright's cumulative-average model is available with `model="cumulative_average"`.

## One operator, several machines

```python
ws.ideal_machines(l=25/60, m=2.75, w=20/60)              # 4.22
a = ws.assign_machines(25/60, 2.75, 20/60, n=4, operator_rate=12, machine_rate=30)
a.cycle_time, a.operator_idle, a.machine_idle, a.cost_per_unit
ws.best_assignment(25/60, 2.75, 20/60, operator_rate=12, machine_rate=30)
```

## Incentive plans

```python
ws.halsey(standard=10, actual=8, rate=5)    # bonus = 50 % of time saved
ws.rowan(standard=1, actual=40/60, rate=6)  # bonus 1.33, pay 5.33
ws.standard_hour_plan(10, 8, 5)
```

## Flow process charts

```python
chart = ws.FlowProcessChart("Receive castings")
chart.add("Unload from truck", "operation", time=5)
chart.add("Move to inspection", "transport", time=2, distance=30)
chart.add("Inspect", "inspection", time=4)
print(chart.table())
```
