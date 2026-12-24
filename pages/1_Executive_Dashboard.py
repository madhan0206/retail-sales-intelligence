"""Module 1: Executive Dashboard."""

import streamlit as st

from src.data_analysis import (
    get_country_performance,
    get_product_performance,
    get_sales_trend,
)
from src.kpi_calculations import calculate_executive_kpis, calculate_latest_month_growth
from src.ui_helpers import (
    format_compact_currency,
    format_currency,
    load_all_data,
    render_kpi_card,
    render_page_header,
    render_sidebar_filters,
    setup_page,
)
from src.visualizations import (
    ACCENT_COLOR,
    PRIMARY_COLOR,
    plot_growth_bar,
    plot_horizontal_bar,
    plot_revenue_trend,
)

setup_page("Executive Dashboard", "📈")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Executive Dashboard",
    f"Business performance snapshot from {filter_info['start_date']} to {filter_info['end_date']}.",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters. Adjust the date range or countries.")
    st.stop()

kpis = calculate_executive_kpis(filtered_sales, filtered_cancels)
mom = calculate_latest_month_growth(filtered_sales)

# Primary KPI row (6 core requested KPIs across 2 balanced rows of 3 or 6 compact cards)
r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    growth_text = ""
    delta_cls = ""
    if mom["growth_pct"] is not None:
        growth_text = f"Latest MoM ({mom['current_month']} vs {mom['previous_month']}): {mom['growth_pct']:+.2f}%"
        delta_cls = "kpi-pos" if mom["growth_pct"] >= 0 else "kpi-neg"
    else:
        growth_text = f"Net after returns: {format_currency(kpis['net_revenue_after_returns'])}"
    render_kpi_card(
        "Total Revenue",
        format_currency(kpis["total_revenue"]),
        growth_text,
        delta_class=delta_cls,
    )
with r1c2:
    render_kpi_card(
        "Total Orders",
        f"{kpis['total_orders']:,}",
        f"{kpis['cancelled_orders']:,} cancelled ({kpis['cancellation_rate_pct']:.1f}% of all invoices)",
    )
with r1c3:
    render_kpi_card(
        "Average Order Value",
        format_currency(kpis["average_order_value"]),
        "Total Revenue / Total Orders",
    )

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    render_kpi_card(
        "Total Customers (Identified)",
        f"{kpis['total_customers']:,}",
        f"{kpis['guest_rows']:,} guest line items retained in revenue",
    )
with r2c2:
    render_kpi_card(
        "Total Products (StockCodes)",
        f"{kpis['total_products']:,}",
        f"Across {kpis['unique_countries']} countries",
    )
with r2c3:
    render_kpi_card(
        "Total Quantity Sold",
        f"{kpis['total_quantity']:,}",
        f"Return value (cancelled): {format_compact_currency(kpis['return_value'])}",
    )

# Monthly Sales Trend & Revenue Comparison
st.markdown("---")
monthly_trend = get_sales_trend(filtered_sales, "Monthly")
col_trend, col_growth = st.columns([3, 2])
with col_trend:
    st.plotly_chart(
        plot_revenue_trend(monthly_trend, "Monthly Revenue & Order Volume", show_orders=True),
        width="stretch",
    )
with col_growth:
    st.plotly_chart(
        plot_growth_bar(monthly_trend, "Month-over-Month Revenue Growth (%)"),
        width="stretch",
    )

if "2011-12" in monthly_trend["Period"].values:
    st.markdown(
        '<div class="warning-banner">'
        "<strong>Partial month note:</strong> December 2011 ends on <code>2011-12-09</code> in the "
        "UCI Online Retail dataset, so its monthly revenue and MoM comparison reflect only 9 days of trading."
        "</div>",
        unsafe_allow_html=True,
    )

# Snapshot Comparisons: Top Countries & Top Products
col_c, col_p = st.columns(2)
with col_c:
    top_countries = get_country_performance(filtered_sales).head(5)
    st.plotly_chart(
        plot_horizontal_bar(
            top_countries,
            x_col="Revenue",
            y_col="Country",
            title="Top 5 Countries by Revenue",
            xaxis_title="Revenue (£)",
            color=PRIMARY_COLOR,
            height=340,
        ),
        width="stretch",
    )
with col_p:
    top_products = get_product_performance(filtered_sales, merchandise_only=True).head(5)
    st.plotly_chart(
        plot_horizontal_bar(
            top_products,
            x_col="Revenue",
            y_col="Description",
            title="Top 5 Merchandise Products by Revenue",
            xaxis_title="Revenue (£)",
            color=ACCENT_COLOR,
            height=340,
        ),
        width="stretch",
    )

with st.expander("View Monthly Revenue Comparison Table"):
    display_df = monthly_trend.copy()
    display_df["Revenue (£)"] = display_df["Revenue"].map(lambda x: f"£{x:,.2f}")
    display_df["AOV (£)"] = display_df["AOV"].map(lambda x: f"£{x:,.2f}")
    display_df["MoM Growth (%)"] = display_df["GrowthPct"].map(
        lambda x: f"{x:+.2f}%" if x == x else "—"
    )
    st.dataframe(
        display_df[["Period", "Revenue (£)", "Orders", "Quantity", "Customers", "AOV (£)", "MoM Growth (%)"]],
        hide_index=True,
        width="stretch",
    )
