"""Main Streamlit entry point for Retail Sales Intelligence & Business Insights Platform."""

import pandas as pd
import streamlit as st

from src.config import DATASET_SOURCE_URL
from src.kpi_calculations import calculate_executive_kpis
from src.ui_helpers import (
    format_compact_currency,
    format_currency,
    load_all_data,
    render_kpi_card,
    render_page_header,
    setup_page,
)

setup_page("Overview", "📊")

render_page_header(
    "Retail Sales Intelligence & Business Insights Platform",
    "Interactive analytics built on the authentic UCI Online Retail dataset using Python, Pandas, SQL, SQLite, Plotly, Matplotlib, and Streamlit.",
)

sales_df, cancels_df, audit = load_all_data()
kpis = calculate_executive_kpis(sales_df, cancels_df)

# High-level snapshot KPIs
col1, col2, col3, col4 = st.columns(4)
with col1:
    render_kpi_card(
        "Clean Sales Revenue",
        format_compact_currency(kpis["total_revenue"]),
        f"Exact: {format_currency(kpis['total_revenue'])}",
    )
with col2:
    render_kpi_card(
        "Completed Orders",
        f"{kpis['total_orders']:,}",
        f"{kpis['cancelled_orders']:,} cancelled invoices separated",
    )
with col3:
    render_kpi_card(
        "Identified Customers",
        f"{kpis['total_customers']:,}",
        f"{kpis['unique_countries']} countries covered",
    )
with col4:
    render_kpi_card(
        "Return / Cancel Value",
        format_compact_currency(kpis["return_value"]),
        f"{kpis['cancellation_rate_pct']:.2f}% of combined invoices",
    )

st.markdown("### Platform Modules")
modules = [
    ("1. Executive Dashboard", "Core KPIs, monthly revenue & order trends, MoM growth, top markets and products."),
    ("2. Sales Performance", "Daily, weekly, monthly, and yearly sales trends, weekday/hourly patterns, and growth."),
    ("3. Product Intelligence", "Top 10 & lowest-performing products, revenue share, and cancelled/returned orders analysis."),
    ("4. Customer Insights", "Top customers, repeat vs one-time buyers, new vs returning trends, and segmentation."),
    ("5. Geographic Analysis", "Global choropleth map, top 10 countries, customer spread, and market comparisons."),
    ("6. Business Insights", "Automated, factual observations generated dynamically from the filtered dataset."),
    ("7. What-If Simulator", "Interactive discount & volume-lift revenue simulator (clearly labeled as simulation)."),
    ("8. Report Generator", "Export filtered sales CSVs and download a formatted multi-page PDF report."),
]
row1 = st.columns(4)
for idx, (title, desc) in enumerate(modules[:4]):
    with row1[idx]:
        st.markdown(
            f'<div class="nav-card"><div class="nav-card-title">{title}</div>'
            f'<div class="nav-card-desc">{desc}</div></div>',
            unsafe_allow_html=True,
        )
row2 = st.columns(4)
for idx, (title, desc) in enumerate(modules[4:]):
    with row2[idx]:
        st.markdown(
            f'<div class="nav-card"><div class="nav-card-title">{title}</div>'
            f'<div class="nav-card-desc">{desc}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="info-banner">'
    "<strong>How to navigate:</strong> Use the left sidebar to open any of the 8 analytics pages. "
    "All pages read from the same cleaned SQLite database (<code>data/processed/retail_sales.db</code>) "
    "and share consistent date, country, and merchandise filters."
    "</div>",
    unsafe_allow_html=True,
)

# Authentic Data Quality & Reconciliation Audit
st.markdown("### Data Cleaning & Reconciliation Audit")
if audit:
    audit_rows = [
        ("Raw dataset rows loaded", audit.get("raw_rows", "N/A"), "Original UCI Online Retail.xlsx"),
        ("Exact duplicate rows removed", audit.get("exact_duplicates_removed", "N/A"), "Identical across all 8 columns"),
        ("Accounting adjustments removed", audit.get("adjustment_invoices_removed", "N/A"), "InvoiceNo starting with 'A' (bad debt)"),
        ("Cancelled / return rows separated", audit.get("clean_cancellations_rows", "N/A"), "InvoiceNo starting with 'C' (stored separately)"),
        ("Non-cancelled Qty <= 0 removed", audit.get("non_cancelled_non_positive_qty_removed", "N/A"), "Stock write-offs / manual adjustments"),
        ("Zero/negative UnitPrice removed", audit.get("non_positive_unit_price_removed", "N/A"), "Promotional / invalid price entries"),
        ("Final clean sales rows", audit.get("clean_sales_rows", "N/A"), "Stored in SQLite table transactions_clean"),
        ("Missing CustomerID (guest rows)", audit.get("clean_sales_guest_rows", "N/A"), "Retained for revenue; excluded from customer segments"),
        ("Non-merchandise fee rows flagged", audit.get("clean_sales_non_product_fee_rows", "N/A"), "Codes like POST, DOT, M, BANK CHARGES"),
    ]
    audit_df = pd.DataFrame(audit_rows, columns=["Audit Step", "Count", "Handling Policy"])
    st.dataframe(audit_df, hide_index=True, width="stretch")

with st.expander("Methodology Notes & Dataset Limitations"):
    st.markdown(
        f"""
        - **Dataset Source:** [UCI Machine Learning Repository — Online Retail (ID 352)]({DATASET_SOURCE_URL}).
        - **Date Range:** `{audit.get('clean_sales_date_min', '')}` to `{audit.get('clean_sales_date_max', '')}` (December 2011 is a partial month ending Dec 9).
        - **Currency:** Values are recorded in **GBP (£)** as provided in the dataset.
        - **Cancelled Invoices:** Never silently dropped or counted as normal sales; stored in `transactions_cancelled` for dedicated return analysis.
        - **No Profit Claims:** The dataset does not contain product cost (COGS), so all monetary metrics represent **revenue**, not profit.
        """
    )
