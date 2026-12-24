"""Centralized relative paths and shared constants for the platform."""

from pathlib import Path

# Project root resolved relative to this file (works locally and on Streamlit Cloud)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data paths
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
RAW_EXCEL_PATH = RAW_DATA_DIR / "Online Retail.xlsx"
CLEAN_SALES_CSV = PROCESSED_DATA_DIR / "retail_sales_clean.csv"
CANCELLATIONS_CSV = PROCESSED_DATA_DIR / "retail_cancellations.csv"
CLEANING_SUMMARY_JSON = PROCESSED_DATA_DIR / "cleaning_summary.json"

# Database paths
DATABASE_DIR = PROJECT_ROOT / "database"
DB_PATH = PROCESSED_DATA_DIR / "retail_sales.db"
SCHEMA_SQL_PATH = DATABASE_DIR / "schema.sql"
QUERIES_SQL_PATH = DATABASE_DIR / "queries.sql"

# Screenshots directory
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"

# Currency symbol (UCI Online Retail dataset prices are in GBP / Pounds Sterling)
CURRENCY_SYMBOL = "£"
DATASET_SOURCE_URL = "https://archive.ics.uci.edu/dataset/352/online+retail"

# Non-merchandise / fee stock codes present in the authentic UCI dataset
NON_PRODUCT_CODES = {
    "POST",
    "DOT",
    "M",
    "C2",
    "D",
    "S",
    "BANK CHARGES",
    "AMAZONFEE",
    "CRUK",
    "B",
    "PADS",
}
