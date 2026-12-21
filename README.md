# indeng

[![CI](https://github.com/1nkz-coder/indeng/actions/workflows/ci.yml/badge.svg)](https://github.com/1nkz-coder/indeng/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/indeng.svg)](https://pypi.org/project/indeng/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25493064.svg)](https://doi.org/10.5281/zenodo.25493064)

Industrial engineering calculations in Python, checked against published worked examples.

indeng covers the core of an industrial engineering course in one package:

| Module | What it does |
|---|---|
| `indeng.workstudy` | Stopwatch time study, Westinghouse rating, ILO allowances, work sampling, learning curves, one operator tending several machines, wage incentive plans, flow process charts |
| `indeng.linebalancing` | Assembly line balancing by largest candidate rule, Kilbridge and Wester, ranked positional weight, most followers, COMSOAL and an exact method; efficiency, balance delay, smoothness index |
| `indeng.layout` | From-to and REL charts, material handling cost, pairwise exchange, CRAFT, CORELAP, adjacency scores |
| `indeng.location` | Single-facility location: rectilinear median, centre of gravity, Weiszfeld (Weber point), minimax |
| `indeng.ergonomics` | Revised NIOSH lifting equation (metric and US units, composite lifting index), RULA and REBA |
| `indeng.planning` | Lot sizing (lot-for-lot, EOQ, POQ, part-period balancing, Silver-Meal, least unit cost, Wagner-Whitin), MRP explosion, job sequencing rules, Moore-Hodgson, Johnson's rule, aggregate planning |

## Install

```bash
pip install indeng
```

Python 3.10 or newer is required. On a Mac use `pip3` if `pip` is not found.

## Examples

Balance an assembly line:

```python
from indeng.linebalancing import PrecedenceGraph, balance

times = {1: .2, 2: .4, 3: .7, 4: .1, 5: .3, 6: .11, 7: .32, 8: .6, 9: .27, 10: .38, 11: .5, 12: .12}
preds = {3: [1], 4: [1, 2], 5: [2], 6: [3], 7: [3], 8: [3, 4], 9: [6, 7, 8], 10: [5, 8],
         11: [9, 10], 12: [11]}
line = balance(PrecedenceGraph(times, preds), cycle=1.0, method="rpw")
print(line.table())
```

Check a lifting task with the NIOSH equation:

```python
from indeng.ergonomics import niosh_lift

lift = niosh_lift(load=12, h=40, v=30, d=60, a=30, frequency=2, duration="moderate",
                  coupling="fair")
print(f"RWL {lift.rwl:.1f} kg, LI {lift.li:.2f}")
```

Compare lot-sizing rules:

```python
from indeng.planning import compare_methods

for plan in compare_methods([0, 30, 40, 0, 10, 40, 30, 0, 30, 55], setup_cost=100, holding_cost=1):
    print(f"{plan.method:<24}{plan.total_cost:>8.0f}")
```

Standard time from a time study:

```python
from indeng.workstudy import Element, TimeStudy, ilo_allowance, westinghouse_factor

rating = westinghouse_factor(skill="C1", effort="C2", conditions="D", consistency="C")
allow = ilo_allowance(standing=True, weight_kg=9, light="well_below")
study = TimeStudy(
    elements=[
        Element("Pick up casting", [0.12, 0.11, 0.13, 0.12], rating=rating),
        Element("Drill (machine)", [0.48, 0.48, 0.49, 0.48], machine=True),
    ],
    allowance=allow.fraction,
)
print(study.compute().table())
```

More worked scripts are in [`examples/`](examples).

## Validation

Each function is tested, most of them against numbers printed in a textbook, a published solution or the NIOSH Applications Manual. Among them:

- Groover's 12-element line balancing example, station by station
- NIOSH lifting examples 1 and 2, and the published RULA and REBA worksheets
- Heizer and Render's lot-sizing and sequencing examples, Stevenson's time study and work sampling problems, and the Tompkins pairwise exchange example

Heuristics are also checked against exact answers found by enumeration. The full list, with the few places where a textbook rounds differently, is in [docs/validation.md](docs/validation.md).

```bash
pip install -e ".[dev]"
pytest
```

## Documentation

https://1nkz-coder.github.io/indeng

## Citing

If you use indeng in teaching or research, please cite it:

> Brakohiapa, A. K. (2026). *indeng: industrial engineering calculations in Python* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25493064

The same details are in `CITATION.cff`.

## Licence

MIT. Copyright (c) 2026 Brakohiapa Amoako Kofi.
