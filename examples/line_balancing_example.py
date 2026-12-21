"""Balance Groover's 12-element assembly line with every method and compare."""

from indeng.linebalancing import PrecedenceGraph, balance, theoretical_min_stations

times = {1: .2, 2: .4, 3: .7, 4: .1, 5: .3, 6: .11, 7: .32, 8: .6, 9: .27, 10: .38,
         11: .5, 12: .12}
preds = {3: [1], 4: [1, 2], 5: [2], 6: [3], 7: [3], 8: [3, 4], 9: [6, 7, 8], 10: [5, 8],
         11: [9, 10], 12: [11]}
g = PrecedenceGraph(times, preds)
cycle = 1.0

print(f"Work content {g.total_time:.2f} min, theoretical minimum "
      f"{theoretical_min_stations(g.total_time, cycle)} stations\n")
for method in ("lcr", "kw", "rpw", "followers", "comsoal", "exact"):
    line = balance(g, cycle, method, seed=1)
    print(f"{method:<10} stations {line.n_stations}  largest station {line.max_station_time:.2f}"
          f"  efficiency {line.efficiency:.1%}  smoothness {line.smoothness_index:.3f}")

print("\nRanked positional weight balance:")
print(balance(g, cycle, "rpw").table())
