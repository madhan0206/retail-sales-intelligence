"""Data cleaning and preparation pipeline for the UCI Online Retail dataset.

Reads the raw Excel file, standardizes types and text fields, removes exact
duplicates and invalid/adjustment records, explicitly separates cancelled
invoices (starting with 'C') from valid completed sales, computes Revenue and
date-part helper columns, and exports clean CSV datasets plus a JSON audit log.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from src.config import (
    CANCELLATIONS_CSV,
    CLEANING_SUMMARY_JSON,
    CLEAN_SALES_CSV,
    NON_PRODUCT_CODES,
    PROCESSED_DATA_DIR,
    RAW_EXCEL_PATH,
)


def load_raw_dataset(raw_path: Path = RAW_EXCEL_PATH) -> pd.DataFrame:
    """Load the raw UCI Online Retail Excel dataset."""
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at '{raw_path}'. "
            "Please download 'Online Retail.xlsx' from UCI into data/raw/."
        )
    return pd.read_excel(raw_path)


def clean_retail_data(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, object]]:
    """Clean raw Online Retail transactions and return valid sales, cancellations, and audit summary.

    Handling policy (explicitly documented):
    1. Standardize column whitespace and data types (InvoiceDate -> datetime).
    2. Record initial nulls (CustomerID, Description).
    3. Remove exact duplicate rows.
    4. Flag cancelled invoices where InvoiceNo starts with 'C'.
    5. Flag accounting adjustment invoices where InvoiceNo starts with 'A'.
    6. Separate cancelled invoices with valid positive UnitPrice and negative Quantity
       into a dedicated cancellations dataframe (never silently treated as normal sales).
    7. Remove non-cancelled rows with Quantity <= 0 (inventory adjustments/write-offs)
       and rows with UnitPrice <= 0 (free/zero-price/bad-debt entries).
    8. Fill missing Descriptions with 'Unknown Product' and keep CustomerID nullable
       (flagged via HasCustomerID) so total sales revenue is not artificially truncated.
    9. Compute Revenue, date helper columns, and flag non-merchandise service codes.
    """
    df = raw_df.copy()

    # Track audit metrics directly from real data
    raw_rows = int(len(df))
    raw_null_customer = int(df["CustomerID"].isna().sum())
    raw_null_description = int(df["Description"].isna().sum())
    raw_date_min = str(pd.to_datetime(df["InvoiceDate"], errors="coerce").min())
    raw_date_max = str(pd.to_datetime(df["InvoiceDate"], errors="coerce").max())

    # 1. Standardize text and numeric types
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip()
    df["Country"] = df["Country"].astype(str).str.strip()
    df["Description"] = (
        df["Description"]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")

    # Drop rows with unparseable critical fields (date, quantity, price)
    invalid_parse_mask = (
        df["InvoiceDate"].isna() | df["Quantity"].isna() | df["UnitPrice"].isna()
    )
    invalid_parse_rows = int(invalid_parse_mask.sum())
    df = df.loc[~invalid_parse_mask].copy()
    df["Quantity"] = df["Quantity"].astype(int)

    # 2. Remove exact duplicates
    exact_duplicates = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    # 3. Identify cancelled & accounting-adjustment invoices
    df["IsCancelled"] = df["InvoiceNo"].str.upper().str.startswith("C")
    is_adjustment = df["InvoiceNo"].str.upper().str.startswith("A")
    adjustment_rows = int(is_adjustment.sum())

    # 4. Separate cancelled invoices (returns / cancellations)
    cancelled_raw = df.loc[df["IsCancelled"]].copy()
    # Keep cancelled rows that have negative qty and positive price (genuine return value)
    invalid_cancelled_mask = (cancelled_raw["Quantity"] >= 0) | (cancelled_raw["UnitPrice"] <= 0)
    invalid_cancelled_rows = int(invalid_cancelled_mask.sum())
    cancellations_df = cancelled_raw.loc[~invalid_cancelled_mask].copy()

    # 5. Isolate non-cancelled, non-adjustment rows for sales cleaning
    sales_df = df.loc[(~df["IsCancelled"]) & (~is_adjustment)].copy()

    non_cancelled_non_pos_qty = int((sales_df["Quantity"] <= 0).sum())
    sales_df = sales_df.loc[sales_df["Quantity"] > 0].copy()

    non_pos_price_rows = int((sales_df["UnitPrice"] <= 0).sum())
    sales_df = sales_df.loc[sales_df["UnitPrice"] > 0].copy()

    # 6. Enrich both datasets consistently with shared helper columns
    sales_df = _enrich_transactions(sales_df)
    cancellations_df = _enrich_transactions(cancellations_df)

    # Fill return magnitude column on cancellations for clear reporting
    cancellations_df["ReturnQuantity"] = cancellations_df["Quantity"].abs()
    cancellations_df["ReturnValue"] = cancellations_df["Revenue"].abs()

    # Sort chronologically for clean inspection and time-series queries
    sales_df = sales_df.sort_values(["InvoiceDate", "InvoiceNo", "StockCode"]).reset_index(drop=True)
    cancellations_df = cancellations_df.sort_values(
        ["InvoiceDate", "InvoiceNo", "StockCode"]
    ).reset_index(drop=True)

    summary: Dict[str, object] = {
        "raw_rows": raw_rows,
        "raw_columns": list(raw_df.columns),
        "raw_date_min": raw_date_min,
        "raw_date_max": raw_date_max,
        "raw_null_customer_id": raw_null_customer,
        "raw_null_description": raw_null_description,
        "invalid_parse_rows_removed": invalid_parse_rows,
        "exact_duplicates_removed": exact_duplicates,
        "adjustment_invoices_removed": adjustment_rows,
        "cancelled_rows_detected": int(len(cancelled_raw)),
        "cancelled_rows_with_invalid_qty_or_price": invalid_cancelled_rows,
        "clean_cancellations_rows": int(len(cancellations_df)),
        "clean_cancellations_unique_invoices": int(cancellations_df["InvoiceNo"].nunique()),
        "clean_cancellations_value": round(float(cancellations_df["ReturnValue"].sum()), 2),
        "non_cancelled_non_positive_qty_removed": non_cancelled_non_pos_qty,
        "non_positive_unit_price_removed": non_pos_price_rows,
        "clean_sales_rows": int(len(sales_df)),
        "clean_sales_unique_invoices": int(sales_df["InvoiceNo"].nunique()),
        "clean_sales_unique_customers": int(sales_df.loc[sales_df["HasCustomerID"], "CustomerID"].nunique()),
        "clean_sales_guest_rows": int((~sales_df["HasCustomerID"]).sum()),
        "clean_sales_unique_products": int(sales_df["StockCode"].nunique()),
        "clean_sales_unique_countries": int(sales_df["Country"].nunique()),
        "clean_sales_non_product_fee_rows": int(sales_df["IsNonProductCode"].sum()),
        "clean_sales_total_revenue": round(float(sales_df["Revenue"].sum()), 2),
        "clean_sales_date_min": str(sales_df["InvoiceDate"].min()),
        "clean_sales_date_max": str(sales_df["InvoiceDate"].max()),
    }
    return sales_df, cancellations_df, summary


def _enrich_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Add standardized descriptions, CustomerID flags, Revenue, and date parts."""
    out = df.copy()

    # Fill missing descriptions clearly instead of silently leaving NaN
    out["Description"] = out["Description"].fillna("Unknown Product").astype(str)
    out.loc[out["Description"].str.strip() == "", "Description"] = "Unknown Product"

    # Format CustomerID cleanly as string identifier (empty string / None if guest)
    out["HasCustomerID"] = out["CustomerID"].notna()
    out["CustomerID"] = np.where(
        out["HasCustomerID"],
        out["CustomerID"].fillna(0).astype(np.int64).astype(str),
        "",
    )

    # Calculate transaction line revenue
    out["Revenue"] = (out["Quantity"] * out["UnitPrice"]).round(4)

    # Flag non-merchandise codes (postage, manual entries, bank charges, etc.)
    out["IsNonProductCode"] = out["StockCode"].str.upper().isin(NON_PRODUCT_CODES)

    # Date helper columns for SQL & Pandas aggregations
    out["InvoiceDateStr"] = out["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S")
    out["SaleDate"] = out["InvoiceDate"].dt.strftime("%Y-%m-%d")
    out["Year"] = out["InvoiceDate"].dt.year.astype(int)
    out["Month"] = out["InvoiceDate"].dt.month.astype(int)
    out["YearMonth"] = out["InvoiceDate"].dt.strftime("%Y-%m")
    out["Week"] = out["InvoiceDate"].dt.isocalendar().week.astype(int)
    out["DayOfWeek"] = out["InvoiceDate"].dt.day_name()
    out["Hour"] = out["InvoiceDate"].dt.hour.astype(int)

    # Keep consistent column order
    base_cols = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "InvoiceDateStr",
        "SaleDate",
        "UnitPrice",
        "Revenue",
        "CustomerID",
        "HasCustomerID",
        "Country",
        "IsCancelled",
        "IsNonProductCode",
        "Year",
        "Month",
        "YearMonth",
        "Week",
        "DayOfWeek",
        "Hour",
    ]
    return out[base_cols]


def save_cleaned_outputs(
    sales_df: pd.DataFrame,
    cancellations_df: pd.DataFrame,
    summary: Dict[str, object],
    output_dir: Path = PROCESSED_DATA_DIR,
) -> None:
    """Save cleaned sales CSV, cancellations CSV, and JSON audit summary."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sales_csv = output_dir / CLEAN_SALES_CSV.name
    cancel_csv = output_dir / CANCELLATIONS_CSV.name
    summary_json = output_dir / CLEANING_SUMMARY_JSON.name

    sales_df.to_csv(sales_csv, index=False)
    cancellations_df.to_csv(cancel_csv, index=False)
    with open(summary_json, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)


def run_cleaning_pipeline() -> Dict[str, object]:
    """Execute the end-to-end cleaning pipeline and return the audit summary."""
    raw_df = load_raw_dataset(RAW_EXCEL_PATH)
    sales_df, cancellations_df, summary = clean_retail_data(raw_df)
    save_cleaned_outputs(sales_df, cancellations_df, summary, PROCESSED_DATA_DIR)
    return summary


if __name__ == "__main__":
    audit = run_cleaning_pipeline()
    print("=== Data Cleaning Pipeline Completed ===")
    print(json.dumps(audit, indent=2))
