"""Shared UI components, caching helpers, global filters, and SaaS styling."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from src.config import CURRENCY_SYMBOL, DB_PATH
from src.data_analysis import apply_filters
from src.database import load_table_as_dataframe

SAAS_CSS = """
<style>
/* Clean SaaS Business Intelligence Styling */
.block-container {
    padding-top: 1.25rem;
    padding-bottom: 2.25rem;
    padding-left: 1.5rem;
    padding-right: 1.5rem;
    max-width: 100%;
}

/* Subtle sidebar polish */
section[data-testid="stSidebar"] {
    border-right: 1px solid #E2E8F0;
}

/* KPI Card */
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.75rem;
    min-height: 106px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748B;
    margin-bottom: 0.3rem;
}
.kpi-value {
    font-size: clamp(1rem, 1.35vw, 1.45rem);
    font-weight: 700;
    color: #0F172A;
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.kpi-sub {
    font-size: 0.75rem;
    color: #475569;
    margin-top: 0.3rem;
    line-height: 1.3;
}
.kpi-pos { color: #0F766E; font-weight: 600; }
.kpi-neg { color: #DC2626; font-weight: 600; }

/* Page Hero Header */
.page-header {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
    color: #FFFFFF;
    padding: 1.35rem 1.65rem;
    border-radius: 14px;
    margin-bottom: 1.25rem;
}
.page-header h1 {
    margin: 0;
    font-size: 1.65rem;
    font-weight: 700;
    color: #FFFFFF;
}
.page-header p {
    margin: 0.35rem 0 0 0;
    font-size: 0.94rem;
    color: #CBD5E1;
}

/* Section Card / Note Box */
.info-banner {
    background: #EFF6FF;
    border-left: 4px solid #1E40AF;
    border-radius: 6px;
    padding: 0.8rem 1rem;
    font-size: 0.88rem;
    color: #1E293B;
    margin: 0.6rem 0 1rem 0;
}
.warning-banner {
    background: #FFFBEB;
    border-left: 4px solid #D97706;
    border-radius: 6px;
    padding: 0.8rem 1rem;
    font-size: 0.88rem;
    color: #451A03;
    margin: 0.6rem 0 1rem 0;
}

/* Business Insight Card */
.insight-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 4px solid #1E40AF;
    border-radius: 10px;
    padding: 1rem 1.15rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.insight-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.3rem;
}
.insight-badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #1E40AF;
    background: #EFF6FF;
    padding: 0.18rem 0.55rem;
    border-radius: 999px;
}
.insight-metric {
    font-size: 0.84rem;
    font-weight: 700;
    color: #0F766E;
}
.insight-title {
    font-size: 1rem;
    font-weight: 600;
    color: #0F172A;
    margin-bottom: 0.2rem;
}
.insight-detail {
    font-size: 0.88rem;
    color: #475569;
    line-height: 1.45;
}

/* Navigation Feature Card */
.nav-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 1rem 1.1rem;
    margin-bottom: 0.75rem;
    min-height: 108px;
}
.nav-card-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: #0F172A;
    margin-bottom: 0.25rem;
}
.nav-card-desc {
    font-size: 0.84rem;
    color: #475569;
    line-height: 1.4;
}
</style>
"""


def setup_page(page_title: str, page_icon: str = "📊") -> None:
    """Configure Streamlit page metadata and inject cohesive SaaS styling."""
    st.set_page_config(
        page_title=f"{page_title} | Retail Sales Intelligence",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(SAAS_CSS, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent header banner at the top of each page."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    delta_class: str = "",
) -> None:
    """Render a styled KPI card."""
    sub_html = (
        f'<div class="kpi-sub {delta_class}">{subtitle}</div>' if subtitle else ""
    )
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(category: str, title: str, detail: str, metric: str) -> None:
    """Render a clean insight card."""
    st.markdown(
        f"""
        <div class="insight-card">
            <div class="insight-meta">
                <span class="insight-badge">{category}</span>
                <span class="insight-metric">{metric}</span>
            </div>
            <div class="insight-title">{title}</div>
            <div class="insight-detail">{detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Loading retail sales database...")
def load_all_data() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, str]]:
    """Load cleaned sales, cancellations, and audit summary from SQLite once and cache."""
    if not DB_PATH.exists():
        st.error(
            f"SQLite database not found at `{DB_PATH}`. "
            "Please run `python -m src.data_cleaning` and `python -m src.database` first."
        )
        st.stop()

    sales_df = load_table_as_dataframe("transactions_clean", DB_PATH)
    cancels_df = load_table_as_dataframe("transactions_cancelled", DB_PATH)
    audit_df = load_table_as_dataframe("cleaning_audit", DB_PATH)
    audit_map = dict(zip(audit_df["metric_name"], audit_df["metric_value"]))
    return sales_df, cancels_df, audit_map


