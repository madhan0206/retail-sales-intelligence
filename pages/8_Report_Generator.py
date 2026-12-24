"""Module 8: Report Generator (CSV Export & PDF Report)."""

import streamlit as st

from src.kpi_calculations import calculate_executive_kpis
from src.report_generator import export_filtered_csv, generate_pdf_report
from src.ui_helpers import (
    format_compact_currency,
    format_currency,
    load_all_data,
    render_kpi_card,
    render_page_header,
    render_sidebar_filters,
    setup_page,
)

setup_page("Report Generator", "📄")

sales_df, cancels_df, _ = load_all_data()
filtered_sales, filtered_cancels, filter_info = render_sidebar_filters(sales_df, cancels_df)

render_page_header(
    "Report Generator",
    f"Export filtered sales data to CSV or generate a formatted PDF executive report ({filter_info['start_date']} to {filter_info['end_date']}).",
)

if filtered_sales.empty:
    st.warning("No sales records match the selected filters. Cannot generate an empty report.")
    st.stop()

kpis = calculate_executive_kpis(filtered_sales, filtered_cancels)

st.markdown("### Active Report Scope")
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card("Sales Rows", f"{len(filtered_sales):,}", f"{kpis['total_orders']:,} orders")
with c2:
    render_kpi_card(
        "Total Revenue",
        format_compact_currency(kpis["total_revenue"]),
        f"Exact: {format_currency(kpis['total_revenue'])} | AOV: {format_currency(kpis['average_order_value'])}",
    )
with c3:
    render_kpi_card("Customers", f"{kpis['total_customers']:,}", f"{kpis['unique_countries']} countries")
with c4:
    countries_txt = ", ".join(filter_info["countries"])
    render_kpi_card(
        "Date & Filter Scope",
        f"{filter_info['start_date']}",
        f"to {filter_info['end_date']} | {countries_txt[:28]}",
    )

col_csv, col_pdf = st.columns(2)

with col_csv:
    st.markdown("### Export Filtered Data (CSV)")
    st.write(
        "Download the currently filtered clean sales transactions table as a UTF-8 CSV file "
        "for further analysis in Excel, Python, or SQL tools."
    )
    export_cols = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "SaleDate",
        "UnitPrice",
        "Revenue",
        "CustomerID",
        "Country",
        "IsNonProductCode",
    ]
    available_cols = [c for c in export_cols if c in filtered_sales.columns]
    csv_bytes = export_filtered_csv(filtered_sales[available_cols])
    st.download_button(
        label=f"Download Filtered Sales CSV ({len(filtered_sales):,} rows)",
        data=csv_bytes,
        file_name=f"retail_sales_{filter_info['start_date']}_to_{filter_info['end_date']}.csv",
        mime="text/csv",
        type="primary",
    )

with col_pdf:
    st.markdown("### Generate Executive PDF Report")
    st.write(
        "Builds a formatted 2-page A4 PDF using Matplotlib containing your active date range, "
        "filters, KPI summary cards, Monthly Revenue Trend, Top Countries, Top Products, and "
        "automated business insights."
    )
    active_filter_signature = (
        str(filter_info["start_date"]),
        str(filter_info["end_date"]),
        tuple(filter_info["countries"]),
        bool(filter_info["exclude_non_product_codes"]),
    )
    if st.session_state.get("generated_pdf_filter_sig") != active_filter_signature:
        st.session_state.pop("generated_pdf_bytes", None)
        st.session_state.pop("generated_pdf_name", None)
        st.session_state.pop("generated_pdf_filter_sig", None)

    if st.button("Build PDF Report", type="primary"):
        with st.spinner("Rendering charts and building PDF report..."):
            pdf_bytes = generate_pdf_report(filtered_sales, filtered_cancels, filter_info)
            st.session_state["generated_pdf_bytes"] = pdf_bytes
            st.session_state["generated_pdf_filter_sig"] = active_filter_signature
            st.session_state["generated_pdf_name"] = (
                f"retail_insights_report_{filter_info['start_date']}_to_{filter_info['end_date']}.pdf"
            )
        st.success("PDF report generated successfully! Click below to download.")

    if "generated_pdf_bytes" in st.session_state:
        st.download_button(
            label="Download PDF Report",
            data=st.session_state["generated_pdf_bytes"],
            file_name=st.session_state.get("generated_pdf_name", "retail_insights_report.pdf"),
            mime="application/pdf",
        )

with st.expander("Preview First 20 Filtered Records"):
    st.dataframe(filtered_sales[available_cols].head(20), hide_index=True, width="stretch")
