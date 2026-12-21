"""ILO recommended allowances.

Percentages from the International Labour Office table as reproduced in
Freivalds & Niebel, *Niebel's Methods, Standards, and Work Design* (Table
"ILO recommended allowances"), and in Stevenson's *Operations Management*.
The allowances are percentages of normal time and are added together.

Use :func:`ilo_allowance` to build a total, then pass ``total / 100`` to
:func:`indeng.workstudy.standard_time` with ``basis="job"``.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field

__all__ = ["ILO_TABLE", "ILO_WEIGHT_LIFTED_LB", "AllowanceBreakdown", "ilo_allowance"]

LB_PER_KG = 2.2046226218

#: Weight lifted (lb) -> allowance (%)
ILO_WEIGHT_LIFTED_LB: dict[float, float] = {
    5: 0, 10: 1, 15: 2, 20: 3, 25: 4, 30: 5, 35: 7, 40: 9, 45: 11, 50: 13, 60: 17, 70: 22,
}

ILO_TABLE: dict[str, dict[str, float]] = {
    "constant": {"personal": 5, "basic_fatigue": 4},
    "standing": {"no": 0, "yes": 2},
    "position": {"normal": 0, "slightly_awkward": 0, "awkward": 2, "very_awkward": 7},
    "light": {"adequate": 0, "slightly_below": 0, "well_below": 2, "very_inadequate": 5},
    "attention": {"normal": 0, "fairly_fine": 0, "fine": 2, "very_fine": 5},
    "noise": {
        "quiet": 0, "continuous": 0, "intermittent_loud": 2,
        "intermittent_very_loud": 5, "high_pitched_loud": 5,
    },
    "mental_strain": {"none": 0, "fairly_complex": 1, "complex": 4, "very_complex": 8},
    "monotony": {"low": 0, "medium": 1, "high": 4},
    "tediousness": {"none": 0, "rather_tedious": 0, "tedious": 2, "very_tedious": 5},
}


@dataclass
class AllowanceBreakdown:
    """Itemised allowance in percent of normal time."""

    items: dict[str, float] = field(default_factory=dict)

    @property
    def total(self) -> float:
        """Total allowance in percent."""
        return float(sum(self.items.values()))

    @property
    def fraction(self) -> float:
        """Total allowance as a fraction (for :func:`standard_time`)."""
        return self.total / 100.0

    def table(self) -> str:
        rows = [f"{k:<24}{v:>6.1f} %" for k, v in self.items.items()]
        rows.append(f"{'Total':<24}{self.total:>6.1f} %")
        return "\n".join(rows)


def _choice(group: str, value: str) -> float:
    options = ILO_TABLE[group]
    key = value.strip().lower().replace(" ", "_").replace("-", "_")
    if key not in options:
        raise ValueError(f"unknown {group} level {value!r}; choose from {sorted(options)}")
    return options[key]


def weight_lifted_allowance(
    weight_lb: float = 0.0, weight_kg: float | None = None, rounding: str = "up"
) -> float:
    """Allowance (%) for weight lifted, pulled or pushed.

    The table is given at 5 lb steps up to 50 lb, then 60 and 70 lb. Weights
    between rows are rounded up to the next row (``rounding="up"``, the
    conservative reading of the table) or linearly interpolated
    (``rounding="interpolate"``). Weights above 70 lb are outside the table.
    """
    if weight_kg is not None:
        weight_lb = weight_kg * LB_PER_KG
    if weight_lb < 0:
        raise ValueError("weight must be non-negative")
    keys = sorted(ILO_WEIGHT_LIFTED_LB)
    if weight_lb <= keys[0]:
        return 0.0
    if weight_lb > keys[-1] + 1e-9:
        raise ValueError("the ILO table only covers weights up to 70 lb (31.8 kg)")
    i = bisect.bisect_left(keys, weight_lb - 1e-9)
    hi = keys[i]
    if rounding == "up" or abs(hi - weight_lb) < 1e-9:
        return float(ILO_WEIGHT_LIFTED_LB[hi])
    if rounding == "interpolate":
        lo = keys[i - 1]
        a, b = ILO_WEIGHT_LIFTED_LB[lo], ILO_WEIGHT_LIFTED_LB[hi]
        return float(a + (b - a) * (weight_lb - lo) / (hi - lo))
    raise ValueError("rounding must be 'up' or 'interpolate'")


def ilo_allowance(
    standing: bool = False,
    position: str = "normal",
    weight_lb: float = 0.0,
    weight_kg: float | None = None,
    light: str = "adequate",
    atmosphere: float = 0.0,
    attention: str = "normal",
    noise: str = "quiet",
    mental_strain: str = "none",
    monotony: str = "low",
    tediousness: str = "none",
    include_constant: bool = True,
    weight_rounding: str = "up",
) -> AllowanceBreakdown:
    """Total ILO allowance for a set of working conditions.

    Parameters
    ----------
    standing
        ``True`` if the work is done standing (+2 %).
    position
        ``normal``, ``slightly_awkward`` (0), ``awkward`` (bending, 2) or
        ``very_awkward`` (lying, stretching, 7).
    weight_lb, weight_kg
        Weight lifted, pulled or pushed (give one).
    light
        ``adequate``, ``slightly_below`` (0), ``well_below`` (2) or
        ``very_inadequate`` (5).
    atmosphere
        Heat and humidity allowance, 0 to 10 % (variable in the table).
    attention
        ``normal``, ``fairly_fine`` (0), ``fine`` (2) or ``very_fine`` (5).
    noise
        ``quiet``, ``continuous`` (0), ``intermittent_loud`` (2),
        ``intermittent_very_loud`` (5) or ``high_pitched_loud`` (5).
    mental_strain
        ``none``, ``fairly_complex`` (1), ``complex`` (4) or ``very_complex`` (8).
    monotony
        ``low`` (0), ``medium`` (1) or ``high`` (4).
    tediousness
        ``none``, ``rather_tedious`` (0), ``tedious`` (2) or ``very_tedious`` (5).
    include_constant
        Include the constant personal (5 %) and basic fatigue (4 %) allowances.
    """
    if not 0 <= atmosphere <= 10:
        raise ValueError("atmosphere allowance must be between 0 and 10 %")
    items: dict[str, float] = {}
    if include_constant:
        items["personal"] = ILO_TABLE["constant"]["personal"]
        items["basic fatigue"] = ILO_TABLE["constant"]["basic_fatigue"]
    items["standing"] = 2.0 if standing else 0.0
    items["abnormal position"] = _choice("position", position)
    items["weight lifted"] = weight_lifted_allowance(weight_lb, weight_kg, weight_rounding)
    items["bad light"] = _choice("light", light)
    items["atmospheric conditions"] = float(atmosphere)
    items["close attention"] = _choice("attention", attention)
    items["noise"] = _choice("noise", noise)
    items["mental strain"] = _choice("mental_strain", mental_strain)
    items["monotony"] = _choice("monotony", monotony)
    items["tediousness"] = _choice("tediousness", tediousness)
    return AllowanceBreakdown({k: float(v) for k, v in items.items()})
