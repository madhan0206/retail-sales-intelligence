"""Unit tests for src/data_analysis.py, src/report_generator.py, and SQLite DB."""

import unittest

import pandas as pd

from src.config import DB_PATH
from src.data_analysis import (
    apply_filters,
    generate_business_insights,
    get_cancellations_by_product,
    get_country_performance,
    get_customer_summary,
    get_product_performance,
    get_sales_trend,
    simulate_discount,
)
from src.database import list_tables, run_query
from src.report_generator import export_filtered_csv, generate_pdf_report


class TestDataAnalysisAndReports(unittest.TestCase):
    def _sample_sales(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "InvoiceNo": "1001",
                    "StockCode": "P1",
                    "Description": "Widget A",
                    "Quantity": 2,
                    "InvoiceDate": pd.Timestamp("2011-01-10 10:00:00"),
                    "SaleDate": "2011-01-10",
                    "UnitPrice": 50.0,
                    "Revenue": 100.0,
                    "CustomerID": "C1",
                    "HasCustomerID": True,
                    "Country": "United Kingdom",
                    "IsNonProductCode": False,
                    "Year": 2011,
                    "Month": 1,
                    "YearMonth": "2011-01",
                    "DayOfWeek": "Monday",
                    "Hour": 10,
                },
                {
                    "InvoiceNo": "1002",
                    "StockCode": "P2",
                    "Description": "Widget B",
                    "Quantity": 4,
                    "InvoiceDate": pd.Timestamp("2011-02-14 14:00:00"),
                    "SaleDate": "2011-02-14",
                    "UnitPrice": 25.0,
                    "Revenue": 100.0,
                    "CustomerID": "C1",
                    "HasCustomerID": True,
                    "Country": "United Kingdom",
                    "IsNonProductCode": False,
                    "Year": 2011,
                    "Month": 2,
                    "YearMonth": "2011-02",
                    "DayOfWeek": "Monday",
                    "Hour": 14,
                },
                {
                    "InvoiceNo": "1003",
                    "StockCode": "POST",
                    "Description": "POSTAGE",
                    "Quantity": 1,
                    "InvoiceDate": pd.Timestamp("2011-02-20 12:00:00"),
                    "SaleDate": "2011-02-20",
                    "UnitPrice": 20.0,
                    "Revenue": 20.0,
                    "CustomerID": "C2",
                    "HasCustomerID": True,
                    "Country": "Germany",
                    "IsNonProductCode": True,
                    "Year": 2011,
                    "Month": 2,
                    "YearMonth": "2011-02",
                    "DayOfWeek": "Sunday",
                    "Hour": 12,
                },
            ]
        )

    def _sample_cancels(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "InvoiceNo": "C2001",
                    "StockCode": "P1",
                    "Description": "Widget A",
                    "ReturnQuantity": 1,
                    "ReturnValue": 50.0,
                    "SaleDate": "2011-02-21",
                    "Country": "United Kingdom",
                    "IsNonProductCode": False,
                }
            ]
        )

    def test_apply_filters(self) -> None:
        df = self._sample_sales()
        filtered = apply_filters(
            df,
            start_date=pd.Timestamp("2011-02-01"),
            end_date=pd.Timestamp("2011-02-28"),
            countries=["Germany"],
            exclude_non_product_codes=False,
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered.iloc[0]["Country"], "Germany")

        merch_only = apply_filters(df, exclude_non_product_codes=True)
        self.assertEqual(len(merch_only), 2)

    def test_sales_trends_and_products(self) -> None:
        df = self._sample_sales()
        monthly = get_sales_trend(df, "Monthly")
        self.assertEqual(len(monthly), 2)
        self.assertAlmostEqual(float(monthly["Revenue"].sum()), 220.0)

        prods = get_product_performance(df, merchandise_only=True)
        self.assertEqual(len(prods), 2)
        self.assertAlmostEqual(float(prods["RevenueSharePct"].sum()), 100.0, places=1)

        cancels_top = get_cancellations_by_product(self._sample_cancels())
        self.assertEqual(len(cancels_top), 1)
        self.assertAlmostEqual(float(cancels_top.iloc[0]["ReturnValue"]), 50.0)

    def test_customers_and_countries(self) -> None:
        df = self._sample_sales()
        cust = get_customer_summary(df)
        self.assertEqual(len(cust), 2)
        c1 = cust.loc[cust["CustomerID"] == "C1"].iloc[0]
        self.assertEqual(c1["CustomerType"], "Repeat")

        countries = get_country_performance(df)
        self.assertEqual(countries.iloc[0]["Country"], "United Kingdom")
        self.assertAlmostEqual(float(countries["RevenueSharePct"].sum()), 100.0, places=1)

    def test_insights_and_simulator(self) -> None:
        df = self._sample_sales()
        cancels = self._sample_cancels()
        insights = generate_business_insights(df, cancels)
        self.assertGreaterEqual(len(insights), 4)

        summary, sim_df = simulate_discount(df, discount_pct=10.0, volume_lift_pct=0.0)
        self.assertAlmostEqual(summary["original_revenue"], 220.0)
        self.assertAlmostEqual(summary["simulated_revenue"], 198.0)
        self.assertAlmostEqual(summary["revenue_difference"], -22.0)
        self.assertEqual(len(sim_df), 2)

        with self.assertRaises(ValueError):
            simulate_discount(df, discount_pct=150.0)

    def test_csv_and_pdf_exports(self) -> None:
        df = self._sample_sales()
        cancels = self._sample_cancels()
        csv_bytes = export_filtered_csv(df)
        self.assertIn(b"InvoiceNo", csv_bytes)
        self.assertIn(b"Widget A", csv_bytes)

        filter_info = {
            "start_date": "2011-01-10",
            "end_date": "2011-02-20",
            "countries": ["All Countries"],
            "exclude_non_product_codes": False,
        }
        pdf_bytes = generate_pdf_report(df, cancels, filter_info)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 5000)

    def test_sqlite_database_integrity(self) -> None:
        if not DB_PATH.exists():
            self.skipTest("SQLite DB not built yet")
        tables = list_tables(DB_PATH)
        self.assertIn("transactions_clean", tables)
        self.assertIn("transactions_cancelled", tables)
        self.assertIn("cleaning_audit", tables)

        res = run_query("SELECT COUNT(*) AS cnt, ROUND(SUM(Revenue), 2) AS rev FROM transactions_clean")
        self.assertEqual(int(res.iloc[0]["cnt"]), 524877)
        self.assertAlmostEqual(float(res.iloc[0]["rev"]), 10631048.74, places=2)


if __name__ == "__main__":
    unittest.main()
