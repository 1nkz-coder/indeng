# Line balancing

```python
from indeng.linebalancing import PrecedenceGraph, balance, cycle_time, theoretical_min_stations

g = PrecedenceGraph(
    times={"A": 10, "B": 11, "C": 5, "D": 4, "E": 12, "F": 3, "G": 7, "H": 11, "I": 3},
    predecessors={"B": ["A"], "C": ["B"], "D": ["B"], "E": ["A"], "F": ["C", "D"],
                  "G": ["F"], "H": ["E"], "I": ["G", "H"]},
)
c = cycle_time(available_time=480, demand=40)        # 12 min
theoretical_min_stations(g.total_time, c)
line = balance(g, c, method="followers")
print(line.table())
line.efficiency, line.balance_delay, line.smoothness_index
```

Methods:

- `"lcr"`: largest candidate rule (longest task first)
- `"kw"`: Kilbridge and Wester columns, longest task first within a column
- `"rpw"`: ranked positional weight (task time plus all following task times)
- `"followers"`: most following tasks, ties by positional weight
- `"shortest"`: shortest task first
- `"comsoal"`: random feasible sequences, best of `trials` (set `seed` to repeat a run)
- `"exact"`: minimum number of stations by dynamic programming, up to 25 tasks

All list methods use the same rule to fill stations: take the first task in the priority list whose predecessors are done and whose time fits. `g.positional_weights()`, `g.follower_counts()` and `g.columns()` give the values behind each list.
