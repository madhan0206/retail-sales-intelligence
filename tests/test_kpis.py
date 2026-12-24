"""Unit tests for src/kpi_calculations.py."""

import unittest

import pandas as pd

from src.kpi_calculations import (
    calculate_executive_kpis,
    calculate_growth_pct,
    calculate_latest_month_growth,
)


class TestKPICalculations(unittest.TestCase):
    def _sample_sales(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "InvoiceNo": "1001",
                    "StockCode": "A1",
                    "Quantity": 2,
                    "Revenue": 100.0,
                    "CustomerID": "C1",
                    "HasCustomerID": True,
                    "Country": "United Kingdom",
                    "YearMonth": "2011-01",
                },
                {
                    "InvoiceNo": "1001",
                    "StockCode": "A2",
                    "Quantity": 1,
                    "Revenue": 50.0,
                    "CustomerID": "C1",
                    "HasCustomerID": True,
                    "Country": "United Kingdom",
                    "YearMonth": "2011-01",
                },
                {
                    "InvoiceNo": "1002",
                    "StockCode": "A1",
                    "Quantity": 3,
                    "Revenue": 150.0,
                    "CustomerID": "",
                    "HasCustomerID": False,
                    "Country": "France",
                    "YearMonth": "2011-02",
                },
            ]
        )

    def _sample_cancels(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "InvoiceNo": "C2001",
                    "ReturnValue": 30.0,
                }
            ]
        )

    def test_executive_kpis(self) -> None:
        kpis = calculate_executive_kpis(self._sample_sales(), self._sample_cancels())
        self.assertAlmostEqual(kpis["total_revenue"], 300.0)
        self.assertEqual(kpis["total_orders"], 2)
        self.assertEqual(kpis["total_customers"], 1)  # Guest excluded from customer count
        self.assertEqual(kpis["guest_rows"], 1)
        self.assertEqual(kpis["total_products"], 2)
        self.assertEqual(kpis["total_quantity"], 6)
        self.assertAlmostEqual(kpis["average_order_value"], 150.0)
        self.assertEqual(kpis["cancelled_orders"], 1)
        self.assertAlmostEqual(kpis["return_value"], 30.0)
        self.assertAlmostEqual(kpis["net_revenue_after_returns"], 270.0)
        self.assertAlmostEqual(kpis["cancellation_rate_pct"], 33.33, places=2)

    def test_empty_dataframe(self) -> None:
        empty = pd.DataFrame()
        kpis = calculate_executive_kpis(empty, empty)
        self.assertEqual(kpis["total_revenue"], 0.0)
        self.assertEqual(kpis["total_orders"], 0)
        self.assertEqual(kpis["average_order_value"], 0.0)

    def test_growth_pct_and_mom(self) -> None:
        self.assertAlmostEqual(calculate_growth_pct(150.0, 100.0), 50.0)
        self.assertAlmostEqual(calculate_growth_pct(80.0, 100.0), -20.0)
        self.assertIsNone(calculate_growth_pct(100.0, 0.0))

        mom = calculate_latest_month_growth(self._sample_sales())
        self.assertEqual(mom["previous_month"], "2011-01")
        self.assertEqual(mom["current_month"], "2011-02")
        self.assertAlmostEqual(mom["growth_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
