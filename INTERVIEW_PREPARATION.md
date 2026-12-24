# Interview Preparation Guide — Retail Sales Intelligence & Business Insights Platform

This guide prepares you to explain your project clearly, honestly, and confidently in a technical interview or final-year viva. Every number and design choice below comes directly from the actual implementation and authentic UCI Online Retail dataset.

---

## 1. Two-Minute Project Explanation (Simple English)

> "My final-year project is the **Retail Sales Intelligence & Business Insights Platform**. I built it using Python, Pandas, NumPy, SQL, SQLite, Plotly, Matplotlib, and Streamlit on the authentic UCI Online Retail dataset, which has **541,909 raw transactions** from a UK-based online gift retailer between December 2010 and December 2011.
>
> Instead of putting everything into one giant script, I structured it cleanly into separate layers: a **data cleaning pipeline** that fixes missing values, removes duplicates, and separates cancelled orders into their own table; a **SQLite database** with indexes and 12 business SQL queries; reusable **KPI and analytics modules**; and an **8-page interactive SaaS-style Streamlit dashboard**.
>
> Users can explore monthly/daily/weekly/yearly sales, top and bottom products, cancelled orders and returns, repeat vs one-time customers, country-wise revenue on a world map, automatically generated factual insights, a discount what-if revenue simulator, and export filtered CSVs or a formatted 2-page PDF report."

---

## 2. Problem Statement

Retail businesses collect thousands of raw transaction rows daily, but raw exports contain noisy data:
- Missing `CustomerID` and `Description` values
- Duplicate rows
- Cancelled invoices (`InvoiceNo` starting with `C`)
- Bad-debt accounting adjustments (`InvoiceNo` starting with `A`)
- Negative quantities and zero/negative prices
- Non-merchandise fee codes like `POST` (postage), `DOT`, `BANK CHARGES`, and `AMAZONFEE`

If analysts run averages or sums directly on raw data, revenue, order counts, and product rankings become inaccurate. This platform solves that by enforcing clean data engineering first, then delivering trusted interactive analytics.

---

## 3. Why This Project Was Selected

- Uses a **real, widely recognized public dataset** (UCI Online Retail) rather than synthetic or toy data.
- Demonstrates end-to-end **data science & analytics fundamentals**: ingestion, cleaning, SQL schema design, query optimization, KPI modeling, visualization, testing, and reporting.
- Stays **intermediate and explainable** — every single line of code, SQL query, and chart can be justified cleanly without unnecessary heavyweight infrastructure.

---

## 4. Architecture Explanation

1. **Raw Layer (`data/raw/`):** Original `Online Retail.xlsx` (23.7 MB, 541,909 rows).
2. **ETL / Cleaning Layer (`src/data_cleaning.py`):** Loads Excel, cleans types/whitespace, deduplicates, separates cancellations from sales, flags guest rows and non-merchandise codes, calculates `Revenue`, and outputs clean CSVs plus `cleaning_summary.json`.
3. **Database Layer (`database/schema.sql`, `database/queries.sql`, `src/database.py`):** Loads clean sales into `transactions_clean`, cancellations into `transactions_cancelled`, and audit metrics into `cleaning_audit` with SQLite indexes on commonly filtered columns (`SaleDate`, `YearMonth`, `Country`, `StockCode`, `CustomerID`, `InvoiceNo`).
4. **Analytics Layer (`src/kpi_calculations.py`, `src/data_analysis.py`):** Reusable Pandas functions for KPIs, time trends, product/customer/country metrics, automated insight generation, and discount simulation.
5. **Presentation & Reporting Layer (`src/visualizations.py`, `src/ui_helpers.py`, `src/report_generator.py`, `app.py`, `pages/*.py`):** Cohesive Streamlit multi-page UI with Plotly interactive charts and Matplotlib `PdfPages` PDF export.
6. **Verification Layer (`tests/*.py`):** 11 automated `unittest` checks covering cleaning rules, KPI math, filters, insights, simulation, exports, and SQLite database integrity.

---

## 5. Data Cleaning Explanation (Exact Numbers)

- Started with **`541,909`** raw rows.
- Removed **`5,268`** exact duplicate rows.
- Removed **`3`** accounting adjustment rows (`InvoiceNo` starting with `A`, including 2 bad-debt rows with `UnitPrice = -11062.06`).
- Separated **`9,251`** cancelled/return rows (`InvoiceNo` starting with `C`, `3,836` unique invoices, `£893,979.73` return value) into `transactions_cancelled` so they are never mixed with normal sales.
- Removed **`1,336`** non-cancelled rows with `Quantity <= 0` (stock write-offs / manual adjustments).
- Removed **`1,174`** remaining rows with `UnitPrice <= 0`.
- Result: **`524,877`** valid completed sales rows totaling **`£10,631,048.74`** across **`19,959`** orders, **`4,338`** identified customers, and **`38`** countries.
- **Missing `Description` (1,454 raw rows):** Filled with `"Unknown Product"`.
- **Missing `CustomerID` (`132,185` clean sales rows):** Flagged with `HasCustomerID = False`. Kept in revenue/order totals so sales aren't artificially reduced by ~25%, and excluded from customer-level counts and segments.
- **Non-merchandise codes (`2,309` clean sales rows):** Flagged with `IsNonProductCode = True` (`POST`, `DOT`, `M`, `C2`, `D`, `S`, `BANK CHARGES`, `AMAZONFEE`, `CRUK`, `B`, `PADS`) so product rankings reflect real merchandise by default.

