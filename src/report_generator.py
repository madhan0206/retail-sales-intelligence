"""CSV and PDF report generation using Pandas and Matplotlib PdfPages."""

from __future__ import annotations

import io
import textwrap
from datetime import datetime
from typing import Dict, List, Optional

import matplotlib
import pandas as pd

matplotlib.use("Agg")  # Non-interactive backend safe for Streamlit & headless servers
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

from src.config import CURRENCY_SYMBOL
from src.data_analysis import (
    generate_business_insights,
    get_country_performance,
    get_product_performance,
    get_sales_trend,
)
from src.kpi_calculations import calculate_executive_kpis


def export_filtered_csv(sales_df: pd.DataFrame) -> bytes:
    """Serialize a filtered DataFrame to UTF-8 CSV bytes for download."""
    return sales_df.to_csv(index=False).encode("utf-8")


def generate_pdf_report(
    sales_df: pd.DataFrame,
    cancellations_df: Optional[pd.DataFrame],
    filter_info: Dict[str, object],
) -> bytes:
    """Build a polished multi-page PDF executive report with KPIs, charts, and insights.

    Uses only Matplotlib's built-in PdfPages (no external PDF frameworks required).
    """
    buffer = io.BytesIO()
    kpis = calculate_executive_kpis(sales_df, cancellations_df)
    monthly_df = get_sales_trend(sales_df, "Monthly")
    country_df = get_country_performance(sales_df).head(8)
    product_df = get_product_performance(sales_df, merchandise_only=True).head(8)
    insights: List[Dict[str, str]] = generate_business_insights(sales_df, cancellations_df)

    countries_label = ", ".join(filter_info.get("countries", ["All Countries"]))  # type: ignore[arg-type]
    if len(countries_label) > 72:
        countries_label = countries_label[:69] + "..."
    date_label = f"{filter_info.get('start_date', '')} to {filter_info.get('end_date', '')}"
    excl_label = "Merchandise Only" if filter_info.get("exclude_non_product_codes") else "All Codes"
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    with PdfPages(buffer) as pdf:
        # ------------------------------------------------------------------
        # PAGE 1: Header, Filter Metadata, KPI Cards, Monthly & Country Charts
        # ------------------------------------------------------------------
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="#FFFFFF")  # A4 Portrait

        # Header banner
        ax_head = fig.add_axes([0.04, 0.89, 0.92, 0.085])
        ax_head.axis("off")
        ax_head.add_patch(
            FancyBboxPatch(
                (0, 0), 1, 1, boxstyle="round,pad=0.01,rounding_size=0.03",
                facecolor="#0F172A", edgecolor="none", transform=ax_head.transAxes,
            )
        )
        ax_head.text(
            0.03, 0.63,
            "Retail Sales Intelligence & Business Insights Report",
            color="#FFFFFF", fontsize=15, fontweight="bold", va="center",
        )
        ax_head.text(
            0.03, 0.25,
            f"Date Range: {date_label}   |   Countries: {countries_label}   |   Scope: {excl_label}",
            color="#CBD5E1", fontsize=8.2, va="center",
        )

        # KPI Cards (2 rows x 3 cols)
        kpi_items = [
            ("Total Revenue", f"{CURRENCY_SYMBOL}{kpis['total_revenue']:,.2f}"),
            ("Total Orders", f"{kpis['total_orders']:,}"),
            ("Average Order Value", f"{CURRENCY_SYMBOL}{kpis['average_order_value']:,.2f}"),
            ("Identified Customers", f"{kpis['total_customers']:,}"),
            ("Total Quantity Sold", f"{kpis['total_quantity']:,}"),
            ("Cancelled Return Value", f"{CURRENCY_SYMBOL}{kpis['return_value']:,.2f}"),
        ]
        for idx, (label, val) in enumerate(kpi_items):
            r = idx // 3
            c = idx % 3
            left = 0.04 + c * 0.312
            bottom = 0.785 - r * 0.085
            ax_k = fig.add_axes([left, bottom, 0.295, 0.07])
            ax_k.axis("off")
            ax_k.add_patch(
                FancyBboxPatch(
                    (0, 0), 1, 1, boxstyle="round,pad=0.02,rounding_size=0.06",
                    facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=0.9,
                    transform=ax_k.transAxes,
                )
            )
            ax_k.text(0.08, 0.68, label.upper(), color="#64748B", fontsize=7.5, fontweight="bold")
            ax_k.text(0.08, 0.25, val, color="#0F172A", fontsize=12.5, fontweight="bold")

        # Chart 1: Monthly Revenue Trend
        ax1 = fig.add_axes([0.11, 0.42, 0.84, 0.23])
        if not monthly_df.empty:
            ax1.plot(
                monthly_df["Period"],
                monthly_df["Revenue"],
                color="#1E40AF",
                linewidth=2.3,
                marker="o",
                markersize=4.5,
            )
            ax1.fill_between(
                range(len(monthly_df)),
                monthly_df["Revenue"],
                color="#1E40AF",
                alpha=0.10,
            )
            ax1.set_xticks(range(len(monthly_df)))
            ax1.set_xticklabels(monthly_df["Period"], rotation=35, ha="right", fontsize=7.5)
        ax1.set_title("Monthly Sales Revenue Trend (£)", loc="left", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
        ax1.set_ylabel(f"Revenue ({CURRENCY_SYMBOL})", fontsize=8.5, color="#475569")
        ax1.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.7)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)
        ax1.spines["left"].set_color("#CBD5E1")
        ax1.spines["bottom"].set_color("#CBD5E1")
        ax1.tick_params(axis="y", labelsize=8)

        # Chart 2: Top 8 Countries by Revenue
        ax2 = fig.add_axes([0.23, 0.08, 0.72, 0.24])
        if not country_df.empty:
            c_plot = country_df.sort_values("Revenue", ascending=True)
            ax2.barh(c_plot["Country"], c_plot["Revenue"], color="#0F766E")
            ax2.tick_params(axis="y", labelsize=8)
            ax2.tick_params(axis="x", labelsize=8)
        ax2.set_title("Top Countries by Revenue (£)", loc="left", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
        ax2.set_xlabel(f"Revenue ({CURRENCY_SYMBOL})", fontsize=8.5, color="#475569")
        ax2.grid(axis="x", color="#E2E8F0", linestyle="--", linewidth=0.7)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.spines["left"].set_color("#CBD5E1")
        ax2.spines["bottom"].set_color("#CBD5E1")

        fig.text(
            0.04, 0.02,
            f"Generated {generated_at}  |  Source: UCI Online Retail Dataset  |  Page 1 of 2",
            fontsize=7.5, color="#64748B",
        )
        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 2: Top Products Chart + Automated Business Insights
        # ------------------------------------------------------------------
        fig2 = plt.figure(figsize=(8.27, 11.69), facecolor="#FFFFFF")

        ax_h2 = fig2.add_axes([0.04, 0.915, 0.92, 0.055])
        ax_h2.axis("off")
        ax_h2.text(
            0.0, 0.55,
            "Product Performance & Automated Business Insights",
            color="#0F172A", fontsize=14, fontweight="bold", va="center",
        )
        ax_h2.plot([0, 1], [0.05, 0.05], color="#1E40AF", linewidth=2, transform=ax_h2.transAxes)

        # Chart 3: Top Merchandise Products
        ax3 = fig2.add_axes([0.36, 0.58, 0.59, 0.28])
        if not product_df.empty:
            p_plot = product_df.sort_values("Revenue", ascending=True)
            short_names = [
                (s[:32] + "...") if len(s) > 35 else s for s in p_plot["Description"].astype(str)
            ]
            ax3.barh(short_names, p_plot["Revenue"], color="#1E40AF")
            ax3.tick_params(axis="y", labelsize=7.5)
            ax3.tick_params(axis="x", labelsize=8)
        ax3.set_title("Top Merchandise Products by Revenue (£)", loc="left", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
        ax3.set_xlabel(f"Revenue ({CURRENCY_SYMBOL})", fontsize=8.5, color="#475569")
        ax3.grid(axis="x", color="#E2E8F0", linestyle="--", linewidth=0.7)
        ax3.spines["top"].set_visible(False)
        ax3.spines["right"].set_visible(False)
        ax3.spines["left"].set_color("#CBD5E1")
        ax3.spines["bottom"].set_color("#CBD5E1")

        # Insights Block
        ax_ins = fig2.add_axes([0.04, 0.07, 0.92, 0.46])
        ax_ins.axis("off")
        ax_ins.text(
            0.0, 0.97, "Key Automated Business Insights",
            fontsize=11.5, fontweight="bold", color="#0F172A", va="top",
        )

        y_pos = 0.90
        for idx, item in enumerate(insights[:9], 1):
            if y_pos < 0.08:
                break
            ax_ins.text(
                0.0, y_pos,
                f"{idx}. [{item['category']}]  {item['title']}",
                fontsize=8.8, fontweight="bold", color="#1E3A8A", va="top",
            )
            y_pos -= 0.036
            wrapped = textwrap.fill(item["detail"], width=98)
            ax_ins.text(
                0.02, y_pos, wrapped,
                fontsize=8.0, color="#334155", va="top", linespacing=1.35,
            )
            line_count = wrapped.count("\n") + 1
            y_pos -= (0.032 * line_count + 0.022)

        # Disclaimer footer
        fig2.text(
            0.04, 0.042,
            "Note: Cancelled invoices (InvoiceNo starting with 'C') are excluded from completed sales totals. "
            "Dataset contains no product cost (COGS), so no profit metrics are claimed.",
            fontsize=7.0, color="#64748B",
        )
        fig2.text(
            0.04, 0.02,
            f"Generated {generated_at}  |  Source: UCI Online Retail Dataset  |  Page 2 of 2",
            fontsize=7.5, color="#64748B",
        )
        pdf.savefig(fig2)
        plt.close(fig2)

    buffer.seek(0)
    return buffer.getvalue()
