# indeng

Industrial engineering calculations in Python, checked against published worked examples.

The first module, `indeng.workstudy`, covers method study and work measurement as it is taught in industrial engineering and operations management courses:

- stopwatch time study: element times from continuous readings, normal and standard time, how many cycles to time, confidence intervals
- performance rating with the Westinghouse levelling table, and synthetic rating
- ILO recommended allowances, item by item
- work sampling: sample size (absolute or relative accuracy), control limits, standard time, random observation schedules
- learning curves, with both the unit (Crawford) and cumulative-average (Wright) models
- one operator tending several machines (synchronous servicing), with cost per unit
- wage incentive plans: standard hour, Halsey, Rowan, piece rate, Taylor differential
- flow process charts and MTM time units

Line balancing, facility layout, ergonomics (NIOSH lifting equation, RULA, REBA) and production planning are planned next.

## Install

```bash
pip install indeng
```

Until the first release is on PyPI, install from GitHub:

```bash
pip install git+https://github.com/1nkz-coder/indeng.git
```

Python 3.10 or newer is required.

## Example

```python
from indeng.workstudy import Element, TimeStudy, ilo_allowance, westinghouse_factor

rating = westinghouse_factor(skill="C1", effort="C2", conditions="D", consistency="C")
allow = ilo_allowance(standing=True, weight_kg=9, light="well_below")

study = TimeStudy(
    elements=[
        Element("Pick up casting", [0.12, 0.11, 0.13, 0.12], rating=rating),
        Element("Clamp in fixture", [0.21, 0.20, 0.22, 0.21], rating=rating),
        Element("Drill (machine)", [0.48, 0.48, 0.49, 0.48], machine=True),
        Element("Change drill", [1.6], rating=rating, frequency=1 / 25),
    ],
    allowance=allow.fraction,
)
result = study.compute()
print(result.table())
print(f"Standard output: {result.output_per_hour():.1f} pieces per hour")
```

The two allowance conventions found in textbooks are both supported. `basis="job"` gives `ST = NT (1 + A)` (Freivalds and Niebel, Groover); `basis="workday"` gives `ST = NT / (1 - A)` (Stevenson, Heizer and Render).

## Validation

Every function is tested, most of them against numbers printed in a textbook or a published solution: the Stevenson time study and work sampling problems, the Heizer and Render, Chase and Krajewski learning curve examples, the Westinghouse and ILO tables as reproduced in Freivalds and Niebel, and published synchronous servicing and Rowan plan examples. The sources and the few places where a textbook rounds differently are listed in [docs/validation.md](docs/validation.md).

```bash
pip install -e ".[dev]"
pytest
```

## Citing

If you use indeng in teaching or research, please cite it using the details in `CITATION.cff`.

## Licence

MIT. Copyright (c) 2026 Brakohiapa Amoako Kofi.
