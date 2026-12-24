"""Core business analytics, insights generation, and what-if simulation functions."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.config import CURRENCY_SYMBOL
from src.kpi_calculations import calculate_executive_kpis, calculate_growth_pct

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def apply_filters(
    df: pd.DataFrame,
    start_date: Optional[pd.Timestamp] = None,
    end_date: Optional[pd.Timestamp] = None,
    countries: Optional[List[str]] = None,
    exclude_non_product_codes: bool = False,
) -> pd.DataFrame:
    """Apply consistent date, country, and merchandise filters to a transactions DataFrame."""
    if df.empty:
        return df.copy()

    filtered = df.copy()
    if start_date is not None:
        start_str = pd.Timestamp(start_date).strftime("%Y-%m-%d")
        filtered = filtered.loc[filtered["SaleDate"] >= start_str]
    if end_date is not None:
        end_str = pd.Timestamp(end_date).strftime("%Y-%m-%d")
        filtered = filtered.loc[filtered["SaleDate"] <= end_str]
    if countries:
        filtered = filtered.loc[filtered["Country"].isin(countries)]
    if exclude_non_product_codes and "IsNonProductCode" in filtered.columns:
        filtered = filtered.loc[~filtered["IsNonProductCode"].astype(bool)]

    return filtered


# ---------------------------------------------------------------------------
# Module 2: Sales Performance
# ---------------------------------------------------------------------------

def get_sales_trend(sales_df: pd.DataFrame, granularity: str = "Monthly") -> pd.DataFrame:
    """Aggregate sales by Daily, Weekly, Monthly, or Yearly granularity with growth %."""
    columns = ["Period", "Revenue", "Orders", "Quantity", "Customers", "AOV", "GrowthPct"]
    if sales_df.empty:
        return pd.DataFrame(columns=columns)

    df = sales_df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")

    if granularity == "Daily":
        df["Period"] = df["SaleDate"]
    elif granularity == "Weekly":
        iso = df["InvoiceDate"].dt.isocalendar()
        df["Period"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    elif granularity == "Yearly":
        df["Period"] = df["Year"].astype(str)
    else:  # Monthly
        df["Period"] = df["YearMonth"]

    grouped = (
        df.groupby("Period", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Quantity=("Quantity", "sum"),
        )
        .sort_values("Period")
        .reset_index(drop=True)
    )

    cust_df = df.loc[df["HasCustomerID"].astype(bool)] if "HasCustomerID" in df.columns else df
    if not cust_df.empty:
        cust_counts = (
            cust_df.groupby("Period", as_index=False)["CustomerID"]
            .nunique()
            .rename(columns={"CustomerID": "Customers"})
        )
        grouped = grouped.merge(cust_counts, on="Period", how="left")
        grouped["Customers"] = grouped["Customers"].fillna(0).astype(int)
    else:
        grouped["Customers"] = 0

    grouped["Revenue"] = grouped["Revenue"].round(2)
    grouped["AOV"] = np.where(
        grouped["Orders"] > 0, (grouped["Revenue"] / grouped["Orders"]).round(2), 0.0
    )
    grouped["GrowthPct"] = (grouped["Revenue"].pct_change() * 100.0).round(2)
    return grouped[columns]


def get_day_of_week_sales(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue and orders ordered Monday through Sunday."""
    if sales_df.empty:
        return pd.DataFrame(columns=["DayOfWeek", "Revenue", "Orders", "Quantity"])

    grouped = (
        sales_df.groupby("DayOfWeek", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Quantity=("Quantity", "sum"),
        )
    )
    grouped["Revenue"] = grouped["Revenue"].round(2)
    grouped["DayRank"] = grouped["DayOfWeek"].map({d: i for i, d in enumerate(DAY_ORDER)})
    return grouped.sort_values("DayRank").drop(columns=["DayRank"]).reset_index(drop=True)


