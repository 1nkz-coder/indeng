"""Aggregate production planning: cost of a plan, level and chase strategies.

A plan gives, for each period, regular production, overtime production,
subcontracted units and the workforce. Inventory carries forward; negative
inventory is a backorder. Costs:

* regular time: ``regular_cost`` per unit made in regular time
* overtime: ``overtime_cost`` per unit
* subcontracting: ``subcontract_cost`` per unit
* hiring and layoffs: per worker added or removed between periods
* holding: per unit of ending inventory; backorder: per unit short at period end

References: Heizer & Render, *Operations Management*, ch. 13; Stevenson,
*Operations Management*, ch. 11.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

__all__ = ["AggregateCosts", "AggregatePlan", "evaluate_plan", "level_plan", "chase_plan"]


@dataclass
class AggregateCosts:
    regular_cost: float = 0.0
    overtime_cost: float = 0.0
    subcontract_cost: float = 0.0
    hiring_cost: float = 0.0
    layoff_cost: float = 0.0
    holding_cost: float = 0.0
    backorder_cost: float = 0.0
    units_per_worker: float = 1.0
    """Regular-time output of one worker per period."""


@dataclass
class AggregatePlan:
    demand: list[float]
    regular: list[float]
    overtime: list[float]
    subcontract: list[float]
    workforce: list[float]
    inventory: list[float]
    costs: dict[str, float] = field(default_factory=dict)

    @property
    def total_cost(self) -> float:
        return sum(self.costs.values())

    def table(self) -> str:
        n = len(self.demand)
        f = lambda xs: "".join(f"{x:>9.0f}" for x in xs)  # noqa: E731
        rows = [
            "Period       " + "".join(f"{t + 1:>9}" for t in range(n)),
            "Demand       " + f(self.demand),
            "Regular      " + f(self.regular),
            "Overtime     " + f(self.overtime),
            "Subcontract  " + f(self.subcontract),
            "Workforce    " + f(self.workforce),
            "End inventory" + f(self.inventory),
        ]
        rows += [f"{k:<14}{v:>12,.2f}" for k, v in self.costs.items()]
        rows.append(f"{'Total':<14}{self.total_cost:>12,.2f}")
        return "\n".join(rows)


def evaluate_plan(
    demand: Sequence[float],
    regular: Sequence[float],
    costs: AggregateCosts,
    overtime: Sequence[float] | None = None,
    subcontract: Sequence[float] | None = None,
    workforce: Sequence[float] | None = None,
    initial_inventory: float = 0.0,
    initial_workforce: float | None = None,
) -> AggregatePlan:
    """Cost of a given aggregate plan.

    ``workforce`` defaults to ``regular / units_per_worker`` each period;
    hiring and layoff costs start from ``initial_workforce`` (default: the
    first period's workforce, so no change is charged in period 1).
    """
    n = len(demand)
    d = [float(x) for x in demand]
    reg = [float(x) for x in regular]
    ot = [float(x) for x in (overtime or [0.0] * n)]
    sub = [float(x) for x in (subcontract or [0.0] * n)]
    wf = [float(x) for x in (workforce or [r / costs.units_per_worker for r in reg])]
    if not len(reg) == len(ot) == len(sub) == len(wf) == n:
        raise ValueError("all plan series must have the same length as demand")
    inv, cur = [], float(initial_inventory)
    for t in range(n):
        cur += reg[t] + ot[t] + sub[t] - d[t]
        inv.append(cur)
    w0 = wf[0] if initial_workforce is None else float(initial_workforce)
    hires = lays = 0.0
    prev = w0
    for w in wf:
        if w > prev:
            hires += w - prev
        else:
            lays += prev - w
        prev = w
    c = {
        "regular time": costs.regular_cost * sum(reg),
        "overtime": costs.overtime_cost * sum(ot),
        "subcontracting": costs.subcontract_cost * sum(sub),
        "hiring": costs.hiring_cost * hires,
        "layoffs": costs.layoff_cost * lays,
        "holding": costs.holding_cost * sum(max(0.0, x) for x in inv),
        "backorders": costs.backorder_cost * sum(max(0.0, -x) for x in inv),
    }
    return AggregatePlan(d, reg, ot, sub, wf, inv, c)


def level_plan(
    demand: Sequence[float],
    costs: AggregateCosts,
    initial_inventory: float = 0.0,
    final_inventory: float = 0.0,
    integer_workforce: bool = True,
    initial_workforce: float | None = None,
) -> AggregatePlan:
    """Constant workforce producing average demand (rounded up to whole workers
    by default); surpluses are held and shortfalls backordered."""
    n = len(demand)
    need = sum(demand) - initial_inventory + final_inventory
    w = need / n / costs.units_per_worker
    if integer_workforce:
        w = math.ceil(w - 1e-9)
    reg = [w * costs.units_per_worker] * n
    return evaluate_plan(
        demand, reg, costs, workforce=[w] * n, initial_inventory=initial_inventory,
        initial_workforce=initial_workforce,
    )


def chase_plan(
    demand: Sequence[float],
    costs: AggregateCosts,
    initial_inventory: float = 0.0,
    integer_workforce: bool = True,
    initial_workforce: float | None = None,
) -> AggregatePlan:
    """Workforce changed every period so production meets demand.

    With whole workers, production is the workforce's capacity and any
    excess is held.
    """
    reg, wf, inv = [], [], float(initial_inventory)
    for x in demand:
        need = max(0.0, x - inv)
        w = need / costs.units_per_worker
        if integer_workforce:
            w = math.ceil(w - 1e-9)
        p = w * costs.units_per_worker
        reg.append(p)
        wf.append(w)
        inv += p - x
    return evaluate_plan(
        demand, reg, costs, workforce=wf, initial_inventory=initial_inventory,
        initial_workforce=initial_workforce,
    )
