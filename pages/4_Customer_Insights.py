"""Module 4: Customer Insights & Segmentation."""

import streamlit as st

from src.data_analysis import (
    get_customer_summary,
    get_new_vs_returning_monthly,
)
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
    plot_donut,
    plot_horizontal_bar,
    plot_new_vs_returning,
)

setup_page("Customer Insights", "👥")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Customer Insights",
    f"Top customers, repeat behavior, new vs returning trends, and customer segments ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

guest_rows = int((~filtered_sales["HasCustomerID"].astype(bool)).sum())
guest_rev = float(filtered_sales.loc[~filtered_sales["HasCustomerID"].astype(bool), "Revenue"].sum())
cust_df = get_customer_summary(filtered_sales)

if cust_df.empty:
    st.warning("No identified customers (with CustomerID) match the selected filters.")
    st.stop()

st.markdown(
    f'<div class="info-banner">'
    f"Customer-level metrics analyze <strong>{len(cust_df):,} identified customers</strong> (non-null "
    f"<code>CustomerID</code>). The <strong>{guest_rows:,} guest checkout rows</strong> "
    f"({format_currency(guest_rev)}) are excluded from customer segmentation to avoid grouping "
    "anonymous buyers together."
    "</div>",
    unsafe_allow_html=True,
)

repeat_df = cust_df.loc[cust_df["CustomerType"] == "Repeat"]
onetime_df = cust_df.loc[cust_df["CustomerType"] == "One-Time"]
repeat_rate = (len(repeat_df) / len(cust_df)) * 100.0
repeat_rev_share = (float(repeat_df["Revenue"].sum()) / float(cust_df["Revenue"].sum())) * 100.0
avg_cust_rev = float(cust_df["Revenue"].mean())

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Identified Customers",
        f"{len(cust_df):,}",
        f"Avg revenue: {format_currency(avg_cust_rev)}",
    )
with c2:
    render_kpi_card(
        "Repeat Customers",
        f"{len(repeat_df):,}",
        f"{repeat_rate:.1f}% of identified base",
    )
with c3:
    render_kpi_card(
        "Repeat Revenue Share",
        f"{repeat_rev_share:.1f}%",
        format_compact_currency(float(repeat_df["Revenue"].sum())),
    )
with c4:
    render_kpi_card(
        "One-Time Customers",
        f"{len(onetime_df):,}",
        format_compact_currency(float(onetime_df["Revenue"].sum())),
    )

# New vs Returning & Repeat Split
col_nvr, col_type = st.columns([3, 2])
with col_nvr:
    nvr_df = get_new_vs_returning_monthly(filtered_sales)
    st.plotly_chart(
        plot_new_vs_returning(nvr_df, "New vs Returning Customers by Month"),
        width="stretch",
    )
with col_type:
    type_summary = (
        cust_df.groupby("CustomerType", as_index=False)["Revenue"].sum()
    )
    st.plotly_chart(
        plot_donut(
            type_summary,
            names_col="CustomerType",
            values_col="Revenue",
            title="Revenue Share: Repeat vs One-Time",
        ),
        width="stretch",
    )

# Basic Customer Segmentation
st.markdown("### Basic Customer Segmentation")
st.caption(
    "Simple rule-based segments using purchase frequency (order count) and spend quartiles "
    "within the selected filter scope."
)
seg_summary = (
    cust_df.groupby("Segment", as_index=False)
    .agg(
        Customers=("CustomerID", "count"),
        TotalRevenue=("Revenue", "sum"),
        AvgOrders=("Orders", "mean"),
        AvgRevenue=("Revenue", "mean"),
    )
    .sort_values("TotalRevenue", ascending=False)
    .reset_index(drop=True)
)

sc1, sc2 = st.columns(2)
with sc1:
    st.plotly_chart(
        plot_horizontal_bar(
            seg_summary,
            x_col="TotalRevenue",
            y_col="Segment",
            title="Total Revenue by Customer Segment",
            xaxis_title="Revenue (£)",
            color=PRIMARY_COLOR,
            height=340,
        ),
        width="stretch",
    )
with sc2:
    st.plotly_chart(
        plot_horizontal_bar(
            seg_summary,
            x_col="Customers",
            y_col="Segment",
            title="Customer Count by Segment",
            xaxis_title="Customers",
            color=ACCENT_COLOR,
            currency=False,
            height=340,
        ),
        width="stretch",
    )

show_seg = seg_summary.copy()
show_seg["Total Revenue (£)"] = show_seg["TotalRevenue"].map(lambda x: f"£{x:,.2f}")
show_seg["Avg Revenue (£)"] = show_seg["AvgRevenue"].map(lambda x: f"£{x:,.2f}")
show_seg["Avg Orders"] = show_seg["AvgOrders"].map(lambda x: f"{x:.1f}")
st.dataframe(
    show_seg[["Segment", "Customers", "Total Revenue (£)", "Avg Revenue (£)", "Avg Orders"]],
    hide_index=True,
    width="stretch",
)

# Top 15 Customers
st.markdown("### Top 15 Customers by Revenue")
top_cust = cust_df.head(15).copy()
top_cust["CustomerLabel"] = "ID " + top_cust["CustomerID"] + " (" + top_cust["PrimaryCountry"] + ")"
st.plotly_chart(
    plot_horizontal_bar(
        top_cust,
        x_col="Revenue",
        y_col="CustomerLabel",
        title="Top 15 Identified Customers",
        xaxis_title="Revenue (£)",
        color=PRIMARY_COLOR,
        height=440,
    ),
    width="stretch",
)

with st.expander("View Top 50 Customers Detail Table"):
    show_top = cust_df.head(50).copy()
    show_top["Revenue (£)"] = show_top["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_top["AOV (£)"] = show_top["AOV"].map(lambda x: f"£{x:,.2f}")
    show_top["First Purchase"] = show_top["FirstPurchase"].dt.strftime("%Y-%m-%d")
    show_top["Last Purchase"] = show_top["LastPurchase"].dt.strftime("%Y-%m-%d")
    st.dataframe(
        show_top[
            [
                "CustomerID",
                "PrimaryCountry",
                "Segment",
                "Orders",
                "Quantity",
                "Revenue (£)",
                "AOV (£)",
                "First Purchase",
                "Last Purchase",
            ]
        ],
        hide_index=True,
        width="stretch",
    )
