"""Worker-machine relationships: synchronous servicing.

One operator tends ``n`` identical machines visited in a fixed order.

* ``l``: loading/unloading time per machine (operator and machine both busy)
* ``m``: automatic machine time
* ``w``: operator's independent time per machine (walking, inspecting, packing)

The ideal number of machines is ``n' = (l + m) / (l + w)`` (Freivalds &
Niebel). With ``n <= n'`` the cycle is ``l + m`` and the operator waits; with
``n > n'`` the cycle is ``n (l + w)`` and the machines wait.

Times may be in any unit; costs use rates per hour and assume times are in
minutes unless ``minutes_per_hour`` is changed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = ["ideal_machines", "MachineAssignment", "assign_machines", "best_assignment"]


def _check(l: float, m: float, w: float) -> None:
    if l < 0 or m < 0 or w < 0 or l + w <= 0:
        raise ValueError("times must be non-negative and l + w must be positive")


def ideal_machines(l: float, m: float, w: float = 0.0) -> float:
    """``n' = (l + m) / (l + w)``; take the integer part for no machine idle time."""
    _check(l, m, w)
    return (l + m) / (l + w)


@dataclass
class MachineAssignment:
    """Performance of one operator tending ``n`` machines."""

    n: int
    cycle_time: float
    operator_idle: float
    machine_idle: float
    operator_utilisation: float
    machine_utilisation: float
    units_per_cycle: int
    cost_per_unit: float | None = None

    @property
    def time_per_unit(self) -> float:
        return self.cycle_time / self.units_per_cycle


def assign_machines(
    l: float,
    m: float,
    w: float,
    n: int,
    operator_rate: float | None = None,
    machine_rate: float | None = None,
    minutes_per_hour: float = 60.0,
) -> MachineAssignment:
    """Cycle time, idle times and (optionally) cost per unit for ``n`` machines.

    Cost per unit is ``(K1 + n K2) x cycle / n`` with ``K1`` the operator rate
    and ``K2`` the rate per machine, both per hour.
    """
    _check(l, m, w)
    if n < 1:
        raise ValueError("n must be at least 1")
    cycle = max(l + m, n * (l + w))
    op_busy = n * (l + w)
    mc_busy = l + m
    cost = None
    if operator_rate is not None and machine_rate is not None:
        cost = (operator_rate + n * machine_rate) * (cycle / minutes_per_hour) / n
    return MachineAssignment(
        n=n,
        cycle_time=cycle,
        operator_idle=cycle - op_busy,
        machine_idle=cycle - mc_busy,
        operator_utilisation=op_busy / cycle,
        machine_utilisation=mc_busy / cycle,
        units_per_cycle=n,
        cost_per_unit=cost,
    )


def best_assignment(
    l: float,
    m: float,
    w: float,
    operator_rate: float,
    machine_rate: float,
    minutes_per_hour: float = 60.0,
) -> MachineAssignment:
    """Cheaper of ``floor(n')`` and ``ceil(n')`` machines per operator."""
    nprime = ideal_machines(l, m, w)
    candidates = {max(1, math.floor(nprime)), max(1, math.ceil(nprime))}
    options = [
        assign_machines(l, m, w, k, operator_rate, machine_rate, minutes_per_hour)
        for k in sorted(candidates)
    ]
    return min(options, key=lambda a: a.cost_per_unit if a.cost_per_unit is not None else 0.0)
