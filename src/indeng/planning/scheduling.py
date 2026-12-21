"""Job sequencing and scheduling.

Single machine: priority rules (FCFS, SPT, LPT, EDD, CR, slack) with the
usual performance measures, and Moore-Hodgson for the fewest late jobs.
Flow shop: makespan of a sequence on m machines, Johnson's rule for two
machines and its three-machine extension.

References: Heizer & Render, *Operations Management*, ch. 15; Stevenson,
*Operations Management*, ch. 16; Johnson, S. M. (1954) Naval Res. Logist.
Q. 1(1) 61-68; Moore, J. M. (1968) Management Science 15(1) 102-109.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

__all__ = [
    "Job",
    "SequenceResult",
    "sequence",
    "evaluate_sequence",
    "moore_hodgson",
    "flow_shop_makespan",
    "johnson",
    "johnson_three",
]


@dataclass(frozen=True)
class Job:
    name: Hashable
    processing: float
    due: float = float("inf")


@dataclass
class SequenceResult:
    order: list[Hashable]
    completion: list[float]
    due: list[float]
    processing: list[float]

    @property
    def lateness(self) -> list[float]:
        return [c - d for c, d in zip(self.completion, self.due, strict=True)]

    @property
    def tardiness(self) -> list[float]:
        return [max(0.0, x) for x in self.lateness]

    @property
    def makespan(self) -> float:
        return self.completion[-1] if self.completion else 0.0

    @property
    def total_flow_time(self) -> float:
        return sum(self.completion)

    @property
    def average_completion_time(self) -> float:
        """Average flow (completion) time, all jobs available at time 0."""
        return self.total_flow_time / len(self.order)

    @property
    def utilisation(self) -> float:
        """Total processing time / total flow time (Heizer & Render's measure)."""
        return sum(self.processing) / self.total_flow_time

    @property
    def average_jobs_in_system(self) -> float:
        """Total flow time / makespan."""
        return self.total_flow_time / self.makespan

    @property
    def average_tardiness(self) -> float:
        return sum(self.tardiness) / len(self.order)

    @property
    def average_lateness(self) -> float:
        return sum(self.lateness) / len(self.order)

    @property
    def max_tardiness(self) -> float:
        return max(self.tardiness, default=0.0)

    @property
    def late_jobs(self) -> int:
        return sum(1 for t in self.tardiness if t > 1e-12)

    def summary(self) -> dict[str, float]:
        return {
            "average completion time": self.average_completion_time,
            "utilisation": self.utilisation,
            "average jobs in system": self.average_jobs_in_system,
            "average tardiness": self.average_tardiness,
            "maximum tardiness": self.max_tardiness,
            "late jobs": float(self.late_jobs),
        }


def _jobs(jobs: Sequence[Job] | Mapping[Hashable, tuple[float, float]]) -> list[Job]:
    if isinstance(jobs, Mapping):
        return [Job(k, float(p), float(d)) for k, (p, d) in jobs.items()]
    return list(jobs)


def evaluate_sequence(
    jobs: Sequence[Job] | Mapping[Hashable, tuple[float, float]],
    order: Sequence[Hashable],
    start: float = 0.0,
) -> SequenceResult:
    """Completion times and measures for jobs processed in ``order``."""
    by = {j.name: j for j in _jobs(jobs)}
    t = start
    comp, due, proc = [], [], []
    for k in order:
        j = by[k]
        t += j.processing
        comp.append(t)
        due.append(j.due)
        proc.append(j.processing)
    return SequenceResult(list(order), comp, due, proc)


def sequence(
    jobs: Sequence[Job] | Mapping[Hashable, tuple[float, float]],
    rule: str = "spt",
    today: float = 0.0,
) -> SequenceResult:
    """Sequence jobs on one machine by a priority rule.

    ``rule`` is ``"fcfs"`` (given order), ``"spt"``, ``"lpt"``, ``"edd"``,
    ``"cr"`` (critical ratio ``(due - today) / processing``, smallest first,
    computed once at ``today``) or ``"slack"`` (``due - today - processing``).
    Ties keep the given order. ``jobs`` may be a list of :class:`Job` or a
    mapping ``{name: (processing, due)}``.
    """
    js = _jobs(jobs)
    idx = {j.name: i for i, j in enumerate(js)}
    rule = rule.lower()
    keys: dict[str, Callable[[Job], Any]] = {
        "fcfs": lambda j: idx[j.name],
        "spt": lambda j: (j.processing, idx[j.name]),
        "lpt": lambda j: (-j.processing, idx[j.name]),
        "edd": lambda j: (j.due, idx[j.name]),
        "cr": lambda j: ((j.due - today) / j.processing, idx[j.name]),
        "slack": lambda j: (j.due - today - j.processing, idx[j.name]),
    }
    if rule not in keys:
        raise ValueError(f"rule must be one of {sorted(keys)}")
    ordered = sorted(js, key=keys[rule])
    return evaluate_sequence(js, [j.name for j in ordered], today)


def moore_hodgson(
    jobs: Sequence[Job] | Mapping[Hashable, tuple[float, float]],
) -> SequenceResult:
    """Moore-Hodgson algorithm: minimum number of late jobs on one machine.

    Jobs are taken in EDD order; whenever one finishes late, the longest job
    scheduled so far is moved to the end. Late jobs follow in EDD order.
    """
    js = sorted(_jobs(jobs), key=lambda j: j.due)
    on_time: list[Job] = []
    late: list[Job] = []
    t = 0.0
    for j in js:
        on_time.append(j)
        t += j.processing
        if t > j.due + 1e-12:
            longest = max(on_time, key=lambda x: x.processing)
            on_time.remove(longest)
            late.append(longest)
            t -= longest.processing
    late.sort(key=lambda j: j.due)
    return evaluate_sequence(js, [j.name for j in on_time + late])


def flow_shop_makespan(
    times: Mapping[Hashable, Sequence[float]], order: Sequence[Hashable]
) -> tuple[float, list[list[float]]]:
    """Makespan of a permutation flow shop.

    ``times[job]`` lists the processing time on machines 1..m. Returns the
    makespan and the completion-time matrix ``C[job index][machine]``.
    """
    m = len(next(iter(times.values())))
    prev = [0.0] * m
    table = []
    for k in order:
        row: list[float] = []
        for i in range(m):
            ready = max(prev[i], row[i - 1] if i else 0.0)
            row.append(ready + float(times[k][i]))
        table.append(row)
        prev = row
    return (table[-1][-1] if table else 0.0), table


def johnson(times: Mapping[Hashable, Sequence[float]]) -> tuple[list[Hashable], float]:
    """Johnson's rule for two machines; returns the optimal order and makespan.

    Jobs with ``t1 < t2`` go first in increasing ``t1``; the rest go last in
    decreasing ``t2``. Ties keep the given order.
    """
    names = list(times)
    for k in names:
        if len(times[k]) != 2:
            raise ValueError("each job needs exactly two processing times")
    first = sorted((k for k in names if times[k][0] < times[k][1]), key=lambda k: times[k][0])
    last = sorted(
        (k for k in names if times[k][0] >= times[k][1]), key=lambda k: -times[k][1]
    )
    order = first + last
    return order, flow_shop_makespan(times, order)[0]


def johnson_three(times: Mapping[Hashable, Sequence[float]]) -> tuple[list[Hashable], float, bool]:
    """Johnson's extension to three machines.

    Builds two-machine times ``(t1 + t2, t2 + t3)`` and applies Johnson's
    rule. The result is optimal when ``min t1 >= max t2`` or
    ``min t3 >= max t2``; the third value says whether that holds.
    """
    t1 = [times[k][0] for k in times]
    t2 = [times[k][1] for k in times]
    t3 = [times[k][2] for k in times]
    optimal = min(t1) >= max(t2) or min(t3) >= max(t2)
    pseudo = {k: (times[k][0] + times[k][1], times[k][1] + times[k][2]) for k in times}
    order, _ = johnson(pseudo)
    return order, flow_shop_makespan(times, order)[0], optimal
