"""Module 6: Automated Business Insights Generator."""

import streamlit as st

from src.data_analysis import generate_business_insights
from src.ui_helpers import (
    load_all_data,
    render_insight_card,
    render_page_header,
    render_sidebar_filters,
    setup_page,
)

setup_page("Business Insights", "💡")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Automated Business Insights",
    f"Factual observations computed directly from your filtered transactions ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

insights = generate_business_insights(filtered_sales, filtered_cancels)

categories = sorted({item["category"] for item in insights})
category_options = ["All Categories"] + categories
if st.session_state.get("insights_category_filter") not in category_options:
    st.session_state["insights_category_filter"] = "All Categories"
selected_category = st.selectbox(
    "Filter Insights by Category",
    options=category_options,
    key="insights_category_filter",
)

visible_insights = (
    insights
    if selected_category == "All Categories"
    else [item for item in insights if item["category"] == selected_category]
)

st.markdown(
    '<div class="info-banner">'
    f"Showing <strong>{len(visible_insights)} data-backed insights</strong> dynamically computed "
    "from SQLite records. Change the sidebar date range or countries to recompute all insights in real time."
    "</div>",
    unsafe_allow_html=True,
)

col_left, col_right = st.columns(2)
for idx, insight in enumerate(visible_insights):
    target_col = col_left if idx % 2 == 0 else col_right
    with target_col:
        render_insight_card(
            category=insight["category"],
            title=insight["title"],
            detail=insight["detail"],
            metric=insight["metric"],
        )

# Downloadable text summary of insights
lines = [
    "Retail Sales Intelligence & Business Insights Summary",
    f"Date Range: {filter_info['start_date']} to {filter_info['end_date']}",
    f"Countries: {', '.join(filter_info['countries'])}",
    "",
]
for i, item in enumerate(insights, 1):
    lines.append(f"{i}. [{item['category']}] {item['title']} ({item['metric']})")
    lines.append(f"   {item['detail']}")
    lines.append("")

st.download_button(
    label="Download Insights Summary (.txt)",
    data="\n".join(lines).encode("utf-8"),
    file_name="business_insights_summary.txt",
    mime="text/plain",
)
