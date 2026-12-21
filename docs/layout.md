# Layout and location

## Distance-based layout

```python
from indeng.layout import distance_matrix, layout_cost, pairwise_exchange

flow = [[0, 10, 15, 20], [0, 0, 10, 5], [0, 0, 0, 5], [0, 0, 0, 0]]
dist = distance_matrix([[0, 0], [1, 0], [2, 0], [3, 0]])
layout_cost(flow, dist)                 # 125
result = pairwise_exchange(flow, dist)  # steepest descent, local optimum
result.assignment, result.cost, result.history
```

`best_assignment_bruteforce` checks small problems (up to 9 departments) exhaustively.

## CRAFT

Departments are drawn on a grid. CRAFT exchanges equal-area or adjacent departments, keeps each department's area, and stops when no exchange lowers the centroid-to-centroid cost.

```python
import numpy as np
from indeng.layout import BlockLayout, craft

lay = BlockLayout([[0, 0, 1, 1], [0, 0, 1, 1], [2, 2, 3, 3], [2, 2, 3, 3]], cell_size=10)
flow = np.zeros((4, 4)); flow[0, 3] = 50; flow[1, 2] = 1
new, history = craft(lay, flow, fixed=[])
print(new)
```

## Relationship charts

```python
from indeng.layout import total_closeness_rating, corelap, adjacency_score

rel = [["", "A", "E", "U"], ["", "", "I", "X"], ["", "", "", "O"], ["", "", "", ""]]
total_closeness_rating(rel)      # CORELAP weights A=6 ... X=1 by default
order, cells = corelap(rel)      # placement order and grid cells
```

## Single-facility location

```python
from indeng.location import rectilinear_median, centre_of_gravity, weiszfeld, rectilinear_minimax

pts, w = [[2, 2], [10, 3], [4, 9], [8, 8]], [5, 1, 3, 2]
rectilinear_median(pts, w)   # minimises weighted rectilinear distance
centre_of_gravity(pts, w)    # minimises weighted squared distance
weiszfeld(pts, w)            # minimises weighted Euclidean distance
rectilinear_minimax(pts)     # minimises the largest distance
```
