"""indeng: industrial engineering calculations in Python.

Subpackages and modules
-----------------------
workstudy
    Method study and work measurement: time study, rating, ILO allowances,
    work sampling, learning curves, worker-machine charts, incentive plans.
linebalancing
    Assembly line balancing (LCR, Kilbridge-Wester, RPW, COMSOAL, exact).
layout
    From-to and REL charts, pairwise exchange, CRAFT, CORELAP.
location
    Single-facility location (rectilinear median, centre of gravity, Weber).
ergonomics
    Revised NIOSH lifting equation, RULA and REBA.
planning
    Lot sizing, MRP, job sequencing and aggregate planning.
"""

from indeng import ergonomics, layout, linebalancing, location, planning, workstudy

__version__ = "1.0.0"
__all__ = [
    "ergonomics", "layout", "linebalancing", "location", "planning", "workstudy", "__version__",
]
