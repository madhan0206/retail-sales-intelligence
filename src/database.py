"""SQLite database creation, data loading, and query execution utilities."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.config import (
    CANCELLATIONS_CSV,
    CLEANING_SUMMARY_JSON,
    CLEAN_SALES_CSV,
    DB_PATH,
    SCHEMA_SQL_PATH,
)


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection to the project database."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def build_database(
    sales_csv: Path = CLEAN_SALES_CSV,
    cancellations_csv: Path = CANCELLATIONS_CSV,
    summary_json: Path = CLEANING_SUMMARY_JSON,
    schema_path: Path = SCHEMA_SQL_PATH,
    db_path: Path = DB_PATH,
) -> Dict[str, int]:
    """Create the SQLite schema and load cleaned sales, cancellations, and audit metadata."""
    if not sales_csv.exists():
        raise FileNotFoundError(f"Cleaned sales CSV not found: {sales_csv}")
    if not cancellations_csv.exists():
        raise FileNotFoundError(f"Cancellations CSV not found: {cancellations_csv}")
    if not schema_path.exists():
        raise FileNotFoundError(f"SQL schema file not found: {schema_path}")

    sales_df = pd.read_csv(sales_csv, dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": str})
    cancel_df = pd.read_csv(
        cancellations_csv, dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": str}
    )

    # Prepare columns matching schema.sql exactly
    sales_sql = pd.DataFrame(
        {
            "InvoiceNo": sales_df["InvoiceNo"].astype(str),
            "StockCode": sales_df["StockCode"].astype(str),
            "Description": sales_df["Description"].astype(str),
            "Quantity": sales_df["Quantity"].astype(int),
            "InvoiceDate": sales_df["InvoiceDateStr"].astype(str),
            "SaleDate": sales_df["SaleDate"].astype(str),
            "UnitPrice": sales_df["UnitPrice"].astype(float),
            "Revenue": sales_df["Revenue"].astype(float),
            "CustomerID": sales_df["CustomerID"].fillna("").replace("", None),
            "HasCustomerID": sales_df["HasCustomerID"].astype(int),
            "Country": sales_df["Country"].astype(str),
            "IsCancelled": sales_df["IsCancelled"].astype(int),
            "IsNonProductCode": sales_df["IsNonProductCode"].astype(int),
            "Year": sales_df["Year"].astype(int),
            "Month": sales_df["Month"].astype(int),
            "YearMonth": sales_df["YearMonth"].astype(str),
            "Week": sales_df["Week"].astype(int),
            "DayOfWeek": sales_df["DayOfWeek"].astype(str),
            "Hour": sales_df["Hour"].astype(int),
        }
    )

    cancel_sql = pd.DataFrame(
        {
            "InvoiceNo": cancel_df["InvoiceNo"].astype(str),
            "StockCode": cancel_df["StockCode"].astype(str),
            "Description": cancel_df["Description"].astype(str),
            "Quantity": cancel_df["Quantity"].astype(int),
            "ReturnQuantity": cancel_df["ReturnQuantity"].astype(int),
            "InvoiceDate": cancel_df["InvoiceDateStr"].astype(str),
            "SaleDate": cancel_df["SaleDate"].astype(str),
            "UnitPrice": cancel_df["UnitPrice"].astype(float),
            "Revenue": cancel_df["Revenue"].astype(float),
            "ReturnValue": cancel_df["ReturnValue"].astype(float),
            "CustomerID": cancel_df["CustomerID"].fillna("").replace("", None),
            "HasCustomerID": cancel_df["HasCustomerID"].astype(int),
            "Country": cancel_df["Country"].astype(str),
            "IsCancelled": cancel_df["IsCancelled"].astype(int),
            "IsNonProductCode": cancel_df["IsNonProductCode"].astype(int),
            "Year": cancel_df["Year"].astype(int),
            "Month": cancel_df["Month"].astype(int),
            "YearMonth": cancel_df["YearMonth"].astype(str),
            "Week": cancel_df["Week"].astype(int),
            "DayOfWeek": cancel_df["DayOfWeek"].astype(str),
            "Hour": cancel_df["Hour"].astype(int),
        }
    )

    schema_sql = schema_path.read_text(encoding="utf-8")

    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)
        sales_sql.to_sql("transactions_clean", conn, if_exists="append", index=False, chunksize=5000)
        cancel_sql.to_sql(
            "transactions_cancelled", conn, if_exists="append", index=False, chunksize=5000
        )

        audit_count = 0
        if summary_json.exists():
            summary_data = json.loads(summary_json.read_text(encoding="utf-8"))
            rows = [(k, str(v)) for k, v in summary_data.items()]
            conn.executemany(
                "INSERT OR REPLACE INTO cleaning_audit (metric_name, metric_value) VALUES (?, ?)",
                rows,
            )
            audit_count = len(rows)
        conn.commit()

    return {
        "transactions_clean": len(sales_sql),
        "transactions_cancelled": len(cancel_sql),
        "cleaning_audit": audit_count,
    }


def run_query(
    query: str,
    params: Optional[Tuple[object, ...]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Execute a SQL SELECT query safely and return the result as a DataFrame."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{db_path}'. Run `python -m src.database` first."
        )
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


def load_table_as_dataframe(
    table_name: str,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Load an allowed project table into a pandas DataFrame with proper date typing."""
    allowed_tables = {"transactions_clean", "transactions_cancelled", "cleaning_audit"}
    if table_name not in allowed_tables:
        raise ValueError(f"Unsupported table name: {table_name}")

    df = run_query(f"SELECT * FROM {table_name}", db_path=db_path)
    if "InvoiceDate" in df.columns:
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    if "HasCustomerID" in df.columns:
        df["HasCustomerID"] = df["HasCustomerID"].astype(bool)
    if "IsCancelled" in df.columns:
        df["IsCancelled"] = df["IsCancelled"].astype(bool)
    if "IsNonProductCode" in df.columns:
        df["IsNonProductCode"] = df["IsNonProductCode"].astype(bool)
    if "CustomerID" in df.columns:
        df["CustomerID"] = df["CustomerID"].fillna("").astype(str)
    return df


def list_tables(db_path: Path = DB_PATH) -> List[str]:
    """Return user tables present in the SQLite database."""
    df = run_query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name",
        db_path=db_path,
    )
    return df["name"].tolist()


if __name__ == "__main__":
    counts = build_database()
    print("=== SQLite Database Built Successfully ===")
    print(f"Database path: {DB_PATH}")
    print(json.dumps(counts, indent=2))
