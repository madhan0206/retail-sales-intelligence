# Retail Sales Intelligence & Business Insights Platform
[![Live Demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://retail-sales-intelligence-fgnhmaxxvlbxnz6ac3zxw7.streamlit.app/)

**GitHub:** https://github.com/madhan0206/retail-sales-intelligence
An interactive retail business intelligence dashboard built with **Python, Pandas, NumPy, SQL, SQLite, Streamlit, Plotly, and Matplotlib** using the authentic **UCI Online Retail** dataset.

Designed as a clean, modular, intermediate-level final-year B.Tech CSE (Data Science) portfolio project — easy to understand, audit, and explain in technical interviews.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Problem Statement](#problem-statement)
3. [Objectives](#objectives)
4. [Technologies Used](#technologies-used)
5. [Dataset Source & Key Facts](#dataset-source--key-facts)
6. [Project Architecture](#project-architecture)
7. [Application Features](#application-features)
8. [Data Cleaning & SQL Reconciliation](#data-cleaning--sql-reconciliation)
9. [Installation & Local Setup](#installation--local-setup)
10. [How to Run the Application & Tests](#how-to-run-the-application--tests)
11. [Deployment (Streamlit Community Cloud)](#deployment-streamlit-community-cloud)
12. [Screenshots](#screenshots)
13. [Limitations & Future Enhancements](#limitations--future-enhancements)

---

## Project Overview

The **Retail Sales Intelligence & Business Insights Platform** transforms over **541,000 raw e-commerce/wholesale transaction rows** into a structured SQLite database and an interactive 8-page SaaS-style analytics web application. It helps stakeholders track revenue trends, inspect product performance and returns, analyze repeat customer behavior, compare international markets, run hypothetical discount simulations, and export executive CSV/PDF reports.

## Problem Statement

Raw retail transaction exports often contain missing customer identifiers, missing descriptions, duplicate entries, zero-price adjustments, accounting write-offs, and cancelled invoices mixed together with completed sales. Without proper cleaning and structured reporting, business owners risk overstating revenue, overlooking high-return items, or missing growth trends across products, customers, and regions.

## Objectives

- Build a repeatable, auditable data cleaning pipeline that separates valid sales from cancellations and invalid records.
- Store cleaned sales, cancelled/returned orders, and audit metadata in a normalized **SQLite** database with indexed queries.
- Compute accurate retail KPIs and answer key business questions using both **SQL** and **Pandas**.
- Deliver an intuitive, responsive multi-page **Streamlit** BI dashboard with interactive **Plotly** visualizations.
- Automatically generate factual, data-backed business insights and exportable **CSV** and **PDF** reports.

## Technologies Used

- **Language:** Python 3.14 (compatible with Python 3.10+)
- **Data Processing:** Pandas, NumPy, openpyxl (for reading `.xlsx`)
- **Database:** SQLite 3 & SQL
- **Dashboard & UI:** Streamlit
- **Visualizations:** Plotly (interactive web charts), Matplotlib (multi-page PDF report charts via `PdfPages`)
- **Testing:** Python `unittest` & Streamlit `AppTest`
- **Version Control:** Git & GitHub

## Dataset Source & Key Facts

- **Source:** [UCI Machine Learning Repository — Online Retail (ID 352)](https://archive.ics.uci.edu/dataset/352/online+retail)
- **Raw File:** `data/raw/Online Retail.xlsx` (541,909 rows × 8 columns)
- **Columns:** `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`
- **Date Range:** `2010-12-01 08:26:00` to `2011-12-09 12:50:00`
- **Currency:** GBP (`£`)
- **Note:** December 2011 ends on **December 9**, so it is a partial month. The dataset does **not** include product cost (COGS), so profit/margin cannot be calculated directly.

## Project Architecture

```text
retail-sales-intelligence/
├── app.py                          # Landing overview & data reconciliation audit
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation
├── INTERVIEW_PREPARATION.md        # Viva / interview Q&A guide
├── PROJECT_PROGRESS.md             # Phase-by-phase build log
├── .gitignore
├── .streamlit/
│   └── config.toml                 # Theme and server configuration
├── data/
│   ├── raw/                        # Original Online Retail.xlsx
│   └── processed/                  # Clean CSVs, cleaning_summary.json, retail_sales.db
├── database/
│   ├── schema.sql                  # SQLite tables & indexes
│   └── queries.sql                 # 12 analytical SQL queries
├── src/
│   ├── config.py                   # Centralized relative paths & constants
│   ├── data_cleaning.py            # Cleaning & cancellation separation pipeline
│   ├── database.py                 # SQLite build & safe query execution helpers
│   ├── kpi_calculations.py         # Reusable KPI & growth formulas
│   ├── data_analysis.py            # Trends, products, customers, geo, insights, simulator
│   ├── visualizations.py           # Cohesive Plotly chart builders
│   ├── report_generator.py         # CSV & Matplotlib PdfPages PDF report builders
│   └── ui_helpers.py               # Shared CSS, caching, sidebar filters & cards
├── pages/
│   ├── 1_Executive_Dashboard.py
│   ├── 2_Sales_Performance.py
│   ├── 3_Product_Intelligence.py
│   ├── 4_Customer_Insights.py
│   ├── 5_Geographic_Analysis.py
│   ├── 6_Business_Insights.py
│   ├── 7_What_If_Simulator.py
│   └── 8_Report_Generator.py
├── tests/
│   ├── test_cleaning.py
│   ├── test_kpis.py
│   └── test_analysis.py
└── screenshots/
```

## Application Features

| Module | Highlights |
|---|---|
| **Overview (`app.py`)** | High-level snapshot KPIs, module directory, live data-cleaning reconciliation table, methodology notes |
| **1. Executive Dashboard** | Total Revenue, Orders, AOV, Identified Customers, Products, Quantity Sold, Monthly Revenue & Orders chart, MoM Growth, Top 5 Countries & Products |
| **2. Sales Performance** | Daily / Weekly / Monthly / Yearly granularity toggle, growth rate chart, weekday & hourly patterns, yearly summary |
| **3. Product Intelligence** | Top 10 by revenue & quantity, 10 lowest-performing products, cumulative revenue share, non-merchandise filter, cancelled/returned orders tab, searchable catalog |
| **4. Customer Insights** | Identified customer base vs guest rows disclosure, repeat vs one-time breakdown, monthly new vs returning chart, rule-based segmentation, top 15/50 customers |
| **5. Geographic Analysis** | World choropleth map, Top 10 countries by revenue & customers, toggle to exclude UK for clearer international comparison, full country table |
| **6. Business Insights** | Automatically generated, data-backed observations filtered by category + downloadable `.txt` summary |
| **7. What-If Simulator** | Interactive discount (%) and optional volume-lift (%) simulator with break-even volume lift calculation — clearly labeled as revenue **simulation only** |
| **8. Report Generator** | Export filtered sales to CSV and build a 2-page A4 PDF report with KPIs, charts, filters, and insights |

## Data Cleaning & SQL Reconciliation

Exact row reconciliation recorded from the actual run (`data/processed/cleaning_summary.json`):

| Step | Row Count | Policy |
|---|---|---|
| Raw Excel rows loaded | `541,909` | Authentic UCI Online Retail.xlsx |
| Exact duplicates removed | `-5,268` | Identical rows across all 8 columns |
| Accounting adjustments removed | `-3` | `InvoiceNo` starting with `A` (bad debt) |
| Cancelled rows separated | `-9,251` | `InvoiceNo` starting with `C` (saved to `transactions_cancelled`; `3,836` unique invoices, `£893,979.73` return value) |
| Non-cancelled `Quantity <= 0` removed | `-1,336` | Stock write-offs / manual adjustments |
| Non-positive `UnitPrice <= 0` removed | `-1,174` | Zero-price / promotional entries |
| **Final clean sales rows** | **`524,877`** | Stored in `transactions_clean` (`£10,631,048.74` revenue, `19,959` orders) |

Key transparency decisions:
- **Guest checkouts (`132,185` clean sales rows with missing `CustomerID`)** are **kept** in revenue/order totals so sales are not understated, and **excluded** from customer counts and segmentation.
- **Non-merchandise codes (`2,309` rows such as `POST`, `DOT`, `M`, `BANK CHARGES`, `AMAZONFEE`)** are flagged (`IsNonProductCode = True`) so product rankings focus cleanly on merchandise while users can toggle them globally from the sidebar.
- **Cancelled invoices** are never silently dropped or treated as normal sales; they live in their own SQLite table (`transactions_cancelled`).

## Installation & Local Setup

```bash
# 1. Clone the repository (once published)
git clone <your-repo-url>
cd retail-sales-intelligence

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Place Online Retail.xlsx inside data/raw/
#    Download from: https://archive.ics.uci.edu/static/public/352/online+retail.zip

# 5. Run data cleaning and build SQLite database
python -m src.data_cleaning
python -m src.database
```

## How to Run the Application & Tests

```bash
# Launch the Streamlit dashboard locally
streamlit run app.py

# Run all unit tests
python -m unittest discover -s tests -v
```

## Deployment (Streamlit Community Cloud)

1. Push the repository to GitHub (ensure `data/processed/retail_sales.db` or processed CSVs are included — check GitHub's 100 MB file limit; note that raw Excel and SQLite size should be checked before pushing).
2. Open [share.streamlit.io](https://share.streamlit.io/) and connect your GitHub repository.
3. Set **Main file path** to `app.py`.
4. Dependencies are automatically installed from `requirements.txt`.
5. All file paths are resolved dynamically via `Path(__file__).resolve()` in `src/config.py`, so no machine-specific paths exist in the codebase.

> *Note:* Publishing to GitHub and deploying are left to your explicit action.

## Screenshots

Captured from the live local Streamlit application (`1440×900`) and stored in `screenshots/`:

- **Report Generator (CSV & PDF):** `screenshots/report_generator.png`

*(You can capture additional screenshots of the Executive Dashboard, Product Intelligence, Customer Insights, and Geographic Analysis pages locally while running `streamlit run app.py` and save them in `screenshots/`.)*

## Verification & Audit Summary

- **Independent Data Reconciliation:** Raw Excel (`541,909` rows), clean CSV, and SQLite (`transactions_clean`: `524,877` rows, `£10,631,048.74`; `transactions_cancelled`: `9,251` rows, `£893,979.73`) match identically with `0` anomalies and `0` invoice overlaps.
- **SQL & KPI Cross-Checks:** All `12` queries in `database/queries.sql` pass and match Python KPI calculations, 13-month trends, Top 10 merchandise products, Top 10 countries, and repeat vs. one-time customer counts.
- **Automated Tests:** `11/11` `unittest` checks pass; `compileall` clean; interactive Streamlit `AppTest` passed `app.py` and all 8 pages (filters, granularity switches, category dropdown, simulator sliders, single-day filter, PDF generation, and stale-PDF invalidation).
- **Live Browser Audit (`http://localhost:8501` at `1440×900`):** Verified interactive country filtering (`Germany`, `France`), `Weekly`/`Yearly` granularity switches, `Business Insights` category filtering, `What-If Simulator`, and `Report Generator` PDF build/download UI with zero errors.

## Limitations & Future Enhancements

- **No Cost / Profit Data:** The UCI dataset lacks COGS, so profit margins and net income cannot be calculated.
- **Partial Final Month:** December 2011 contains only 9 days (`2011-12-01` to `2011-12-09`), affecting MoM comparisons.
- **Future Enhancements:**
  - Add RFM (Recency, Frequency, Monetary) scoring and cohort retention heatmaps.
  - Add simple time-series sales forecasting (e.g., moving average / exponential smoothing).
  - Support uploading custom retail CSV files with column mapping.
  - Add scheduled database refresh and automated email report delivery.