---

## 6. SQL Queries Explanation

In `database/queries.sql`, we wrote 12 core SQLite queries demonstrating:
- **Aggregations & `COUNT(DISTINCT ...)`:** Executive KPIs and AOV.
- **Conditional Aggregation (`CASE WHEN`):** Counting only identified customers (`HasCustomerID = 1`) and classifying Repeat vs One-Time buyers.
- **Common Table Expressions (`WITH` / CTEs):** Monthly trend staging and customer order frequency staging.
- **Window Functions (`LAG(...) OVER (ORDER BY YearMonth)`):** Computing exact Month-over-Month revenue growth percentage directly in SQL.
- **Subquery Percentage Share:** Country revenue divided by total revenue.
- **Indexes:** Speeding up `GROUP BY` and `WHERE` clauses on 524K+ rows.

---

## 7. KPI Formulas

| KPI | Formula |
|---|---|
| **Line Revenue** | `Quantity × UnitPrice` |
| **Total Revenue** | `SUM(Revenue)` across valid completed sales |
| **Total Orders** | `COUNT(DISTINCT InvoiceNo)` |
| **Total Customers** | `COUNT(DISTINCT CustomerID)` where `HasCustomerID = True` |
| **Average Order Value (AOV)** | `Total Revenue ÷ Total Orders` |
| **MoM Revenue Growth (%)** | `((Current Month Rev − Previous Month Rev) ÷ |Previous Month Rev|) × 100` |
| **Cancellation Rate (%)** | `(Cancelled Invoices ÷ (Completed Orders + Cancelled Invoices)) × 100` |
| **Net Revenue After Returns** | `Total Revenue − Total Return Value` |
| **Product Revenue Share (%)** | `(Product Revenue ÷ Total Merchandise Revenue) × 100` |
| **Break-Even Volume Lift (%)** | `((1 ÷ (1 − discount_pct / 100)) − 1) × 100` |

---

## 8. Challenges Faced & How They Were Solved

1. **Slow Excel Loading:** Reading the 23.7 MB `.xlsx` file took ~36 seconds every time. *Solution:* Converted raw Excel once into cleaned CSVs and an indexed SQLite database, plus `@st.cache_data` in Streamlit.
2. **Handling Cancelled Transactions Properly:** Simply dropping `C`-prefixed invoices hides a real business cost (`£893,979.73` in returns). *Solution:* Saved them separately in `transactions_cancelled` and built a dedicated Returns tab.
3. **Keeping Total Revenue Accurate Despite Missing `CustomerID`:** Dropping ~25% of rows with null `CustomerID` would misstate total sales. *Solution:* Added a `HasCustomerID` flag to retain guest rows in sales totals while excluding them from customer segmentation.
4. **Non-Merchandise Fee Codes Skewing Product Rankings:** Codes like `POST` and `DOT` appear near the top of raw revenue rankings. *Solution:* Flagged them via `IsNonProductCode` and defaulted product rankings to merchandise only, with a user toggle.
5. **Partial Final Month (December 2011):** Dataset ends on `2011-12-09`, making MoM growth look sharply negative (`-57.59%`). *Solution:* Explicitly surfaced a warning banner and noted this in automated insights and README.
6. **PDF Generation Without Extra Heavy Frameworks:** *Solution:* Used Matplotlib's built-in `PdfPages` to generate clean 2-page A4 reports with KPI cards, charts, and wrapped business insights.

---

## 9. Limitations

- **No COGS / Product Cost:** Cannot compute true profit, gross margin, or discount impact on profit.
- **Historical Data Window:** Covers ~12.3 months (Dec 2010–Dec 9, 2011), limiting multi-year seasonality analysis.
- **Anonymous Checkouts:** ~25.18% of clean sales rows lack a `CustomerID` and cannot be attributed to specific buyers.
- **No Saturday Transactions:** The UK wholesale dataset records activity Sunday–Friday only.

---

## 10. 20 Possible Interview Questions & Answers

**Q1. What is the main business goal of your project?**
A: To convert raw retail transaction logs into an accurate, interactive BI dashboard that tracks sales trends, identifies top merchandise and high-value customers, quantifies cancellations/returns, compares countries, and supports reporting.

**Q2. Why did you choose SQLite instead of PostgreSQL or MySQL?**
A: SQLite is lightweight, serverless, built into Python, requires zero infrastructure setup, and handles 524K+ rows in milliseconds with proper indexes — making the project completely portable and ideal for local execution and Streamlit deployment.

**Q3. How did you handle cancelled invoices?**
A: Invoices starting with `'C'` (`9,251` deduplicated rows, `3,836` invoices, `£893,979.73` return value) are explicitly separated into `transactions_cancelled` instead of being deleted or treated as positive sales. They are analyzed separately in Product Intelligence and factored into Net Revenue After Returns.

