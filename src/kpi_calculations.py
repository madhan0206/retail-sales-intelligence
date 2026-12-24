"""Reusable KPI calculation functions for the Retail Sales Intelligence Platform."""

from __future__ import annotations

from typing import Dict, Optional

import pandas as pd


def calculate_executive_kpis(
    sales_df: pd.DataFrame,
    cancellations_df: Optional[pd.DataFrame] = None,
) -> Dict[str, float | int]:
    """Compute core executive KPIs from a filtered valid-sales DataFrame.

    Note:
        - Total Orders counts distinct InvoiceNo values.
        - Total Customers counts distinct *identified* CustomerID values
          (HasCustomerID == True). Guest checkout rows are still included in
          Total Revenue, Total Orders, and Total Quantity Sold so sales are not
          understated.
        - Average Order Value (AOV) = Total Revenue / Total Orders.
    """
    if sales_df.empty:
        kpis: Dict[str, float | int] = {
            "total_revenue": 0.0,
            "total_orders": 0,
            "total_customers": 0,
            "guest_rows": 0,
            "total_products": 0,
            "total_quantity": 0,
            "average_order_value": 0.0,
            "unique_countries": 0,
            "cancelled_orders": 0,
            "return_value": 0.0,
            "net_revenue_after_returns": 0.0,
            "cancellation_rate_pct": 0.0,
        }
        if cancellations_df is not None and not cancellations_df.empty:
            kpis["cancelled_orders"] = int(cancellations_df["InvoiceNo"].nunique())
            kpis["return_value"] = round(float(cancellations_df["ReturnValue"].sum()), 2)
            kpis["net_revenue_after_returns"] = round(-float(kpis["return_value"]), 2)
        return kpis

    total_revenue = float(sales_df["Revenue"].sum())
    total_orders = int(sales_df["InvoiceNo"].nunique())
    identified_mask = (
        sales_df["HasCustomerID"].astype(bool)
        if "HasCustomerID" in sales_df.columns
        else sales_df["CustomerID"].fillna("").astype(str).str.strip().ne("")
    )
    total_customers = int(sales_df.loc[identified_mask, "CustomerID"].nunique())
    guest_rows = int((~identified_mask).sum())
    total_products = int(sales_df["StockCode"].nunique())
    total_quantity = int(sales_df["Quantity"].sum())
    aov = total_revenue / total_orders if total_orders > 0 else 0.0
    unique_countries = int(sales_df["Country"].nunique())

    cancelled_orders = 0
    return_value = 0.0
    if cancellations_df is not None and not cancellations_df.empty:
        cancelled_orders = int(cancellations_df["InvoiceNo"].nunique())
        return_value = float(cancellations_df["ReturnValue"].sum())

    total_all_invoices = total_orders + cancelled_orders
    cancellation_rate = (
        (cancelled_orders / total_all_invoices) * 100.0 if total_all_invoices > 0 else 0.0
    )

    return {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "total_customers": total_customers,
        "guest_rows": guest_rows,
        "total_products": total_products,
        "total_quantity": total_quantity,
        "average_order_value": round(aov, 2),
        "unique_countries": unique_countries,
        "cancelled_orders": cancelled_orders,
        "return_value": round(return_value, 2),
        "net_revenue_after_returns": round(total_revenue - return_value, 2),
        "cancellation_rate_pct": round(cancellation_rate, 2),
    }


def calculate_growth_pct(current_value: float, previous_value: float) -> Optional[float]:
    """Return percentage change from previous_value to current_value, or None if undefined."""
    if previous_value is None or previous_value == 0:
        return None
    return round(((current_value - previous_value) / abs(previous_value)) * 100.0, 2)


def calculate_latest_month_growth(sales_df: pd.DataFrame) -> Dict[str, object]:
    """Compare the latest full-or-available month with the immediately preceding month."""
    if sales_df.empty:
        return {
            "current_month": None,
            "previous_month": None,
            "current_revenue": 0.0,
            "previous_revenue": 0.0,
            "growth_pct": None,
        }

    monthly = (
        sales_df.groupby("YearMonth", as_index=False)["Revenue"]
        .sum()
        .sort_values("YearMonth")
        .reset_index(drop=True)
    )
    if len(monthly) < 2:
        row = monthly.iloc[-1]
        return {
            "current_month": str(row["YearMonth"]),
            "previous_month": None,
            "current_revenue": round(float(row["Revenue"]), 2),
            "previous_revenue": 0.0,
            "growth_pct": None,
        }

    prev_row = monthly.iloc[-2]
    curr_row = monthly.iloc[-1]
    prev_rev = float(prev_row["Revenue"])
    curr_rev = float(curr_row["Revenue"])
    return {
        "current_month": str(curr_row["YearMonth"]),
        "previous_month": str(prev_row["YearMonth"]),
        "current_revenue": round(curr_rev, 2),
        "previous_revenue": round(prev_rev, 2),
        "growth_pct": calculate_growth_pct(curr_rev, prev_rev),
    }
