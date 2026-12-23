"""Run with python -m unittest test_data."""
import unittest
from generate_data import orders, inventory

class TestSyntheticData(unittest.TestCase):
    def test_order_count_and_unique_ids(self):
        self.assertEqual(len(orders), 360)
        self.assertEqual(len({r["order_id"] for r in orders}), 360)
    def test_quantities(self):
        self.assertTrue(all(0 <= r["fulfilled_qty"] <= r["ordered_qty"] for r in orders))
    def test_inventory(self):
        self.assertEqual(len(inventory), 16)
        self.assertTrue(all(r["reorder_point"] == r["avg_daily_demand"] * r["lead_time_days"] + r["safety_stock"] for r in inventory))
    def test_kpi_invariants(self):
        on_time = sum(r["actual_days"] <= r["promised_days"] for r in orders)
        otif = sum(r["actual_days"] <= r["promised_days"] and r["fulfilled_qty"] == r["ordered_qty"] for r in orders)
        self.assertLessEqual(otif, on_time)
        self.assertLessEqual(on_time, len(orders))
        self.assertLessEqual(sum(r["fulfilled_qty"] for r in orders), sum(r["ordered_qty"] for r in orders))

if __name__ == "__main__":
    unittest.main()
