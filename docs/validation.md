# Validation

Each check below is a test in `tests/`. Where a textbook prints a rounded value, the test allows for that rounding and the note says so.

## Time study

| Check | Source | Result |
|---|---|---|
| Normal time 8.82 min at 125 % = 11.025 min | Stevenson, *Operations Management*, ch. 7, problem 3 | exact |
| 90 min allowance in a 480 min shift = 23.08 % of job time; standard time 13.57 min | Stevenson, problem 3 | within 0.005 min |
| Same allowance as 18.75 % of the workday gives the same 13.57 min | Stevenson, problem 5 | within 0.005 min |
| s = 0.7277 min, ±9 s at 95 %: 91 cycles in all, 75 more than the 16 taken | Stevenson, problem 2 | exact |
| 95 % interval for the mean, 8.46 to 9.18 min | Stevenson, problem 6 | within 0.005 min |
| "40" formula equals the population-sd form of the z formula | algebra | exact |

## Rating and allowances

| Check | Source | Result |
|---|---|---|
| Westinghouse B1, B1, D, A = 1.25; 0.50 min observed gives 0.625 min | levelling table and example (managers-net.com), same table as Freivalds & Niebel | exact |
| All twelve weight-lifted rows of the ILO table (5 lb = 0 % to 70 lb = 22 %) | ILO table in Freivalds & Niebel and Stevenson | exact |
| Lifting 45 lb, standing, slightly awkward, very inadequate light, intermittent very loud noise = 32 % | sum of the published table entries | exact |

The published problem that uses this last combination does not print its answer in the copy checked, so the 32 % is the sum of the table entries, not a textbook answer.

## Work sampling

| Check | Source | Result |
|---|---|---|
| 60 idle in 300 observations: 20 %; ±2 points at 95 % needs 1,237 more | Stevenson, problem 1 | exact |
| 12-entry sample-size table (p = 10 to 50 %, ±5, ±3, ±2 points, 95 %) | fabrico.io work sampling table (NIST/SEMATECH interval) | exact |
| Relative-accuracy formula equals the absolute one with e = s p | algebra | exact |

## Learning curves

| Check | Source | Result |
|---|---|---|
| b = -0.415, -0.322, -0.234, -0.152 for 75, 80, 85, 90 % | Heizer & Render, Table E.2 | within 0.0005 |
| Third unit at 80 % from 100 h = 70.2 h | Heizer & Render, Module E | within 0.05 h |
| 85 %: unit-4 coefficient 0.723, total for 4 units 3.345 | Heizer & Render, Table E.3 | exact value 0.7225 rounds half-up to 0.723 |
| Four tugboats from 125,000 h = 418,125 h; first boat from third = 129,366 h | Heizer & Render, Module E | within 0.02 % (the book multiplies rounded coefficients) |
| 80 %, 100,000 h: 4 units total 314,210 h, average 78,553 h | Chase/Jacobs, Exhibit 4A.1 | within 1 h |
| 38th unit at 80 % from 1,000 h = 310 h; average factors 0.83403 (3), 0.63154 (10), 0.42984 (40) | Krajewski, Supplement I and Table I.1 | within 1e-5 |
| 85 %: unit 12 = 0.5584, total 12 = 8.244; 80 %: total 8 = 5.346 | learning-curve coefficient table | within table rounding |
| Wright model: sum of unit times equals the cumulative total | algebra | exact |

## Worker-machine and incentives

| Check | Source | Result |
|---|---|---|
| Load 25 s, machine 2.75 min, walk 20 s: n' = 4.22, so 4 machines with no machine idle time | published tutorial example | within 0.005 |
| l = 2, m = 15, w = 0.5 min: n' = 6.8 | synchronous servicing calculator example | exact |
| Rowan: $6/h, 60 min allowed, 40 min taken: bonus $1.33, pay $5.33 | OpenTuition ACCA forum, tutor's answer | within $0.005 |
| Rowan bonus never exceeds basic pay; Halsey 50 % and 33 % shares; day rate guaranteed | definitions of the plans | exact |
| 1 TMU = 0.00001 h = 0.0006 min = 0.036 s | MTM definition | exact |

## Not yet checked against a published example

- the t-based iteration in `required_observations(method="t")` (checked only to need at least as many cycles as the z method)
- `best_assignment` cost comparison (checked against the cost formula, not a printed example)
- Taylor differential piece rate and straight piece rate (checked against their definitions)
