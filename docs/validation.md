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

## Line balancing

| Check | Source | Result |
|---|---|---|
| 12-element example, cycle 1.0 min, largest candidate rule: 2-5-1-4 (1.00), 3-6 (0.81), 8-10 (0.98), 7-9 (0.59), 11-12 (0.62), efficiency 80 % | Groover, *Work Systems*; also in published lecture notes | exact, station by station |
| Positional weights of the same 12 elements (3.30, 2.67, 3.00, ...) | hand calculation from the precedence diagram | exact |
| 420 min, 300 units, 9.1 min of work: cycle 1.4 min, at least 7 stations | Stevenson, ch. 6 problem 1 | exact |
| `"exact"` equals the true minimum on 25 random instances | enumeration of every precedence-feasible order | exact |
| Every heuristic gives a feasible balance with no fewer stations than the exact method | same | holds |

The largest candidate rule result is the published one. The ranked positional weight, Kilbridge and Wester and other balances of the same example are checked for feasibility and station count, not against a printed table.

## Layout and location

| Check | Source | Result |
|---|---|---|
| Four departments in a row: total cost 125, swapping 1 and 2 gives 105 | Tompkins et al. pairwise exchange example, as used in course notes | exact |
| Pairwise exchange ends at 90, which enumeration of all 24 layouts confirms is optimal | enumeration | exact |
| CRAFT keeps every department's area, never increases cost, and leaves fixed departments in place | properties of the method | holds |
| Rectilinear median, centre of gravity and Weiszfeld point beat a grid search or SciPy's optimiser on their objectives | independent numerical optimum | within 1e-7 |

## Ergonomics

| Check | Source | Result |
|---|---|---|
| NIOSH example 1 origin (44 lb, H 23, V 15, D 48 in, fair): VM 0.89, DM 0.86, CM 0.95, RWL 16.03 lb, LI 2.74 | NIOSH Applications Manual, worked on the Ergonomics Center worksheet | within 0.005 lb |
| Example 1 destination: VM 0.75, CM 1.00, LI above 3 | NIOSH Applications Manual | exact |
| NIOSH example 2 (35 lb, poor coupling): origin multipliers 0.67, 0.98, 0.93 and RWL 28.0 lb with rounded multipliers; destination RWL 18.1 lb, LI 1.9 | NIOSH Applications Manual | within 0.05 |
| Frequency table spot values, including the V < 75 cm / V ≥ 75 cm split at 9 to 15 lifts/min | Applications Manual, Table 5 | exact |
| RULA worked example: Table A 5, wrist and arm score 7, Table B 3, neck/trunk/leg score 5, RULA 7 | Ergo Plus RULA guide | exact |
| REBA worked example: Table A 2, score A 3, Table B 9, score B 10, Table C 8, REBA 9 (high) | Ergo Plus REBA guide | exact |
| Further REBA look-ups (trunk 5, neck 2, legs 2 = 7; upper arm 3, lower arm 2, wrist 2 = 5; trunk 3, neck 2, legs 2 = 5) | published REBA worksheet guides | exact |

The NIOSH manual's worksheets round each multiplier to two decimals before multiplying. indeng does not round by default, so its RWL can differ from a printed worksheet by a few percent. `round_multipliers=True` reproduces the worksheet arithmetic.

## Production planning

| Check | Source | Result |
|---|---|---|
| Net requirements 0 30 40 0 10 40 30 0 30 55, S $100, H $1: lot-for-lot 7 setups $700; part-period balancing $300 + $190 = $490 | Heizer & Render, lot-sizing example | exact |
| Wagner-Whitin equals the cheapest of all 2^10 order patterns ($455) | enumeration | exact |
| Average-inventory holding convention, S $150, h $2: part-period balancing $1,022 | AUC dynamic lot sizing example | exact |
| Requirements 45 75 105 12 50, h $2, K $200: Silver-Meal 120/117/50, part-period balancing 120/167 | published recitation solution | exact |
| K $80, h $1, r = 25 5 25 30: Silver-Meal lots 30 and 55 | published Silver-Meal example | exact |
| Demand 20 50 10 50 50 10 20 40 20 30, K $100, h $1: lot-for-lot $1,000; two-period orders 70 60 60 60 50 with holding 180 | Liberopoulos lecture (Nahmias data) | exact |
| MRP record, multiples of 50, on hand 20, gross 0 60 0 60 0: net 40 and 50, releases in periods 1 and 3 | MRP example 15.1 in published course slides | exact |
| Jobs A-E (6/8, 2/6, 8/18, 3/15, 9/23): FCFS 15.4 days, 36.4 %, 2.75 jobs, 2.2 days late; SPT 13.0, 43.1 %, 2.32, 1.8; EDD 13.6, 41.2 %, 2.43, 1.2; LPT order E-C-A-D-B, 20.6, 27.2 %, 3.68, 9.6 | Heizer & Render sequencing example | exact |
| A-E 20/30, 30/50, 10/25, 16/80, 18/60: FCFS mean flow time 60, mean lateness 13.8 | published course example | exact |
| Johnson's rule, M1 10 8 12 15 8 and M2 8 10 12 9 16: J2-J5-J3-J4-J1, makespan 63 | NPTEL lecture 15 | exact |
| Johnson's rule, second example: J4, J3, J1, J2, J5 | published example | exact |
| Johnson's two-machine and three-machine results equal the best of all permutations | enumeration | exact |
| Moore-Hodgson gives the fewest late jobs of all permutations | enumeration | exact |

In the Heizer sequencing example, the job data and the LPT order are from the published example. The averages are the textbook's measures (average completion time, utilisation as total job time over total flow time, average number of jobs in the system and average lateness) computed from that data.
