"""Two-level MRP for a table, then compare lot-sizing rules for the legs."""

from indeng.planning import Item, compare_methods, mrp

items = [
    Item("Table", lead_time=1, components={"Leg": 4, "Top": 1}),
    Item("Leg", lead_time=2, on_hand=40),
    Item("Top", lead_time=1, on_hand=5, scheduled_receipts={2: 5}),
]
records = mrp(items, {"Table": [0, 0, 10, 0, 15, 0, 20, 0]})
for rec in records.values():
    print(rec.table(), "\n")

print("Lot sizing for the leg net requirements (setup 60, holding 0.5 per leg per week):")
for plan in compare_methods(records["Leg"].net, setup_cost=60, holding_cost=0.5):
    print(f"  {plan.method:<24} setups {plan.n_setups}  total {plan.total_cost:8.2f}")
