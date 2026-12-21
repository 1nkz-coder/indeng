"""Assess a lifting task at origin and destination, then a posture with RULA and REBA."""

from indeng.ergonomics import niosh_lift, reba, risk_category, rula

# Lifting cartons from a pallet (origin) onto a conveyor (destination), metric units
origin = niosh_lift(load=14, h=45, v=20, d=70, a=30, frequency=3, duration="moderate",
                    coupling="fair")
dest = niosh_lift(load=14, h=40, v=90, d=70, a=30, frequency=3, duration="moderate",
                  coupling="fair", v_for_fm=20)
for name, r in (("origin", origin), ("destination", dest)):
    m = ", ".join(f"{k} {v:.2f}" for k, v in r.multipliers().items())
    print(f"{name:<12} RWL {r.rwl:5.1f} kg  LI {r.li:4.2f}  ({risk_category(r.li)})  {m}")

r = rula(upper_arm=4, lower_arm=2, wrist=4, wrist_twist=1, neck=3, trunk=2, legs=1,
         muscle_use_a=0, force_a=2)
print(f"\nRULA score {r.score}, action level {r.action_level}")
e = reba(neck=1, trunk=3, legs=1, upper_arm=6, lower_arm=2, wrist=3, load=1, coupling=1,
         activity=1)
print(f"REBA score {e.score} ({e.risk} risk)")
