"""Method study: flow process charts and predetermined time units."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

__all__ = [
    "SYMBOLS",
    "ProcessStep",
    "FlowProcessChart",
    "TMU_HOURS",
    "TMU_MINUTES",
    "TMU_SECONDS",
    "tmu_to_seconds",
    "tmu_to_minutes",
    "tmu_to_hours",
    "seconds_to_tmu",
]

#: ASME process chart activities and their usual symbols.
SYMBOLS: dict[str, str] = {
    "operation": "O",
    "transport": "=>",
    "inspection": "[]",
    "delay": "D",
    "storage": "V",
}

#: 1 TMU (time measurement unit, MTM) = 0.00001 hour = 0.0006 min = 0.036 s.
TMU_HOURS = 1e-5
TMU_MINUTES = 6e-4
TMU_SECONDS = 0.036


def tmu_to_seconds(tmu: float) -> float:
    return tmu * TMU_SECONDS


def tmu_to_minutes(tmu: float) -> float:
    return tmu * TMU_MINUTES


def tmu_to_hours(tmu: float) -> float:
    return tmu * TMU_HOURS


def seconds_to_tmu(seconds: float) -> float:
    return seconds / TMU_SECONDS


@dataclass
class ProcessStep:
    """One step of a flow process chart."""

    description: str
    activity: str
    time: float = 0.0
    distance: float = 0.0

    def __post_init__(self) -> None:
        key = self.activity.strip().lower()
        if key not in SYMBOLS:
            raise ValueError(f"activity must be one of {sorted(SYMBOLS)}")
        self.activity = key
        if self.time < 0 or self.distance < 0:
            raise ValueError("time and distance must be non-negative")


@dataclass
class FlowProcessChart:
    """Flow process chart with the usual summary block.

    Example
    -------
    >>> chart = FlowProcessChart("Receive castings")
    >>> chart.add("Unload from truck", "operation", time=5)
    >>> chart.add("Move to inspection", "transport", time=2, distance=30)
    >>> chart.add("Inspect", "inspection", time=4)
    >>> chart.counts()["operation"]
    1
    """

    title: str = ""
    steps: list[ProcessStep] = field(default_factory=list)

    def add(
        self, description: str, activity: str, time: float = 0.0, distance: float = 0.0
    ) -> None:
        self.steps.append(ProcessStep(description, activity, time, distance))

    def counts(self) -> dict[str, int]:
        c = Counter(s.activity for s in self.steps)
        return {a: c.get(a, 0) for a in SYMBOLS}

    def times(self) -> dict[str, float]:
        out = {a: 0.0 for a in SYMBOLS}
        for s in self.steps:
            out[s.activity] += s.time
        return out

    @property
    def total_time(self) -> float:
        return sum(s.time for s in self.steps)

    @property
    def total_distance(self) -> float:
        return sum(s.distance for s in self.steps)

    @property
    def value_added_ratio(self) -> float:
        """Operation time divided by total time (operations are the only value-adding steps)."""
        return self.times()["operation"] / self.total_time if self.total_time > 0 else 0.0

    def compare(self, other: FlowProcessChart) -> dict[str, tuple[float, float, float]]:
        """Present vs proposed summary: ``{item: (present, proposed, saving)}``."""
        out: dict[str, tuple[float, float, float]] = {}
        a, b = self.counts(), other.counts()
        for k in SYMBOLS:
            out[k] = (a[k], b[k], a[k] - b[k])
        out["time"] = (self.total_time, other.total_time, self.total_time - other.total_time)
        out["distance"] = (
            self.total_distance, other.total_distance, self.total_distance - other.total_distance
        )
        return out

    def table(self) -> str:
        rows = [self.title] if self.title else []
        head = f"{'#':>3}  {'Sym':<4}{'Description':<36}{'Time':>8}{'Dist':>8}"
        rows += [head, "-" * len(head)]
        for i, s in enumerate(self.steps, 1):
            rows.append(
                f"{i:>3}  {SYMBOLS[s.activity]:<4}{s.description[:35]:<36}"
                f"{s.time:>8.2f}{s.distance:>8.1f}"
            )
        rows.append("-" * len(head))
        c = self.counts()
        rows.append("  ".join(f"{k}: {v}" for k, v in c.items()))
        rows.append(f"Total time {self.total_time:.2f}, distance {self.total_distance:.1f}")
        return "\n".join(rows)
