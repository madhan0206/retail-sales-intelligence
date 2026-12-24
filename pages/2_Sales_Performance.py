"""Module 2: Sales Performance Analysis."""

import streamlit as st

from src.data_analysis import (
    get_day_of_week_sales,
    get_hourly_sales,
    get_sales_trend,
)
from src.ui_helpers import (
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
    SECONDARY_COLOR,
    plot_bar_simple,
    plot_growth_bar,
    plot_revenue_trend,
)

setup_page("Sales Performance", "📅")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Sales Performance",
    f"Daily, weekly, monthly, and yearly sales trends ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

granularity = st.radio(
    "Select Time Granularity",
    options=["Daily", "Weekly", "Monthly", "Yearly"],
    index=2,
    horizontal=True,
)

trend_df = get_sales_trend(filtered_sales, granularity=granularity)

best_row = trend_df.loc[trend_df["Revenue"].idxmax()]
avg_period_rev = float(trend_df["Revenue"].mean())
total_orders = int(trend_df["Orders"].sum())
peak_orders_row = trend_df.loc[trend_df["Orders"].idxmax()]

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        f"Best {granularity} Period",
        str(best_row["Period"]),
        f"Revenue: {format_currency(best_row['Revenue'])}",
    )
with c2:
    render_kpi_card(
        f"Avg {granularity} Revenue",
        format_currency(avg_period_rev),
        f"Across {len(trend_df):,} periods",
    )
with c3:
    render_kpi_card(
        "Peak Order Period",
        str(peak_orders_row["Period"]),
        f"{int(peak_orders_row['Orders']):,} orders",
    )
with c4:
    valid_growth = trend_df["GrowthPct"].dropna()
    avg_growth = f"{valid_growth.mean():+.2f}%" if not valid_growth.empty else "N/A"
    render_kpi_card(
        "Avg Period Growth",
        avg_growth,
        f"Total Orders: {total_orders:,}",
    )

st.plotly_chart(
    plot_revenue_trend(trend_df, f"{granularity} Revenue & Order Trend", show_orders=True),
    width="stretch",
)

if len(trend_df) >= 2:
    st.plotly_chart(
        plot_growth_bar(trend_df, f"{granularity} Revenue Growth Rate (%)"),
        width="stretch",
    )

# Weekday & Hourly Purchasing Patterns
col_dow, col_hr = st.columns(2)
with col_dow:
    dow_df = get_day_of_week_sales(filtered_sales)
    st.plotly_chart(
        plot_bar_simple(
            dow_df,
            x_col="DayOfWeek",
            y_col="Revenue",
            title="Revenue by Day of Week",
            yaxis_title="Revenue (£)",
            color=PRIMARY_COLOR,
            currency=True,
        ),
        width="stretch",
    )
    if "Saturday" not in dow_df["DayOfWeek"].values:
        st.caption("Note: The authentic dataset contains no recorded Saturday transactions.")

with col_hr:
    hr_df = get_hourly_sales(filtered_sales)
    hr_df["HourLabel"] = hr_df["Hour"].astype(str).str.zfill(2) + ":00"
    st.plotly_chart(
        plot_bar_simple(
            hr_df,
            x_col="HourLabel",
            y_col="Orders",
            title="Orders by Hour of Day",
            yaxis_title="Orders",
            color=SECONDARY_COLOR,
            currency=False,
        ),
        width="stretch",
    )

# Yearly Comparison Summary
st.markdown("### Yearly Summary")
yearly_df = get_sales_trend(filtered_sales, "Yearly")
yc1, yc2 = st.columns([2, 3])
with yc1:
    st.plotly_chart(
        plot_bar_simple(
            yearly_df,
            x_col="Period",
            y_col="Revenue",
            title="Revenue by Calendar Year",
            yaxis_title="Revenue (£)",
            color=ACCENT_COLOR,
            height=300,
        ),
        width="stretch",
    )
with yc2:
    st.caption(
        "Note: Year 2010 contains December 2010 only (Dec 1–Dec 23), whereas 2011 covers "
        "January 1 to December 9, 2011."
    )
    show_df = yearly_df.copy()
    show_df["Revenue (£)"] = show_df["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_df["AOV (£)"] = show_df["AOV"].map(lambda x: f"£{x:,.2f}")
    st.dataframe(
        show_df[["Period", "Revenue (£)", "Orders", "Quantity", "Customers", "AOV (£)"]],
        hide_index=True,
        width="stretch",
    )

with st.expander(f"View Full {granularity} Data Table"):
    tbl = trend_df.copy()
    tbl["Revenue (£)"] = tbl["Revenue"].map(lambda x: f"£{x:,.2f}")
    tbl["AOV (£)"] = tbl["AOV"].map(lambda x: f"£{x:,.2f}")
    tbl["Growth (%)"] = tbl["GrowthPct"].map(lambda x: f"{x:+.2f}%" if x == x else "—")
    st.dataframe(
        tbl[["Period", "Revenue (£)", "Orders", "Quantity", "Customers", "AOV (£)", "Growth (%)"]],
        hide_index=True,
        width="stretch",
    )
