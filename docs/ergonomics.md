# Ergonomics

## Revised NIOSH lifting equation

```python
from indeng.ergonomics import niosh_lift, composite_lifting_index, risk_category

lift = niosh_lift(load=12, h=40, v=30, d=60, a=30, frequency=2,
                  duration="moderate", coupling="fair")          # metric: kg and cm
lift.rwl, lift.li, lift.multipliers(), risk_category(lift.li)

us = niosh_lift(44, h=23, v=15, d=48, coupling="fair", units="us")   # lb and inches
```

Evaluate both the origin and the destination when the lift needs significant control at the destination; pass `v_for_fm` (the origin height) when scoring the destination. `round_multipliers=True` rounds the multipliers to two decimals as the NIOSH worksheets do. `composite_lifting_index` combines several lifting tasks.

## RULA

```python
from indeng.ergonomics import rula, upper_arm_score, wrist_score

ua = upper_arm_score(flexion=60, abducted=True)    # 4
r = rula(upper_arm=ua, lower_arm=2, wrist=wrist_score(20, deviated=True), wrist_twist=1,
         neck=3, trunk=2, legs=1, muscle_use_a=0, force_a=2)
r.score, r.action_level
```

## REBA

```python
from indeng.ergonomics import reba, load_score

r = reba(neck=1, trunk=3, legs=1, upper_arm=6, lower_arm=2, wrist=3,
         load=load_score(7), coupling=1, activity=1)
r.score, r.risk
```

These tools screen for risk. They don't replace an assessment by a qualified ergonomist.
