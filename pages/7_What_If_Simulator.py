"""Module 7: What-If Revenue Discount Simulator."""

import streamlit as st

from src.data_analysis import simulate_discount
from src.ui_helpers import (
    format_compact_currency,
    format_currency,
    load_all_data,
    render_kpi_card,
    render_page_header,
    render_sidebar_filters,
    setup_page,
)
from src.visualizations import plot_simulation_comparison

setup_page("What-If Simulator", "🧮")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "What-If Revenue Simulator (Simulation Only)",
    f"Explore hypothetical discount scenarios on filtered historical revenue ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

st.markdown(
    '<div class="warning-banner">'
    "<strong>Simulation Disclaimer:</strong> Every figure on this page is a <strong>hypothetical simulation</strong> "
    "based on historical revenue. This tool does <strong>not</strong> calculate profit or margin because the "
    "UCI Online Retail dataset does not include product cost (COGS)."
    "</div>",
    unsafe_allow_html=True,
)

ctrl1, ctrl2 = st.columns(2)
with ctrl1:
    discount_pct = st.slider(
        "Discount Percentage (%)",
        min_value=0.0,
        max_value=50.0,
        value=10.0,
        step=1.0,
        help="Hypothetical percentage reduction applied uniformly to UnitPrice.",
    )
with ctrl2:
    volume_lift_pct = st.slider(
        "Optional Assumed Demand / Volume Lift (%)",
        min_value=0.0,
        max_value=100.0,
        value=0.0,
        step=2.5,
        help="Leave at 0% to test pure price-discount impact; adjust to model higher order volume.",
    )

sim_summary, sim_df = simulate_discount(
    filtered_sales,
    discount_pct=discount_pct,
    volume_lift_pct=volume_lift_pct,
)

diff = sim_summary["revenue_difference"]
delta_cls = "kpi-pos" if diff >= 0 else "kpi-neg"

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Original Revenue",
        format_compact_currency(sim_summary["original_revenue"]),
        f"Exact: {format_currency(sim_summary['original_revenue'])}",
    )
with c2:
    render_kpi_card(
        "Simulated Revenue",
        format_compact_currency(sim_summary["simulated_revenue"]),
        f"Exact: {format_currency(sim_summary['simulated_revenue'])} (SIM)",
    )
with c3:
    delta_txt = format_compact_currency(diff)
    if diff > 0:
        delta_txt = f"+{delta_txt}"
    render_kpi_card(
        "Revenue Delta (SIM)",
        delta_txt,
        f"{sim_summary['revenue_change_pct']:+.2f}% vs original",
        delta_class=delta_cls,
    )
with c4:
    # Exact break-even volume lift formula: 1 / (1 - d) - 1
    break_even = ((1.0 / (1.0 - discount_pct / 100.0)) - 1.0) * 100.0 if discount_pct < 100 else 0.0
    render_kpi_card(
        "Break-Even Volume Lift",
        f"+{break_even:.1f}%",
        "Volume increase needed to match original revenue",
    )

st.plotly_chart(
    plot_simulation_comparison(
        sim_df,
        f"Original vs Simulated Monthly Revenue ({discount_pct:.0f}% Discount | +{volume_lift_pct:.1f}% Volume Lift — Simulation)",
    ),
    width="stretch",
)

with st.expander("View Month-by-Month Simulation Breakdown"):
    tbl = sim_df.copy()
    tbl["Original Revenue (£)"] = tbl["OriginalRevenue"].map(lambda x: f"£{x:,.2f}")
    tbl["Simulated Revenue (£)"] = tbl["SimulatedRevenue"].map(lambda x: f"£{x:,.2f}")
    tbl["Difference (£)"] = tbl["Difference"].map(
        lambda x: f"+£{x:,.2f}" if x > 0 else (f"-£{abs(x):,.2f}" if x < 0 else "£0.00")
    )
    st.dataframe(
        tbl[["Period", "Original Revenue (£)", "Simulated Revenue (£)", "Difference (£)"]],
        hide_index=True,
        width="stretch",
    )
