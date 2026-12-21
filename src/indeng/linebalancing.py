"""Single-model assembly line balancing (SALBP-1).

Given task times, immediate predecessors and a cycle time, assign tasks to
workstations so that no station exceeds the cycle time, precedence is kept
and the number of stations is small.

Heuristics
----------
All list heuristics use the same assignment procedure (Groover, *Work
Systems*, ch. on assembly lines): open a station, then repeatedly take the
first task in the priority list whose predecessors are all assigned and
whose time fits in the remaining station time; when none fits, open the next
station. Only the priority list differs:

* ``"lcr"``: largest candidate rule, longest task time first;
* ``"kw"``: Kilbridge and Wester, by precedence column, then longest time;
* ``"rpw"``: ranked positional weight (Helgeson and Birnie), task time plus
  the times of all its followers;
* ``"followers"``: most following tasks (Stevenson; Heizer and Render),
  ties broken by positional weight;
* ``"shortest"``: shortest task time first.

``"comsoal"`` picks at random among the tasks that fit and keeps the best of
many trials. ``"exact"`` finds a minimum-station balance by dynamic
programming over task subsets (practical up to about 25 tasks).

References
----------
Groover, M. P. *Work Systems*; Helgeson, W. B. & Birnie, D. P. (1961) J. Ind.
Eng. 12(6) 394-398; Kilbridge, M. D. & Wester, L. (1961) J. Ind. Eng. 12(4)
292-298; Arcus, A. L. (1966) COMSOAL, Int. J. Prod. Res. 4(4) 259-277.
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

__all__ = [
    "cycle_time",
    "theoretical_min_stations",
    "PrecedenceGraph",
    "Station",
    "LineBalance",
    "balance",
]

Task = Hashable


def cycle_time(available_time: float, demand: float) -> float:
    """Cycle time (takt time) = available production time / required output."""
    if available_time <= 0 or demand <= 0:
        raise ValueError("available_time and demand must be positive")
    return available_time / demand


def theoretical_min_stations(total_work: float, cycle: float) -> int:
    """Theoretical minimum number of stations, ``ceil(total work content / cycle time)``."""
    if cycle <= 0:
        raise ValueError("cycle time must be positive")
    return max(1, math.ceil(total_work / cycle - 1e-9))


class PrecedenceGraph:
    """Tasks with times and immediate predecessors.

    Parameters
    ----------
    times
        ``{task: time}``.
    predecessors
        ``{task: [immediate predecessors]}``; tasks not listed have none.
    """

    def __init__(
        self,
        times: Mapping[Task, float],
        predecessors: Mapping[Task, Sequence[Task]] | None = None,
    ) -> None:
        self.times: dict[Task, float] = {k: float(v) for k, v in times.items()}
        if any(t < 0 for t in self.times.values()):
            raise ValueError("task times must be non-negative")
        preds = {k: list(v) for k, v in (predecessors or {}).items()}
        for k, ps in preds.items():
            if k not in self.times:
                raise ValueError(f"task {k!r} has predecessors but no time")
            for p in ps:
                if p not in self.times:
                    raise ValueError(f"unknown predecessor {p!r} of task {k!r}")
        self.predecessors: dict[Task, list[Task]] = {k: preds.get(k, []) for k in self.times}
        self.successors: dict[Task, list[Task]] = {k: [] for k in self.times}
        for k, ps in self.predecessors.items():
            for p in ps:
                self.successors[p].append(k)
        self.order = self._topological_order()

    def _topological_order(self) -> list[Task]:
        indeg = {k: len(v) for k, v in self.predecessors.items()}
        ready = [k for k in self.times if indeg[k] == 0]
        out: list[Task] = []
        while ready:
            k = ready.pop(0)
            out.append(k)
            for s in self.successors[k]:
                indeg[s] -= 1
                if indeg[s] == 0:
                    ready.append(s)
        if len(out) != len(self.times):
            raise ValueError("the precedence relations contain a cycle")
        return out

    @property
    def tasks(self) -> list[Task]:
        return list(self.times)

    @property
    def total_time(self) -> float:
        return float(sum(self.times.values()))

    def all_followers(self, task: Task) -> set[Task]:
        """Every task that must come after ``task`` (transitive)."""
        seen: set[Task] = set()
        stack = list(self.successors[task])
        while stack:
            k = stack.pop()
            if k not in seen:
                seen.add(k)
                stack.extend(self.successors[k])
        return seen

    def positional_weights(self) -> dict[Task, float]:
        """Ranked positional weight: own time plus the times of all followers."""
        return {
            k: self.times[k] + sum(self.times[f] for f in self.all_followers(k))
            for k in self.times
        }

    def follower_counts(self) -> dict[Task, int]:
        return {k: len(self.all_followers(k)) for k in self.times}

    def columns(self) -> dict[Task, int]:
        """Kilbridge-Wester column of each task.

        1 for tasks with no predecessors, otherwise 1 + the largest column of
        its predecessors.
        """
        col: dict[Task, int] = {}
        for k in self.order:
            col[k] = 1 + max((col[p] for p in self.predecessors[k]), default=0)
        return col


@dataclass
class Station:
    tasks: list[Task]
    time: float

    def idle(self, cycle: float) -> float:
        return cycle - self.time


@dataclass
class LineBalance:
    """Result of :func:`balance`."""

    stations: list[Station]
    cycle_time: float
    total_time: float
    method: str
    priority: list[Task] = field(default_factory=list)

    @property
    def n_stations(self) -> int:
        return len(self.stations)

    @property
    def max_station_time(self) -> float:
        return max(s.time for s in self.stations)

    @property
    def idle_time(self) -> float:
        return self.n_stations * self.cycle_time - self.total_time

    @property
    def efficiency(self) -> float:
        """Balance efficiency, ``sum t / (n c)``."""
        return self.total_time / (self.n_stations * self.cycle_time)

    @property
    def balance_delay(self) -> float:
        """``1 - efficiency``."""
        return 1.0 - self.efficiency

    @property
    def smoothness_index(self) -> float:
        """``sqrt(sum (S_max - S_i)^2)`` with ``S_max`` the largest station time."""
        smax = self.max_station_time
        return math.sqrt(sum((smax - s.time) ** 2 for s in self.stations))

    def assignment(self) -> dict[Task, int]:
        """``{task: station number}``, stations numbered from 1."""
        return {t: i for i, s in enumerate(self.stations, 1) for t in s.tasks}

    def table(self) -> str:
        rows = [f"{'Station':<9}{'Tasks':<40}{'Time':>9}{'Idle':>9}"]
        for i, s in enumerate(self.stations, 1):
            names = ", ".join(str(t) for t in s.tasks)
            rows.append(f"{i:<9}{names[:39]:<40}{s.time:>9.3f}{s.idle(self.cycle_time):>9.3f}")
        rows.append(
            f"Cycle {self.cycle_time:g}, stations {self.n_stations}, "
            f"efficiency {self.efficiency:.1%}, balance delay {self.balance_delay:.1%}, "
            f"smoothness {self.smoothness_index:.3f}"
        )
        return "\n".join(rows)


def _assign(graph: PrecedenceGraph, cycle: float, priority: list[Task]) -> list[Station]:
    done: set[Task] = set()
    stations: list[Station] = []
    eps = 1e-9 * max(1.0, cycle)
    while len(done) < len(graph.times):
        st = Station([], 0.0)
        while True:
            pick = None
            for k in priority:
                if k in done:
                    continue
                if all(p in done for p in graph.predecessors[k]) and (
                    st.time + graph.times[k] <= cycle + eps
                ):
                    pick = k
                    break
            if pick is None:
                break
            st.tasks.append(pick)
            st.time += graph.times[pick]
            done.add(pick)
        if not st.tasks:  # pragma: no cover - guarded by the task-time check
            raise RuntimeError("no task fits an empty station")
        stations.append(st)
    return stations


def _comsoal(
    graph: PrecedenceGraph, cycle: float, trials: int, seed: int | None
) -> list[Station]:
    rng = np.random.default_rng(seed)
    best: list[Station] | None = None
    eps = 1e-9 * max(1.0, cycle)
    for _ in range(trials):
        done: set[Task] = set()
        stations: list[Station] = []
        st = Station([], 0.0)
        while len(done) < len(graph.times):
            fit = [
                k for k in graph.times
                if k not in done
                and all(p in done for p in graph.predecessors[k])
                and st.time + graph.times[k] <= cycle + eps
            ]
            if not fit:
                stations.append(st)
                st = Station([], 0.0)
                continue
            k = fit[int(rng.integers(len(fit)))]
            st.tasks.append(k)
            st.time += graph.times[k]
            done.add(k)
        stations.append(st)
        if best is None or len(stations) < len(best) or (
            len(stations) == len(best)
            and max(s.time for s in stations) < max(s.time for s in best)
        ):
            best = stations
    assert best is not None
    return best


def _exact(graph: PrecedenceGraph, cycle: float) -> list[Station]:
    tasks = graph.order
    n = len(tasks)
    if n > 25:
        raise ValueError("the exact method is limited to 25 tasks")
    idx = {k: i for i, k in enumerate(tasks)}
    pmask = [sum(1 << idx[p] for p in graph.predecessors[k]) for k in tasks]
    times = [graph.times[k] for k in tasks]
    eps = 1e-9 * max(1.0, cycle)
    full = (1 << n) - 1
    # state: assigned set -> (stations used, load of the open station)
    best: dict[int, tuple[int, float]] = {0: (1, 0.0)}
    parent: dict[int, tuple[int, int]] = {}
    frontier = [0]
    for _ in range(n):
        nxt: list[int] = []
        for s in frontier:
            ns, load = best[s]
            for i in range(n):
                bit = 1 << i
                if s & bit or (pmask[i] & s) != pmask[i]:
                    continue
                if load + times[i] <= cycle + eps:
                    cand = (ns, load + times[i])
                else:
                    cand = (ns + 1, times[i])
                t = s | bit
                old = best.get(t)
                if old is None or cand[0] < old[0] or (
                    cand[0] == old[0] and cand[1] < old[1] - eps
                ):
                    if old is None:
                        nxt.append(t)
                    best[t] = cand
                    parent[t] = (s, i)
        frontier = nxt
    # rebuild the sequence of tasks
    seq: list[int] = []
    s = full
    while s:
        p, i = parent[s]
        seq.append(i)
        s = p
    seq.reverse()
    stations: list[Station] = []
    st = Station([], 0.0)
    for i in seq:
        if st.tasks and st.time + times[i] > cycle + eps:
            stations.append(st)
            st = Station([], 0.0)
        st.tasks.append(tasks[i])
        st.time += times[i]
    stations.append(st)
    return stations


def balance(
    graph: PrecedenceGraph,
    cycle: float,
    method: str = "rpw",
    trials: int = 1000,
    seed: int | None = None,
) -> LineBalance:
    """Balance an assembly line.

    Parameters
    ----------
    graph
        Tasks, times and precedence.
    cycle
        Cycle time (same unit as the task times).
    method
        ``"lcr"``, ``"kw"``, ``"rpw"``, ``"followers"``, ``"shortest"``,
        ``"comsoal"`` or ``"exact"`` (see the module docstring).
    trials, seed
        Number of random sequences and random seed for ``"comsoal"``.
    """
    if cycle <= 0:
        raise ValueError("cycle time must be positive")
    longest = max(graph.times.values())
    if longest > cycle * (1 + 1e-9):
        raise ValueError(f"cycle time {cycle} is shorter than the longest task ({longest})")
    method = method.lower()
    pos = graph.order.index
    priority: list[Task] = []
    if method == "lcr":
        priority = sorted(graph.times, key=lambda k: (-graph.times[k], pos(k)))
    elif method == "rpw":
        pw = graph.positional_weights()
        priority = sorted(graph.times, key=lambda k: (-pw[k], -graph.times[k], pos(k)))
    elif method == "kw":
        col = graph.columns()
        priority = sorted(graph.times, key=lambda k: (col[k], -graph.times[k], pos(k)))
    elif method == "followers":
        fc = graph.follower_counts()
        pw = graph.positional_weights()
        priority = sorted(graph.times, key=lambda k: (-fc[k], -pw[k], pos(k)))
    elif method == "shortest":
        priority = sorted(graph.times, key=lambda k: (graph.times[k], pos(k)))
    if priority:
        stations = _assign(graph, cycle, priority)
    elif method == "comsoal":
        stations = _comsoal(graph, cycle, trials, seed)
    elif method == "exact":
        stations = _exact(graph, cycle)
    else:
        raise ValueError("unknown method")
    return LineBalance(stations, cycle, graph.total_time, method, priority)
