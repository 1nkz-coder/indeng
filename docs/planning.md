# Production planning

## Lot sizing

```python
from indeng.planning import compare_methods, part_period_balancing, wagner_whitin

req = [0, 30, 40, 0, 10, 40, 30, 0, 30, 55]
for plan in compare_methods(req, setup_cost=100, holding_cost=1):
    print(plan.method, plan.total_cost)
print(wagner_whitin(req, 100, 1).table())
```

Holding cost is charged on ending inventory by default. Pass `holding="average"` to charge it on average inventory, as some courses do.

## MRP

```python
from indeng.planning import Item, mrp

items = [
    Item("Table", lead_time=1, components={"Leg": 4, "Top": 1}),
    Item("Leg", lead_time=2, on_hand=40, lot_rule=("MULT", 50)),
    Item("Top", lead_time=1, scheduled_receipts={2: 5}),
]
records = mrp(items, {"Table": [0, 0, 10, 0, 15, 0, 20]})
print(records["Leg"].table())
```

Lot rules: `"L4L"`, `("FOQ", q)`, `("MULT", m)`, `("MIN", m)`, `("POQ", periods)`.

## Sequencing

```python
from indeng.planning import sequence, moore_hodgson, johnson

jobs = {"A": (6, 8), "B": (2, 6), "C": (8, 18), "D": (3, 15), "E": (9, 23)}
for rule in ("fcfs", "spt", "edd", "lpt", "cr", "slack"):
    s = sequence(jobs, rule)
    print(rule, s.order, s.summary())
moore_hodgson(jobs).late_jobs
johnson({"J1": (10, 8), "J2": (8, 10), "J3": (12, 12), "J4": (15, 9), "J5": (8, 16)})
```

## Aggregate planning

```python
from indeng.planning import AggregateCosts, level_plan, chase_plan

c = AggregateCosts(regular_cost=10, hiring_cost=300, layoff_cost=200, holding_cost=2,
                   backorder_cost=5, units_per_worker=100)
print(level_plan([900, 700, 800, 1200], c).table())
print(chase_plan([900, 700, 800, 1200], c, initial_workforce=9).table())
```
