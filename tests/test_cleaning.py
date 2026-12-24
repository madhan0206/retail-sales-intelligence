"""Unit tests for src/data_cleaning.py."""

import unittest

import pandas as pd

from src.data_cleaning import clean_retail_data


class TestDataCleaning(unittest.TestCase):
    def _sample_raw_df(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                # Normal sale
                {
                    "InvoiceNo": "500001",
                    "StockCode": "22423",
                    "Description": "REGENCY CAKESTAND 3 TIER",
                    "Quantity": 2,
                    "InvoiceDate": "2011-05-01 10:15:00",
                    "UnitPrice": 12.75,
                    "CustomerID": 12345.0,
                    "Country": "United Kingdom",
                },
                # Exact duplicate of above (should be removed)
                {
                    "InvoiceNo": "500001",
                    "StockCode": "22423",
                    "Description": "REGENCY CAKESTAND 3 TIER",
                    "Quantity": 2,
                    "InvoiceDate": "2011-05-01 10:15:00",
                    "UnitPrice": 12.75,
                    "CustomerID": 12345.0,
                    "Country": "United Kingdom",
                },
                # Guest checkout with missing Description & CustomerID (kept in sales)
                {
                    "InvoiceNo": "500002",
                    "StockCode": "85123A",
                    "Description": None,
                    "Quantity": 3,
                    "InvoiceDate": "2011-05-02 11:00:00",
                    "UnitPrice": 2.50,
                    "CustomerID": None,
                    "Country": "France",
                },
                # Cancelled invoice (separated into cancellations_df)
                {
                    "InvoiceNo": "C500003",
                    "StockCode": "22423",
                    "Description": "REGENCY CAKESTAND 3 TIER",
                    "Quantity": -1,
                    "InvoiceDate": "2011-05-03 14:20:00",
                    "UnitPrice": 12.75,
                    "CustomerID": 12345.0,
                    "Country": "United Kingdom",
                },
                # Bad-debt accounting adjustment (removed)
                {
                    "InvoiceNo": "A500004",
                    "StockCode": "B",
                    "Description": "Adjust bad debt",
                    "Quantity": 1,
                    "InvoiceDate": "2011-05-04 09:00:00",
                    "UnitPrice": -500.0,
                    "CustomerID": None,
                    "Country": "United Kingdom",
                },
                # Non-cancelled negative quantity (removed)
                {
                    "InvoiceNo": "500005",
                    "StockCode": "21777",
                    "Description": None,
                    "Quantity": -5,
                    "InvoiceDate": "2011-05-04 12:00:00",
                    "UnitPrice": 0.0,
                    "CustomerID": None,
                    "Country": "United Kingdom",
                },
                # Zero-price promotional row (removed)
                {
                    "InvoiceNo": "500006",
                    "StockCode": "21000",
                    "Description": "FREE SAMPLE",
                    "Quantity": 1,
                    "InvoiceDate": "2011-05-05 15:00:00",
                    "UnitPrice": 0.0,
                    "CustomerID": 12345.0,
                    "Country": "United Kingdom",
                },
                # Non-merchandise fee row (kept in sales but flagged IsNonProductCode=True)
                {
                    "InvoiceNo": "500007",
                    "StockCode": "POST",
                    "Description": "POSTAGE",
                    "Quantity": 1,
                    "InvoiceDate": "2011-05-05 16:00:00",
                    "UnitPrice": 18.00,
                    "CustomerID": 67890.0,
                    "Country": "France",
                },
            ]
        )

    def test_cleaning_separates_cancellations_and_removes_invalid_rows(self) -> None:
        raw_df = self._sample_raw_df()
        sales_df, cancels_df, summary = clean_retail_data(raw_df)

        self.assertEqual(summary["raw_rows"], 8)
        self.assertEqual(summary["exact_duplicates_removed"], 1)
        self.assertEqual(summary["adjustment_invoices_removed"], 1)
        self.assertEqual(summary["clean_cancellations_rows"], 1)
        self.assertEqual(summary["non_cancelled_non_positive_qty_removed"], 1)
        self.assertEqual(summary["non_positive_unit_price_removed"], 1)
        self.assertEqual(len(sales_df), 3)
        self.assertEqual(len(cancels_df), 1)

    def test_revenue_and_flags(self) -> None:
        sales_df, cancels_df, _ = clean_retail_data(self._sample_raw_df())
        # 2*12.75 + 3*2.50 + 1*18.00 = 25.50 + 7.50 + 18.00 = 51.00
        self.assertAlmostEqual(float(sales_df["Revenue"].sum()), 51.00, places=2)
        # Missing description filled
        guest_row = sales_df.loc[sales_df["InvoiceNo"] == "500002"].iloc[0]
        self.assertEqual(guest_row["Description"], "Unknown Product")
        self.assertFalse(bool(guest_row["HasCustomerID"]))
        # Postage flagged
        post_row = sales_df.loc[sales_df["StockCode"] == "POST"].iloc[0]
        self.assertTrue(bool(post_row["IsNonProductCode"]))
        # Cancellation return value positive magnitude
        self.assertAlmostEqual(float(cancels_df.iloc[0]["ReturnValue"]), 12.75, places=2)
        self.assertEqual(int(cancels_df.iloc[0]["ReturnQuantity"]), 1)


if __name__ == "__main__":
    unittest.main()