def get_hourly_sales(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales activity by hour of day."""
    if sales_df.empty:
        return pd.DataFrame(columns=["Hour", "Revenue", "Orders"])

    grouped = (
        sales_df.groupby("Hour", as_index=False)
        .agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"))
        .sort_values("Hour")
        .reset_index(drop=True)
    )
    grouped["Revenue"] = grouped["Revenue"].round(2)
    return grouped


# ---------------------------------------------------------------------------
# Module 3: Product Intelligence
# ---------------------------------------------------------------------------

def get_product_performance(
    sales_df: pd.DataFrame,
    merchandise_only: bool = True,
) -> pd.DataFrame:
    """Summarize revenue, quantity, orders, average price, and revenue share per product."""
    cols = [
        "StockCode",
        "Description",
        "Revenue",
        "Quantity",
        "Orders",
        "AvgUnitPrice",
        "RevenueSharePct",
        "CumulativeSharePct",
    ]
    if sales_df.empty:
        return pd.DataFrame(columns=cols)

    df = sales_df.copy()
    if merchandise_only and "IsNonProductCode" in df.columns:
        df = df.loc[~df["IsNonProductCode"].astype(bool)]
    if df.empty:
        return pd.DataFrame(columns=cols)

    # Choose the most frequent description per StockCode for consistent labeling
    desc_map = (
        df.groupby("StockCode")["Description"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
        .rename("Description")
    )

    agg = (
        df.groupby("StockCode", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Quantity=("Quantity", "sum"),
            Orders=("InvoiceNo", "nunique"),
            AvgUnitPrice=("UnitPrice", "mean"),
        )
        .merge(desc_map, on="StockCode", how="left")
    )

    total_rev = float(agg["Revenue"].sum())
    agg = agg.sort_values("Revenue", ascending=False).reset_index(drop=True)
    agg["Revenue"] = agg["Revenue"].round(2)
    agg["AvgUnitPrice"] = agg["AvgUnitPrice"].round(2)
    agg["RevenueSharePct"] = (
        (agg["Revenue"] / total_rev * 100.0).round(2) if total_rev > 0 else 0.0
    )
    agg["CumulativeSharePct"] = agg["RevenueSharePct"].cumsum().round(2)
    return agg[cols]


def get_cancellations_by_product(
    cancellations_df: pd.DataFrame,
    top_n: int = 10,
) -> pd.DataFrame:
    """Rank products with the highest cancelled/returned value."""
    cols = ["StockCode", "Description", "CancelledInvoices", "ReturnQuantity", "ReturnValue"]
    if cancellations_df.empty:
        return pd.DataFrame(columns=cols)

    desc_map = (
        cancellations_df.groupby("StockCode")["Description"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
        .rename("Description")
    )

    agg = (
        cancellations_df.groupby("StockCode", as_index=False)
        .agg(
            CancelledInvoices=("InvoiceNo", "nunique"),
            ReturnQuantity=("ReturnQuantity", "sum"),
            ReturnValue=("ReturnValue", "sum"),
        )
        .merge(desc_map, on="StockCode", how="left")
        .sort_values("ReturnValue", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    agg["ReturnValue"] = agg["ReturnValue"].round(2)
    return agg[cols]


# ---------------------------------------------------------------------------
# Module 4: Customer Insights
# ---------------------------------------------------------------------------

def get_customer_summary(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Build per-customer metrics for all identified customers (HasCustomerID == True)."""
    cols = [
        "CustomerID",
        "PrimaryCountry",
        "Orders",
        "Quantity",
        "Revenue",
        "AOV",
        "FirstPurchase",
        "LastPurchase",
        "CustomerType",
        "Segment",
    ]
    if sales_df.empty:
        return pd.DataFrame(columns=cols)

    df = sales_df.loc[sales_df["HasCustomerID"].astype(bool)].copy()
    if df.empty:
        return pd.DataFrame(columns=cols)

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    country_map = (
        df.groupby("CustomerID")["Country"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
        .rename("PrimaryCountry")
    )

    cust = (
        df.groupby("CustomerID", as_index=False)
        .agg(
            Orders=("InvoiceNo", "nunique"),
            Quantity=("Quantity", "sum"),
            Revenue=("Revenue", "sum"),
            FirstPurchase=("InvoiceDate", "min"),
            LastPurchase=("InvoiceDate", "max"),
        )
        .merge(country_map, on="CustomerID", how="left")
    )

    cust["Revenue"] = cust["Revenue"].round(2)
    cust["AOV"] = np.where(cust["Orders"] > 0, (cust["Revenue"] / cust["Orders"]).round(2), 0.0)
    cust["CustomerType"] = np.where(cust["Orders"] > 1, "Repeat", "One-Time")

    # Simple, explainable intermediate-level segmentation based on order frequency & spend
    rev_q75 = float(cust["Revenue"].quantile(0.75))
    rev_q40 = float(cust["Revenue"].quantile(0.40))

    def _assign_segment(row: pd.Series) -> str:
        if row["Revenue"] >= rev_q75 and row["Orders"] >= 4:
            return "VIP / High Value"
        if row["Orders"] >= 2 and row["Revenue"] >= rev_q40:
            return "Loyal Repeat"
        if row["Orders"] >= 2:
            return "Frequent Low Spend"
        if row["Revenue"] >= rev_q75:
            return "High-Spend One-Time"
        return "Occasional / One-Time"

    cust["Segment"] = cust.apply(_assign_segment, axis=1)
    cust = cust.sort_values("Revenue", ascending=False).reset_index(drop=True)
    return cust[cols]


def get_new_vs_returning_monthly(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Count monthly New vs Returning identified customers based on first purchase month."""
    cols = ["YearMonth", "CustomerStatus", "Customers", "Revenue"]
    if sales_df.empty:
        return pd.DataFrame(columns=cols)

    df = sales_df.loc[sales_df["HasCustomerID"].astype(bool)].copy()
    if df.empty:
        return pd.DataFrame(columns=cols)

    first_month = (
        df.groupby("CustomerID")["YearMonth"].min().rename("FirstYearMonth")
    )
    df = df.merge(first_month, on="CustomerID", how="left")
    df["CustomerStatus"] = np.where(
        df["YearMonth"] == df["FirstYearMonth"], "New", "Returning"
    )

    monthly = (
        df.groupby(["YearMonth", "CustomerStatus"], as_index=False)
        .agg(Customers=("CustomerID", "nunique"), Revenue=("Revenue", "sum"))
        .sort_values(["YearMonth", "CustomerStatus"])
        .reset_index(drop=True)
    )
    monthly["Revenue"] = monthly["Revenue"].round(2)
    return monthly[cols]


# ---------------------------------------------------------------------------
# Module 5: Geographic Analysis
# ---------------------------------------------------------------------------

def get_country_performance(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue, orders, customers, quantity, AOV, and share by Country."""
    cols = [
        "Country",
        "Revenue",
        "Orders",
        "Customers",
        "Quantity",
        "AOV",
        "RevenueSharePct",
    ]
    if sales_df.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        sales_df.groupby("Country", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Quantity=("Quantity", "sum"),
        )
    )

    cust_df = sales_df.loc[sales_df["HasCustomerID"].astype(bool)]
    if not cust_df.empty:
        cust_counts = (
            cust_df.groupby("Country", as_index=False)["CustomerID"]
            .nunique()
            .rename(columns={"CustomerID": "Customers"})
        )
        grouped = grouped.merge(cust_counts, on="Country", how="left")
        grouped["Customers"] = grouped["Customers"].fillna(0).astype(int)
    else:
        grouped["Customers"] = 0

    total_rev = float(grouped["Revenue"].sum())
    grouped["Revenue"] = grouped["Revenue"].round(2)
    grouped["AOV"] = np.where(
        grouped["Orders"] > 0, (grouped["Revenue"] / grouped["Orders"]).round(2), 0.0
    )
    grouped["RevenueSharePct"] = (
        (grouped["Revenue"] / total_rev * 100.0).round(2) if total_rev > 0 else 0.0
    )
    return grouped.sort_values("Revenue", ascending=False).reset_index(drop=True)[cols]


# ---------------------------------------------------------------------------
# Module 6: Automated Business Insights Generator
# ---------------------------------------------------------------------------

def generate_business_insights(
    sales_df: pd.DataFrame,
    cancellations_df: Optional[pd.DataFrame] = None,
) -> List[Dict[str, str]]:
    """Generate factual, data-driven business insights strictly from real calculations."""
    if sales_df.empty:
        return [
            {
                "category": "Data Availability",
                "title": "No sales records match the current filters",
                "detail": "Try expanding the date range or selecting additional countries.",
                "metric": "0 rows",
            }
        ]

    insights: List[Dict[str, str]] = []
    kpis = calculate_executive_kpis(sales_df, cancellations_df)

    # 1. Best & weakest revenue months
    monthly = get_sales_trend(sales_df, "Monthly")
    if not monthly.empty:
        best_m = monthly.loc[monthly["Revenue"].idxmax()]
        insights.append(
            {
                "category": "Sales Trend",
                "title": f"Best-performing month: {best_m['Period']}",
                "detail": (
                    f"{best_m['Period']} generated {CURRENCY_SYMBOL}{best_m['Revenue']:,.2f} "
                    f"across {int(best_m['Orders']):,} orders and {int(best_m['Quantity']):,} units sold."
                ),
                "metric": f"{CURRENCY_SYMBOL}{best_m['Revenue']:,.2f}",
            }
        )
        if len(monthly) >= 2:
            prev_m = monthly.iloc[-2]
            curr_m = monthly.iloc[-1]
            growth = calculate_growth_pct(float(curr_m["Revenue"]), float(prev_m["Revenue"]))
            if growth is not None:
                direction = "increased" if growth >= 0 else "decreased"
                note = (
                    " (note: the final month in the dataset may be partial, e.g. Dec 2011 ends on Dec 9)."
                    if str(curr_m["Period"]) == "2011-12"
                    else "."
                )
                insights.append(
                    {
                        "category": "Sales Growth",
                        "title": f"Latest month-over-month change: {growth:+.2f}%",
                        "detail": (
                            f"Revenue {direction} from {CURRENCY_SYMBOL}{prev_m['Revenue']:,.2f} "
                            f"in {prev_m['Period']} to {CURRENCY_SYMBOL}{curr_m['Revenue']:,.2f} "
                            f"in {curr_m['Period']}{note}"
                        ),
                        "metric": f"{growth:+.2f}%",
                    }
                )

    # 2. Highest-revenue merchandise product & concentration
    products = get_product_performance(sales_df, merchandise_only=True)
    if not products.empty:
        top_p = products.iloc[0]
        top10_share = round(float(products.head(10)["RevenueSharePct"].sum()), 2)
        insights.append(
            {
                "category": "Product Performance",
                "title": f"Top merchandise product: {top_p['Description']}",
                "detail": (
                    f"StockCode {top_p['StockCode']} generated "
                    f"{CURRENCY_SYMBOL}{top_p['Revenue']:,.2f} "
                    f"({top_p['RevenueSharePct']:.2f}% of merchandise revenue) "
                    f"from {int(top_p['Quantity']):,} units sold."
                ),
                "metric": f"{CURRENCY_SYMBOL}{top_p['Revenue']:,.2f}",
            }
        )
        insights.append(
            {
                "category": "Product Concentration",
                "title": f"Top 10 products drive {top10_share:.2f}% of merchandise revenue",
                "detail": (
                    f"Out of {len(products):,} distinct merchandise StockCodes, the top 10 "
                    f"account for {top10_share:.2f}% of total merchandise sales."
                ),
                "metric": f"{top10_share:.2f}%",
            }
        )

    # 3. Top country & concentration
    countries = get_country_performance(sales_df)
    if not countries.empty:
        top_c = countries.iloc[0]
        insights.append(
            {
                "category": "Geographic Trend",
                "title": f"Leading market: {top_c['Country']}",
                "detail": (
                    f"{top_c['Country']} contributed {CURRENCY_SYMBOL}{top_c['Revenue']:,.2f} "
                    f"({top_c['RevenueSharePct']:.2f}% of filtered revenue) across "
                    f"{int(top_c['Orders']):,} orders."
                ),
                "metric": f"{top_c['RevenueSharePct']:.2f}% share",
            }
        )
        if len(countries) > 1:
            second_c = countries.iloc[1]
            insights.append(
                {
                    "category": "International Market",
                    "title": f"Second-largest market: {second_c['Country']}",
                    "detail": (
                        f"{second_c['Country']} generated {CURRENCY_SYMBOL}{second_c['Revenue']:,.2f} "
                        f"({second_c['RevenueSharePct']:.2f}% share) with an average order value "
                        f"of {CURRENCY_SYMBOL}{second_c['AOV']:,.2f}."
                    ),
                    "metric": f"{CURRENCY_SYMBOL}{second_c['Revenue']:,.2f}",
                }
            )

    # 4. Customer repeat rate & top customer contribution
    cust_df = get_customer_summary(sales_df)
    if not cust_df.empty:
        repeat_count = int((cust_df["CustomerType"] == "Repeat").sum())
        repeat_rate = round((repeat_count / len(cust_df)) * 100.0, 2)
        repeat_rev_share = round(
            float(cust_df.loc[cust_df["CustomerType"] == "Repeat", "Revenue"].sum())
            / float(cust_df["Revenue"].sum())
            * 100.0,
            2,
        )
        insights.append(
            {
                "category": "Customer Retention",
                "title": f"{repeat_rate:.2f}% of identified customers are repeat buyers",
                "detail": (
                    f"{repeat_count:,} out of {len(cust_df):,} identified customers placed more "
                    f"than one order and generated {repeat_rev_share:.2f}% of identified-customer revenue."
                ),
                "metric": f"{repeat_rate:.2f}%",
            }
        )

    # 5. Peak sales day
    dow = get_day_of_week_sales(sales_df)
    if not dow.empty:
        peak_day = dow.loc[dow["Revenue"].idxmax()]
        insights.append(
            {
                "category": "Purchasing Pattern",
                "title": f"Highest-revenue weekday: {peak_day['DayOfWeek']}",
                "detail": (
                    f"{peak_day['DayOfWeek']} recorded {CURRENCY_SYMBOL}{peak_day['Revenue']:,.2f} "
                    f"across {int(peak_day['Orders']):,} orders."
                ),
                "metric": f"{peak_day['DayOfWeek']}",
            }
        )

    # 6. Cancellations & returns impact
    if cancellations_df is not None and not cancellations_df.empty:
        insights.append(
            {
                "category": "Returns & Cancellations",
                "title": f"Cancelled orders total {CURRENCY_SYMBOL}{kpis['return_value']:,.2f}",
                "detail": (
                    f"{kpis['cancelled_orders']:,} cancelled invoices represent "
                    f"{kpis['cancellation_rate_pct']:.2f}% of combined invoices "
                    f"(completed + cancelled) in the selected period."
                ),
                "metric": f"{kpis['cancellation_rate_pct']:.2f}%",
            }
        )

    # 7. Guest / missing CustomerID transparency
    if kpis["guest_rows"] > 0:
        guest_pct = round((kpis["guest_rows"] / len(sales_df)) * 100.0, 2)
        insights.append(
            {
                "category": "Data Quality Note",
                "title": f"{guest_pct:.2f}% of sales rows have no CustomerID",
                "detail": (
                    f"{kpis['guest_rows']:,} rows are retained in revenue and order totals so sales "
                    "are not understated, and excluded from customer-level segmentation."
                ),
                "metric": f"{guest_pct:.2f}%",
            }
        )

    return insights


# ---------------------------------------------------------------------------
# Module 7: What-If Revenue Discount Simulator
# ---------------------------------------------------------------------------

def simulate_discount(
    sales_df: pd.DataFrame,
    discount_pct: float,
    volume_lift_pct: float = 0.0,
) -> Tuple[Dict[str, float], pd.DataFrame]:
    """Simulate hypothetical revenue impact of a percentage discount (and optional volume lift).

    Important:
        This is strictly a revenue simulation. The UCI Online Retail dataset
        does NOT include product cost (COGS), so profit/margin cannot be computed.
    """
    if discount_pct < 0 or discount_pct > 100:
        raise ValueError("discount_pct must be between 0 and 100.")
    if volume_lift_pct < -50 or volume_lift_pct > 200:
        raise ValueError("volume_lift_pct must be between -50 and 200.")

    monthly = get_sales_trend(sales_df, "Monthly")
    if monthly.empty:
        summary = {
            "discount_pct": float(discount_pct),
            "volume_lift_pct": float(volume_lift_pct),
            "original_revenue": 0.0,
            "simulated_revenue": 0.0,
            "revenue_difference": 0.0,
            "revenue_change_pct": 0.0,
        }
        return summary, pd.DataFrame(
            columns=["Period", "OriginalRevenue", "SimulatedRevenue", "Difference"]
        )

    price_factor = 1.0 - (discount_pct / 100.0)
    volume_factor = 1.0 + (volume_lift_pct / 100.0)
    combined_factor = price_factor * volume_factor

    sim_df = pd.DataFrame(
        {
            "Period": monthly["Period"],
            "OriginalRevenue": monthly["Revenue"].round(2),
            "SimulatedRevenue": (monthly["Revenue"] * combined_factor).round(2),
        }
    )
    sim_df["Difference"] = (sim_df["SimulatedRevenue"] - sim_df["OriginalRevenue"]).round(2)

    orig_total = float(sim_df["OriginalRevenue"].sum())
    sim_total = float(sim_df["SimulatedRevenue"].sum())
    diff_total = sim_total - orig_total
    change_pct = ((diff_total / orig_total) * 100.0) if orig_total > 0 else 0.0

    summary = {
        "discount_pct": float(discount_pct),
        "volume_lift_pct": float(volume_lift_pct),
        "original_revenue": round(orig_total, 2),
        "simulated_revenue": round(sim_total, 2),
        "revenue_difference": round(diff_total, 2),
        "revenue_change_pct": round(change_pct, 2),
    }
    return summary, sim_df