def render_sidebar_filters(
    sales_df: pd.DataFrame,
    cancels_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, object]]:
    """Render shared sidebar filters and return consistently filtered sales & cancellations."""
    st.sidebar.markdown("### Filters")
    st.sidebar.caption("Filters apply dynamically across this page's metrics and charts.")

    min_date = pd.to_datetime(sales_df["SaleDate"]).min().date()
    max_date = pd.to_datetime(sales_df["SaleDate"]).max().date()

    date_input = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_input, tuple) and len(date_input) == 2:
        start_date, end_date = date_input
    elif isinstance(date_input, list) and len(date_input) == 2:
        start_date, end_date = date_input[0], date_input[1]
    else:
        start_date = end_date = date_input if not isinstance(date_input, (tuple, list)) else date_input[0]

    all_countries = sorted(sales_df["Country"].dropna().unique().tolist())
    selected_countries: List[str] = st.sidebar.multiselect(
        "Countries",
        options=all_countries,
        default=[],
        placeholder="All countries (38)",
    )

    exclude_fees = st.sidebar.checkbox(
        "Exclude non-merchandise codes",
        value=False,
        help=(
            "Excludes codes like POST (postage), DOT, M (manual), BANK CHARGES, "
            "and AMAZONFEE from revenue and order totals."
        ),
    )

    filtered_sales = apply_filters(
        sales_df,
        start_date=pd.Timestamp(start_date),
        end_date=pd.Timestamp(end_date),
        countries=selected_countries or None,
        exclude_non_product_codes=exclude_fees,
    )
    filtered_cancels = apply_filters(
        cancels_df,
        start_date=pd.Timestamp(start_date),
        end_date=pd.Timestamp(end_date),
        countries=selected_countries or None,
        exclude_non_product_codes=exclude_fees,
    )

    st.sidebar.divider()
    st.sidebar.caption(
        f"Active rows: **{len(filtered_sales):,}** sales | "
        f"**{len(filtered_cancels):,}** cancellations"
    )
    st.sidebar.caption("Data source: UCI Online Retail (GBP £)")

    filter_info: Dict[str, object] = {
        "start_date": str(start_date),
        "end_date": str(end_date),
        "countries": selected_countries if selected_countries else ["All Countries"],
        "exclude_non_product_codes": exclude_fees,
    }
    return filtered_sales, filtered_cancels, filter_info


def format_currency(amount: float) -> str:
    """Format GBP amounts cleanly for display."""
    return f"{CURRENCY_SYMBOL}{amount:,.2f}"


def format_compact_currency(amount: float) -> str:
    """Format large GBP amounts compactly for KPI cards."""
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1_000_000:
        return f"{sign}{CURRENCY_SYMBOL}{abs_val / 1_000_000:.2f}M"
    if abs_val >= 1_000:
        return f"{sign}{CURRENCY_SYMBOL}{abs_val / 1_000:.1f}K"
    return f"{sign}{CURRENCY_SYMBOL}{abs_val:,.2f}"
