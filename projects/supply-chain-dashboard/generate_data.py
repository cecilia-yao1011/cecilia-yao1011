"""Build a reproducible synthetic supply-chain dataset and a standalone dashboard."""
from pathlib import Path
import csv
import json
import random
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parent
RNG = random.Random(1011)
CATEGORIES = ["Electronics", "Home & Living", "Office Supplies", "Apparel"]
SUPPLIERS = ["Atlas Supply", "Pacific Goods", "Summit Trade", "Harbour Logistics"]
REGIONS = ["VIC", "NSW", "QLD", "WA"]

orders = []
for i in range(360):
    day = date(2026, 1, 1) + timedelta(days=RNG.randrange(181))
    category = RNG.choice(CATEGORIES)
    supplier = RNG.choice(SUPPLIERS)
    region = RNG.choice(REGIONS)
    quantity = RNG.randint(1, 20)
    promised = RNG.randint(2, 6) + (2 if region == "WA" else 0)
    delay = RNG.choices([-2, -1, 0, 1, 2, 3, 5], [8, 17, 35, 16, 12, 8, 4])[0]
    actual = max(1, promised + delay + (1 if supplier == "Summit Trade" else 0))
    fulfilled = quantity if RNG.random() > 0.08 else RNG.randint(0, quantity - 1)
    orders.append(dict(order_id=f"ORD-{i+1:04}", date=day.isoformat(), category=category,
                       supplier=supplier, region=region, ordered_qty=quantity,
                       fulfilled_qty=fulfilled, promised_days=promised, actual_days=actual))
orders.sort(key=lambda r: (r["date"], r["order_id"]))

inventory = []
for i, category in enumerate(CATEGORIES):
    for j, supplier in enumerate(SUPPLIERS):
        daily_demand = RNG.randint(4, 18)
        lead_time = RNG.randint(3, 10)
        safety_stock = RNG.randint(8, 35)
        reorder_point = daily_demand * lead_time + safety_stock
        on_hand = round(reorder_point * RNG.uniform(0.35, 1.9))
        inventory.append(dict(sku=f"SKU-{i+1}{j+1}", category=category, supplier=supplier,
                              on_hand=on_hand, avg_daily_demand=daily_demand, lead_time_days=lead_time,
                              safety_stock=safety_stock, reorder_point=reorder_point))

def write_csv(name, rows):
    with (ROOT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main():
    write_csv("orders.csv", orders)
    write_csv("inventory.csv", inventory)
    data = json.dumps(dict(orders=orders, inventory=inventory), separators=(",", ":"))
    template = (ROOT / "dashboard.template.html").read_text(encoding="utf-8")
    (ROOT / "index.html").write_text(template.replace("__DATA_JSON__", data), encoding="utf-8")
    print(f"Generated {len(orders)} orders and {len(inventory)} inventory records.")

if __name__ == "__main__":
    main()
