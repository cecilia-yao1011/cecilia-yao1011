# Supply Chain Performance Dashboard

**Version 0.1 — a reproducible portfolio prototype**

## Business problem

An illustrative e-commerce company needs to identify fulfilment and replenishment risks across suppliers, product categories and Australian regions. This dashboard demonstrates how operational records can be translated into actionable metrics.

**All records are synthetic.** They do not represent a real company or commercial performance.

## Run the project

Download this project folder (or clone the repository). Open `index.html` in a modern browser; no backend or JavaScript libraries are required. To regenerate the data and dashboard using Python 3:

```bash
python generate_data.py
```

Open `orders.csv` and `inventory.csv` in Excel to inspect or analyse the input data.

## Features

- Month, category, supplier and region filters for order analysis.
- Order-level on-time delivery, OTIF (on time in full), quantity-weighted fill rate and average delivery time.
- Monthly and supplier performance comparison.
- Inventory snapshot with reorder thresholds, days of stock cover and replenishment priorities.
- Accessible filtering, tables, responsive layout and explicit empty-state handling.

## KPI definitions

| KPI | Definition |
| --- | --- |
| On-time delivery | Orders with actual delivery days no greater than promised days, divided by all selected orders |
| OTIF | Orders that are on time and fully fulfilled, divided by all selected orders |
| Unit fill rate | Total fulfilled units / total ordered units |
| Average delivery days | Mean actual delivery time in days per order |
| Reorder point | Average daily demand × replenishment lead time + safety stock |
| Days cover | On-hand inventory / average daily demand |

Inventory is a fixed snapshot on 30 June 2026; only category and supplier filters apply to it. The reorder threshold is an alert, not a recommended purchase order quantity.

## Initial observations (unfiltered, synthetic data)

Across 360 simulated orders, on-time delivery is 49.7%, OTIF is 45.0%, unit fill rate is 95.8%, and average delivery takes 5.3 days. High fulfilment with low OTIF suggests delivery timeliness merits attention in this example. These figures describe the generated scenario only and should not be treated as real benchmarks.

## File guide

- `generate_data.py` — deterministic synthetic data generator and dashboard builder.
- `orders.csv` — 360 example order records.
- `inventory.csv` — 16 example inventory records.
- `dashboard.template.html` — web interface and KPI calculation source.
- `index.html` — standalone generated dashboard.
- `test_data.py` — unit tests for dataset integrity and KPI invariants.

## Limitations and next steps

The dataset uses one row per order and fixed inventory estimates, without partial-shipment timing, costs, stock movement history or actual company data. The dashboard is a prototype. Future work could add a more realistic multi-line order schema, service-level targets, lead-time uncertainty, stockout cost analysis and a Python/Excel validation report.
