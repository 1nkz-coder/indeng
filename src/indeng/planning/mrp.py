"""Material requirements planning: bill-of-materials explosion with lead-time
offsetting and lot sizing.

Periods are numbered from 1 in the printed tables and indexed from 0 in the
lists. Gross requirements of an end item come from the master production
schedule; a component's gross requirements are the planned order releases
of its parents times the quantity per parent.

Lot-sizing rules for a record
-----------------------------
``"L4L"`` (lot for lot), ``("FOQ", q)`` fixed order quantity (multiples of q
if needed), ``("MULT", m)`` multiples of m, ``("MIN", m)`` at least m, or
``("POQ", p)`` cover p periods of net requirements.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

__all__ = ["Item", "MRPRecord", "low_level_codes", "mrp"]

LotRule = str | tuple[str, float]


@dataclass
class Item:
    """An item in the bill of materials."""

    name: str
    lead_time: int = 0
    on_hand: float = 0.0
    safety_stock: float = 0.0
    lot_rule: LotRule = "L4L"
    components: dict[str, float] = field(default_factory=dict)
    scheduled_receipts: dict[int, float] = field(default_factory=dict)
    """Scheduled receipts by period number (1-based)."""


@dataclass
class MRPRecord:
    item: str
    gross: list[float]
    scheduled: list[float]
    on_hand: list[float]
    net: list[float]
    planned_receipts: list[float]
    planned_releases: list[float]
    past_due: float = 0.0
    """Releases that would fall before period 1 (the lead time cannot be met)."""

    def table(self) -> str:
        n = len(self.gross)
        cols = "".join(f"{t + 1:>8}" for t in range(n))
        f = lambda xs: "".join(f"{x:>8g}" for x in xs)  # noqa: E731
        lines = [
            f"Item {self.item}",
            "Period              " + cols,
            "Gross requirements  " + f(self.gross),
            "Scheduled receipts  " + f(self.scheduled),
            "Projected on hand   " + f(self.on_hand),
            "Net requirements    " + f(self.net),
            "Planned receipts    " + f(self.planned_receipts),
            "Planned releases    " + f(self.planned_releases),
        ]
        if self.past_due:
            lines.append(f"Past due releases: {self.past_due:g}")
        return "\n".join(lines)


def low_level_codes(items: Mapping[str, Item]) -> dict[str, int]:
    """Lowest level at which each item appears (end items are level 0)."""
    code = {name: 0 for name in items}
    changed = True
    guard = 0
    while changed:
        changed = False
        guard += 1
        if guard > len(items) + 1:
            raise ValueError("the bill of materials contains a cycle")
        for name, it in items.items():
            for child in it.components:
                if child not in items:
                    raise ValueError(f"component {child!r} of {name!r} is not defined")
                if code[child] < code[name] + 1:
                    code[child] = code[name] + 1
                    changed = True
    return code


def _lot(rule: LotRule, net: float, future_net: Sequence[float]) -> float:
    if net <= 0:
        return 0.0
    if rule == "L4L":
        return net
    if isinstance(rule, tuple):
        kind, v = rule[0].upper(), float(rule[1])
        if kind in ("FOQ", "MULT"):
            return v * math.ceil(net / v - 1e-12)
        if kind == "MIN":
            return max(net, v)
        if kind == "POQ":
            p = int(v)
            return net + sum(future_net[: p - 1])
    raise ValueError(f"unknown lot rule {rule!r}")


def mrp(
    items: Sequence[Item] | Mapping[str, Item],
    master_schedule: Mapping[str, Sequence[float]],
    periods: int | None = None,
) -> dict[str, MRPRecord]:
    """Run MRP and return a record for every item.

    ``master_schedule`` gives gross requirements per period for end items
    (and any independent demand for components).
    """
    its = {i.name: i for i in items} if not isinstance(items, Mapping) else dict(items)
    n = periods or max((len(v) for v in master_schedule.values()), default=0)
    gross = {name: [0.0] * n for name in its}
    for name, req in master_schedule.items():
        if name not in its:
            raise ValueError(f"unknown item {name!r} in the master schedule")
        for t, x in enumerate(req[:n]):
            gross[name][t] += float(x)
    llc = low_level_codes(its)
    records: dict[str, MRPRecord] = {}
    for name in sorted(its, key=lambda k: llc[k]):
        it = its[name]
        g = gross[name]
        sr = [float(it.scheduled_receipts.get(t + 1, 0.0)) for t in range(n)]
        oh, net, rec = [0.0] * n, [0.0] * n, [0.0] * n
        cur = float(it.on_hand)
        for t in range(n):
            avail = cur + sr[t] - g[t]
            if avail < it.safety_stock - 1e-12:
                net[t] = it.safety_stock - avail
                # look-ahead for POQ: later requirements net of scheduled receipts
                future = [max(0.0, g[u] - sr[u]) for u in range(t + 1, n)]
                rec[t] = _lot(it.lot_rule, net[t], future)
                avail += rec[t]
            oh[t] = avail
            cur = avail
        rel = [0.0] * n
        past_due = 0.0
        for t in range(n):
            if rec[t]:
                s = t - it.lead_time
                if s >= 0:
                    rel[s] += rec[t]
                else:
                    past_due += rec[t]
        records[name] = MRPRecord(name, g, sr, oh, net, rec, rel, past_due)
        for child, qty in it.components.items():
            for t in range(n):
                gross[child][t] += rel[t] * qty
    return records
