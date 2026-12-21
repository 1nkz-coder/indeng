"""Dynamic lot sizing for time-phased net requirements.

Every method returns a :class:`LotPlan` with the order placed in each period
(received at the start of the period, i.e. after lead-time offsetting), the
ending inventory, and the setup, holding and total cost.

Holding cost conventions
------------------------
* ``holding="ending"`` (default; Heizer & Render, Stevenson, Nahmias):
  ``h x ending inventory`` each period; a unit made in period i and used in
  period j costs ``h (j - i)``.
* ``holding="average"``: ``h x average inventory`` each period, so a unit
  costs ``h (j - i + 0.5)``. Some courses use this convention.

Methods: lot-for-lot, fixed order quantity (EOQ), periodic order quantity,
part-period balancing, Silver-Meal, least unit cost and Wagner-Whitin
(optimal).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

__all__ = [
    "eoq",
    "LotPlan",
    "plan_cost",
    "lot_for_lot",
    "fixed_order_quantity",
    "periodic_order_quantity",
    "part_period_balancing",
    "silver_meal",
    "least_unit_cost",
    "wagner_whitin",
    "compare_methods",
]


def eoq(annual_demand: float, setup_cost: float, holding_cost: float) -> float:
    """Economic order quantity ``sqrt(2 D S / H)`` (D and H on the same time basis)."""
    if annual_demand < 0 or setup_cost < 0 or holding_cost <= 0:
        raise ValueError("need D >= 0, S >= 0 and H > 0")
    return math.sqrt(2.0 * annual_demand * setup_cost / holding_cost)


@dataclass
class LotPlan:
    method: str
    requirements: list[float]
    orders: list[float]
    inventory: list[float]
    setup_cost: float
    holding_cost: float

    @property
    def total_cost(self) -> float:
        return self.setup_cost + self.holding_cost

    @property
    def n_setups(self) -> int:
        return sum(1 for q in self.orders if q > 0)

    def table(self) -> str:
        n = len(self.requirements)
        head = "Period    " + "".join(f"{t + 1:>8}" for t in range(n))
        rows = [
            head,
            "Net req   " + "".join(f"{x:>8g}" for x in self.requirements),
            "Order     " + "".join(f"{x:>8g}" for x in self.orders),
            "End inv   " + "".join(f"{x:>8g}" for x in self.inventory),
            f"{self.method}: {self.n_setups} setups, setup {self.setup_cost:g}, "
            f"holding {self.holding_cost:g}, total {self.total_cost:g}",
        ]
        return "\n".join(rows)


def _check(req: Sequence[float], s: float, h: float, holding: str) -> list[float]:
    r = [float(x) for x in req]
    if any(x < 0 for x in r) or s < 0 or h < 0:
        raise ValueError("requirements and costs must be non-negative")
    if holding not in ("ending", "average"):
        raise ValueError("holding must be 'ending' or 'average'")
    return r


def plan_cost(
    requirements: Sequence[float],
    orders: Sequence[float],
    setup_cost: float,
    holding_cost: float,
    holding: str = "ending",
    method: str = "custom",
    initial_inventory: float = 0.0,
) -> LotPlan:
    """Cost of a given order plan; raises if it leaves a shortage."""
    r = _check(requirements, setup_cost, holding_cost, holding)
    q = [float(x) for x in orders]
    if len(q) != len(r):
        raise ValueError("orders and requirements must have the same length")
    inv, cur, hold = [], float(initial_inventory), 0.0
    for t in range(len(r)):
        cur += q[t] - r[t]
        if cur < -1e-9:
            raise ValueError(f"shortage of {-cur:g} in period {t + 1}")
        inv.append(cur)
        hold += holding_cost * (cur + (r[t] / 2.0 if holding == "average" else 0.0))
    setups = setup_cost * sum(1 for x in q if x > 0)
    return LotPlan(method, r, q, inv, setups, hold)


def _lot_cost(r: list[float], i: int, j: int, s: float, h: float, holding: str) -> float:
    """Setup plus holding cost of one lot made in period i covering periods i..j."""
    extra = 0.5 if holding == "average" else 0.0
    return s + h * sum(r[k] * (k - i + extra) for k in range(i, j + 1))


def _from_cover(r: list[float], starts: dict[int, int]) -> list[float]:
    q = [0.0] * len(r)
    for i, j in starts.items():
        q[i] = sum(r[i : j + 1])
    return q


def _greedy(
    r: list[float],
    s: float,
    h: float,
    holding: str,
    choose: Callable[[list[float], int, int], int],
) -> list[float]:
    """Run a forward heuristic: from each uncovered period with demand, pick
    the last period covered by the lot with ``choose(r, i, n)``."""
    n = len(r)
    starts: dict[int, int] = {}
    i = 0
    while i < n:
        if r[i] == 0:
            i += 1
            continue
        j = choose(r, i, n)
        starts[i] = j
        i = j + 1
    return _from_cover(r, starts)


def lot_for_lot(
    requirements: Sequence[float], setup_cost: float, holding_cost: float, holding: str = "ending"
) -> LotPlan:
    r = _check(requirements, setup_cost, holding_cost, holding)
    return plan_cost(r, r, setup_cost, holding_cost, holding, "lot-for-lot")


def fixed_order_quantity(
    requirements: Sequence[float],
    quantity: float,
    setup_cost: float,
    holding_cost: float,
    holding: str = "ending",
) -> LotPlan:
    """Order ``quantity`` (or the smallest multiple of it that covers the
    shortfall) whenever stock would run short; use the EOQ as quantity."""
    r = _check(requirements, setup_cost, holding_cost, holding)
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    q, inv = [], 0.0
    for t in range(len(r)):
        short = r[t] - inv
        order = quantity * math.ceil(short / quantity - 1e-12) if short > 1e-12 else 0.0
        q.append(order)
        inv += order - r[t]
    return plan_cost(r, q, setup_cost, holding_cost, holding, f"FOQ {quantity:g}")


def periodic_order_quantity(
    requirements: Sequence[float],
    periods: int,
    setup_cost: float,
    holding_cost: float,
    holding: str = "ending",
) -> LotPlan:
    """Each order covers the next ``periods`` periods (with demand).

    The usual choice is ``periods = round(EOQ / average demand per period)``.
    """
    r = _check(requirements, setup_cost, holding_cost, holding)
    if periods < 1:
        raise ValueError("periods must be at least 1")
    q = _greedy(r, setup_cost, holding_cost, holding, lambda r, i, n: min(n - 1, i + periods - 1))
    return plan_cost(r, q, setup_cost, holding_cost, holding, f"POQ {periods}")


def part_period_balancing(
    requirements: Sequence[float], setup_cost: float, holding_cost: float, holding: str = "ending"
) -> LotPlan:
    """Extend each lot so that its holding cost comes closest to the setup cost
    (the economic part period); ties go to the smaller lot."""
    r = _check(requirements, setup_cost, holding_cost, holding)

    def choose(r: list[float], i: int, n: int) -> int:
        best_j, best_gap = i, math.inf
        for j in range(i, n):
            carry = _lot_cost(r, i, j, 0.0, holding_cost, holding)
            gap = abs(carry - setup_cost)
            if gap < best_gap - 1e-12:
                best_j, best_gap = j, gap
            if carry > setup_cost:
                break
        return best_j

    q = _greedy(r, setup_cost, holding_cost, holding, choose)
    return plan_cost(r, q, setup_cost, holding_cost, holding, "part-period balancing")


def silver_meal(
    requirements: Sequence[float], setup_cost: float, holding_cost: float, holding: str = "ending"
) -> LotPlan:
    """Extend each lot while the cost per period covered keeps falling."""
    r = _check(requirements, setup_cost, holding_cost, holding)

    def choose(r: list[float], i: int, n: int) -> int:
        best = _lot_cost(r, i, i, setup_cost, holding_cost, holding)
        j = i
        while j + 1 < n:
            c = _lot_cost(r, i, j + 1, setup_cost, holding_cost, holding) / (j + 2 - i)
            if c > best + 1e-12:
                break
            best, j = c, j + 1
        return j

    q = _greedy(r, setup_cost, holding_cost, holding, choose)
    return plan_cost(r, q, setup_cost, holding_cost, holding, "Silver-Meal")


def least_unit_cost(
    requirements: Sequence[float], setup_cost: float, holding_cost: float, holding: str = "ending"
) -> LotPlan:
    """Extend each lot while the cost per unit ordered keeps falling."""
    r = _check(requirements, setup_cost, holding_cost, holding)

    def choose(r: list[float], i: int, n: int) -> int:
        best = _lot_cost(r, i, i, setup_cost, holding_cost, holding) / r[i]
        j = i
        while j + 1 < n:
            units = sum(r[i : j + 2])
            c = _lot_cost(r, i, j + 1, setup_cost, holding_cost, holding) / units
            if c > best + 1e-12:
                break
            best, j = c, j + 1
        return j

    q = _greedy(r, setup_cost, holding_cost, holding, choose)
    return plan_cost(r, q, setup_cost, holding_cost, holding, "least unit cost")


def wagner_whitin(
    requirements: Sequence[float], setup_cost: float, holding_cost: float, holding: str = "ending"
) -> LotPlan:
    """Minimum-cost plan by the Wagner-Whitin dynamic programme."""
    r = _check(requirements, setup_cost, holding_cost, holding)
    n = len(r)
    f = [0.0] + [math.inf] * n  # f[t] = min cost for periods 0..t-1
    last = [0] * (n + 1)
    for t in range(1, n + 1):
        for i in range(t):
            if f[i] == math.inf:
                continue
            if sum(r[i:t]) == 0:
                c = f[i]
            else:
                c = f[i] + _lot_cost(r, i, t - 1, setup_cost, holding_cost, holding)
            if c < f[t] - 1e-12:
                f[t], last[t] = c, i
    q = [0.0] * n
    t = n
    while t > 0:
        i = last[t]
        amount = sum(r[i:t])
        if amount > 0:
            q[i] = amount
        t = i
    return plan_cost(r, q, setup_cost, holding_cost, holding, "Wagner-Whitin")


def compare_methods(
    requirements: Sequence[float],
    setup_cost: float,
    holding_cost: float,
    holding: str = "ending",
    eoq_quantity: float | None = None,
) -> list[LotPlan]:
    """Run every method and return the plans sorted by total cost.

    The EOQ uses the average requirement per period when ``eoq_quantity`` is
    not given; POQ uses ``round(EOQ / average requirement)``.
    """
    r = _check(requirements, setup_cost, holding_cost, holding)
    avg = sum(r) / len(r) if r else 0.0
    q = eoq_quantity if eoq_quantity is not None else (
        eoq(avg, setup_cost, holding_cost) if holding_cost > 0 and avg > 0 else max(r, default=1.0)
    )
    p = max(1, round(q / avg)) if avg > 0 else 1
    plans = [
        lot_for_lot(r, setup_cost, holding_cost, holding),
        fixed_order_quantity(r, q, setup_cost, holding_cost, holding),
        periodic_order_quantity(r, p, setup_cost, holding_cost, holding),
        part_period_balancing(r, setup_cost, holding_cost, holding),
        silver_meal(r, setup_cost, holding_cost, holding),
        least_unit_cost(r, setup_cost, holding_cost, holding),
        wagner_whitin(r, setup_cost, holding_cost, holding),
    ]
    return sorted(plans, key=lambda pl: pl.total_cost)