**Q4. Why didn't you drop rows with missing `CustomerID`?**
A: About 25.18% of clean sales rows (`132,185` rows) have no `CustomerID`. Dropping them would erase a huge portion of real sales revenue and orders. Instead, I flagged them (`HasCustomerID = False`) so revenue KPIs stay accurate while customer-level metrics only count identified customers.

**Q5. How did you detect and remove exact duplicates?**
A: Using Pandas `df.duplicated()` across all columns after standardizing text whitespace and types, which identified and removed `5,268` exact duplicate rows.

**Q6. What are the `A`-prefixed invoices in this dataset?**
A: They are 3 accounting adjustment rows (`Adjust bad debt`), two of which had negative unit prices (`-£11,062.06`). They aren't customer purchases, so they were removed during cleaning and logged in the audit summary.

**Q7. Why is December 2011 revenue lower than November 2011?**
A: Because the dataset ends on `2011-12-09` (only 9 days of trading), whereas November 2011 (`£1,503,866.78`) is a full 30-day peak pre-holiday month. My dashboard explicitly displays a partial-month note so stakeholders don't misread the `-57.59%` drop.

**Q8. Why did you flag `POST`, `DOT`, and `M` stock codes?**
A: They represent non-merchandise charges (postage, Dotcom postage, manual fees), not physical retail products. Flagging them lets users see real top products (like `REGENCY CAKESTAND 3 TIER`) while still allowing reconciliation against full invoice totals.

**Q9. What SQL window function did you use and why?**
A: I used `LAG(revenue) OVER (ORDER BY YearMonth)` inside a CTE to fetch the previous month's revenue and compute Month-over-Month growth percentage directly in SQL without self-joins.

**Q10. How did you optimize SQLite query performance?**
A: I created B-tree indexes on `SaleDate`, `YearMonth`, `Country`, `StockCode`, `CustomerID`, and `InvoiceNo` in `schema.sql`.

**Q11. How do you distinguish Repeat vs One-Time customers?**
A: By grouping identified transactions by `CustomerID` and counting distinct `InvoiceNo` values. Customers with `Orders > 1` are Repeat (`2,845` customers, `65.58%` of the identified base, generating `£8,273,219.33`), and those with `Orders == 1` are One-Time (`1,493` customers).

**Q12. How does your customer segmentation work?**
A: It uses clear, explainable rules combining order count and revenue quartiles (40th and 75th percentiles) within the selected filter scope: *VIP / High Value*, *Loyal Repeat*, *Frequent Low Spend*, *High-Spend One-Time*, and *Occasional / One-Time*.

**Q13. Why does the What-If Simulator not show profit?**
A: Because the UCI Online Retail dataset does not include product cost (COGS) or shipping/operating expenses. Claiming profit would require fabricating assumptions, so the simulator strictly models hypothetical **revenue** and clearly labels all outputs as simulations.

**Q14. What is the Break-Even Volume Lift formula in your simulator?**
A: If you apply a discount of $d\%$ (as a fraction $d$), the new unit price is $(1 - d)$ of original. To earn the same total revenue, volume must rise by $\left(\frac{1}{1 - d} - 1\right) \times 100\%$. For example, a 10% discount needs an **11.1%** increase in volume just to keep revenue flat.

**Q15. How did you make sure all 8 pages stay consistent?**
A: Every page loads from the same cached SQLite helper (`load_all_data`) and passes data through the same `render_sidebar_filters` and `apply_filters` functions in `src/ui_helpers.py` and `src/data_analysis.py`.

**Q16. Why did you use both Plotly and Matplotlib?**
A: **Plotly** powers interactive browser charts (hover tooltips, zoom, choropleth maps), while **Matplotlib** (`PdfPages`) renders crisp static vector/high-DPI charts embedded directly inside the downloadable 2-page PDF report without needing extra PDF frameworks.

**Q17. How did you make your Automated Business Insights trustworthy?**
A: Zero text is hardcoded with fabricated numbers. Every insight card uses Python f-strings populated directly from live KPI, trend, product, customer, country, and cancellation DataFrames computed under the active sidebar filters.

**Q18. How did you test your project?**
A: I wrote 11 unit tests using Python's built-in `unittest` covering cleaning rules, KPI math, edge cases (empty DataFrames, zero-division growth), filtering, insights, simulator validation, CSV/PDF export bytes, and SQLite row/revenue integrity — plus automated Streamlit `AppTest` checks on `app.py` and all 8 pages.

**Q19. What is the difference between `Total Revenue` and `Net Revenue After Returns` in your dashboard?**
A: `Total Revenue` (`£10,631,048.74`) sums all valid completed sales rows. `Net Revenue After Returns` (`£9,737,069.01`) subtracts the total return value of separated cancelled invoices (`£893,979.73`).

**Q20. If you had two more weeks, what would you improve?**
A: I would add RFM (Recency-Frequency-Monetary) scoring, monthly cohort retention heatmaps, a basic statistical sales forecast using moving averages or exponential smoothing, and a file-upload mapper so users could analyze their own retail CSV datasets.
