"""Module 5: Geographic Sales Analysis."""

import pandas as pd
import streamlit as st

from src.data_analysis import get_country_performance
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
    plot_world_choropleth,
)

setup_page("Geographic Analysis", "🌍")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Geographic Analysis",
    f"Country-wise revenue, top 10 markets, and international customer distribution ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters.")
    st.stop()

country_df = get_country_performance(filtered_sales)
top10_countries = country_df.head(10)
uk_row = country_df.loc[country_df["Country"] == "United Kingdom"]
uk_share = float(uk_row["RevenueSharePct"].iloc[0]) if not uk_row.empty else 0.0
intl_df = country_df.loc[country_df["Country"] != "United Kingdom"].copy()

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Active Countries",
        f"{len(country_df):,}",
        "With recorded sales",
    )
with c2:
    render_kpi_card(
        "Top Market",
        str(country_df.iloc[0]["Country"]),
        f"{country_df.iloc[0]['RevenueSharePct']:.1f}% revenue share",
    )
with c3:
    render_kpi_card(
        "UK Revenue Share",
        f"{uk_share:.1f}%",
        format_compact_currency(float(uk_row["Revenue"].iloc[0])) if not uk_row.empty else "Not in filter",
    )
with c4:
    intl_rev = float(intl_df["Revenue"].sum())
    render_kpi_card(
        "International Revenue",
        format_compact_currency(intl_rev),
        f"{len(intl_df)} markets outside UK",
    )

# World Choropleth Map
st.plotly_chart(
    plot_world_choropleth(country_df, "Global Sales Revenue Distribution (£)"),
    width="stretch",
)

# Toggle for comparing markets excluding United Kingdom (so UK doesn't dwarf smaller markets)
exclude_uk_chart = st.checkbox(
    "Exclude United Kingdom from bar comparison charts to inspect international markets clearly",
    value=False,
)

chart_source = intl_df.head(10) if (exclude_uk_chart and not intl_df.empty) else top10_countries
label_suffix = " (Excluding UK)" if (exclude_uk_chart and not intl_df.empty) else ""

col_rev, col_cust = st.columns(2)
with col_rev:
    st.plotly_chart(
        plot_horizontal_bar(
            chart_source,
            x_col="Revenue",
            y_col="Country",
            title=f"Top 10 Countries by Revenue{label_suffix}",
            xaxis_title="Revenue (£)",
            color=PRIMARY_COLOR,
            height=400,
        ),
        width="stretch",
    )
with col_cust:
    st.plotly_chart(
        plot_horizontal_bar(
            chart_source.sort_values("Customers", ascending=False),
            x_col="Customers",
            y_col="Country",
            title=f"Top Countries by Identified Customers{label_suffix}",
            xaxis_title="Unique Customers",
            color=ACCENT_COLOR,
            currency=False,
            height=400,
        ),
        width="stretch",
    )

col_donut, col_tbl = st.columns([2, 3])
with col_donut:
    if len(country_df) > 5:
        top5 = country_df.head(5)[["Country", "Revenue"]].copy()
        others_val = float(country_df.iloc[5:]["Revenue"].sum())
        donut_df = pd.concat(
            [top5, pd.DataFrame([{"Country": "All Other Markets", "Revenue": others_val}])],
            ignore_index=True,
        )
    else:
        donut_df = country_df[["Country", "Revenue"]].copy()
    st.plotly_chart(
        plot_donut(donut_df, "Country", "Revenue", "Revenue Share: Top Markets vs Others"),
        width="stretch",
    )

with col_tbl:
    st.markdown("### Country-wise Performance Table")
    show_c = country_df.copy()
    show_c["Revenue (£)"] = show_c["Revenue"].map(lambda x: f"£{x:,.2f}")
    show_c["AOV (£)"] = show_c["AOV"].map(lambda x: f"£{x:,.2f}")
    show_c["Share (%)"] = show_c["RevenueSharePct"].map(lambda x: f"{x:.2f}%")
    st.dataframe(
        show_c[["Country", "Revenue (£)", "Orders", "Customers", "Quantity", "AOV (£)", "Share (%)"]],
        hide_index=True,
        width="stretch",
    )
