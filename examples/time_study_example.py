"""Standard time for a drilling operation, from stopwatch readings to output per hour."""

from indeng.workstudy import (
    Element,
    TimeStudy,
    elemental_times_from_continuous,
    ilo_allowance,
    required_observations,
    westinghouse_factor,
)

# Continuous readings (min) for four elements over five cycles
readings = [
    0.12, 0.33, 0.81, 0.93,
    1.05, 1.25, 1.74, 1.87,
    1.99, 2.21, 2.69, 2.81,
    2.93, 3.14, 3.62, 3.75,
    3.86, 4.07, 4.56, 4.68,
]
t = elemental_times_from_continuous(readings).reshape(5, 4)
names = ["Pick up casting", "Clamp in fixture", "Drill (machine)", "Unclamp and aside"]

rating = westinghouse_factor(skill="C1", effort="C2", conditions="D", consistency="C")
allow = ilo_allowance(standing=True, weight_kg=9, light="well_below")
print(allow.table(), "\n")

elements = [
    Element(name, t[:, i], rating=rating, machine=(name == "Drill (machine)"))
    for i, name in enumerate(names)
]
elements.append(Element("Change drill", [1.6], rating=rating, frequency=1 / 25))

result = TimeStudy(elements, allowance=allow.fraction).compute()
print(result.table())
print(f"\nStandard output: {result.output_per_hour():.1f} pieces per hour")

for i, name in enumerate(names):
    n = required_observations(t[:, i], accuracy=0.05, confidence=0.95)
    print(f"Cycles needed for {name!r} (+/-5 %, 95 %): {n}")
