"""Module 3: Product Intelligence & Returns Analysis."""

import streamlit as st

from src.data_analysis import (
    get_cancellations_by_product,
    get_product_performance,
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
    DANGER_COLOR,
    PRIMARY_COLOR,
    SECONDARY_COLOR,
    plot_horizontal_bar,
)

setup_page("Product Intelligence", "📦")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Product Intelligence",
    f"Top & lowest-performing products, revenue contribution, and returns analysis ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

merch_only = st.checkbox(
    "Focus product rankings on merchandise StockCodes only (recommended)",
    value=True,
    help="Excludes postage, DOT, manual fee, bank charge, and Amazon fee codes from rankings.",
)

prod_df = get_product_performance(filtered_sales, merchandise_only=merch_only)
cancel_prod_df = get_cancellations_by_product(filtered_cancels, top_n=10)

if prod_df.empty:
    st.warning("No product rows match the current merchandise filter.")
    st.stop()

top10 = prod_df.head(10)
bottom10 = prod_df.sort_values("Revenue", ascending=True).head(10)
top_qty = prod_df.sort_values("Quantity", ascending=False).head(10)

top10_share = float(top10["RevenueSharePct"].sum())
total_cancel_val = float(filtered_cancels["ReturnValue"].sum()) if not filtered_cancels.empty else 0.0
total_cancel_inv = int(filtered_cancels["InvoiceNo"].nunique()) if not filtered_cancels.empty else 0
total_return_qty = int(filtered_cancels["ReturnQuantity"].sum()) if not filtered_cancels.empty else 0

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Distinct Products",
        f"{len(prod_df):,}",
        "Merchandise only" if merch_only else "Includes service/fee codes",
    )
with c2:
    render_kpi_card(
        "Top 10 Revenue Share",
        f"{top10_share:.2f}%",
        f"Top item: {top10.iloc[0]['StockCode']}",
    )
with c3:
    render_kpi_card(
        "Cancelled Invoices",
        f"{total_cancel_inv:,}",
        f"{total_return_qty:,} units returned",
    )
with c4:
    render_kpi_card(
        "Total Return Value",
        format_compact_currency(total_cancel_val),
        f"Exact: {format_currency(total_cancel_val)}",
    )

# Tabs for clean organization
tab_top, tab_low, tab_returns = st.tabs(
    ["Top Products", "Lowest-Performing Products", "Cancelled Orders & Returns"]
)

with tab_top:
    t1, t2 = st.columns(2)
    with t1:
        st.plotly_chart(
            plot_horizontal_bar(
                top10,
                x_col="Revenue",
                y_col="Description",
                title="Top 10 Products by Revenue",
                xaxis_title="Revenue (£)",
                color=PRIMARY_COLOR,
                height=420,
            ),
            width="stretch",
        )
    with t2:
        st.plotly_chart(
            plot_horizontal_bar(
                top_qty,
                x_col="Quantity",
                y_col="Description",
                title="Top 10 Products by Quantity Sold",
                xaxis_title="Units Sold",
                color=ACCENT_COLOR,
                currency=False,
                height=420,
            ),
            width="stretch",
        )

    st.markdown("### Top 10 Products — Revenue Contribution Table")
    show_top = top10.copy()
    show_top["Revenue (£)"] = show_top["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_top["Avg Price (£)"] = show_top["AvgUnitPrice"].map(lambda x: f"£{x:,.2f}")
    show_top["Share (%)"] = show_top["RevenueSharePct"].map(lambda x: f"{x:.2f}%")
    show_top["Cumulative (%)"] = show_top["CumulativeSharePct"].map(lambda x: f"{x:.2f}%")
    st.dataframe(
        show_top[["StockCode", "Description", "Revenue (£)", "Quantity", "Orders", "Avg Price (£)", "Share (%)", "Cumulative (%)"]],
        hide_index=True,
        width="stretch",
    )

with tab_low:
    st.caption(
        "Products with the lowest total revenue in the selected period. Use this table to spot "
        "slow-moving inventory, clearance candidates, or legacy StockCodes."
    )
    st.plotly_chart(
        plot_horizontal_bar(
            bottom10,
            x_col="Revenue",
            y_col="Description",
            title="10 Lowest-Performing Products by Revenue",
            xaxis_title="Revenue (£)",
            color=SECONDARY_COLOR,
            height=400,
        ),
        width="stretch",
    )
    show_low = bottom10.copy()
    show_low["Revenue (£)"] = show_low["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_low["Avg Price (£)"] = show_low["AvgUnitPrice"].map(lambda x: f"£{x:,.2f}")
    st.dataframe(
        show_low[["StockCode", "Description", "Revenue (£)", "Quantity", "Orders", "Avg Price (£)"]],
        hide_index=True,
        width="stretch",
    )

with tab_returns:
    st.markdown(
        '<div class="warning-banner">'
        "<strong>Cancellation Handling:</strong> Cancelled invoices (<code>InvoiceNo</code> starting "
        "with <code>C</code>) are stored separately in <code>transactions_cancelled</code> and are "
        "<strong>never silently included</strong> in completed sales totals."
        "</div>",
        unsafe_allow_html=True,
    )
    if cancel_prod_df.empty:
        st.info("No cancelled transactions match the selected filters.")
    else:
        st.plotly_chart(
            plot_horizontal_bar(
                cancel_prod_df,
                x_col="ReturnValue",
                y_col="Description",
                title="Top 10 Returned / Cancelled Items by Value",
                xaxis_title="Return Value (£)",
                color=DANGER_COLOR,
                height=420,
            ),
            width="stretch",
        )
        show_ret = cancel_prod_df.copy()
        show_ret["Return Value (£)"] = show_ret["ReturnValue"].map(lambda x: f"£{x:,.2f}")
        st.dataframe(
            show_ret[["StockCode", "Description", "CancelledInvoices", "ReturnQuantity", "Return Value (£)"]],
            hide_index=True,
            width="stretch",
        )

    # Searchable catalog explorer
with st.expander("Search Full Product Catalog Table"):
    search_term = st.text_input("Filter by StockCode or Description", "")
    cat_df = prod_df.copy()
    if search_term.strip():
        mask = cat_df["StockCode"].str.contains(search_term, case=False, na=False) | cat_df[
            "Description"
        ].str.contains(search_term, case=False, na=False)
        cat_df = cat_df.loc[mask]
    show_cat = cat_df.head(200).copy()
    show_cat["Revenue (£)"] = show_cat["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_cat["Avg Price (£)"] = show_cat["AvgUnitPrice"].map(lambda x: f"£{x:,.2f}")
    show_cat["Share (%)"] = show_cat["RevenueSharePct"].map(lambda x: f"{x:.2f}%")
    st.dataframe(
        show_cat[["StockCode", "Description", "Revenue (£)", "Quantity", "Orders", "Avg Price (£)", "Share (%)"]],
        hide_index=True,
        width="stretch",
    )
