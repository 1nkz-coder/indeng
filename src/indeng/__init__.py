"""indeng: industrial engineering calculations in Python.

Subpackages
-----------
workstudy
    Method study and work measurement: stopwatch time study, performance
    rating, ILO allowances, work sampling, learning curves, worker-machine
    relationships, wage incentive plans and predetermined time units.
"""

from indeng import workstudy

__version__ = "0.1.0.dev0"
__all__ = ["workstudy", "__version__"]
