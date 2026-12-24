
"""Download the UCI dataset and prepare the SQLite database automatically."""

from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
import shutil

from src.config import RAW_DATA_DIR, RAW_EXCEL_PATH, DB_PATH
from src.data_cleaning import run_cleaning_pipeline
from src.database import build_database

DATASET_ZIP_URL = (
    "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
)


def download_dataset() -> None:
    """Download and extract the original UCI Excel dataset."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = RAW_DATA_DIR / "online_retail.zip"
    temp_path = RAW_DATA_DIR / "online_retail.zip.part"

    request = Request(
        DATASET_ZIP_URL,
        headers={"User-Agent": "RetailSalesIntelligence/1.0"},
    )

    try:
        with urlopen(request, timeout=60) as response:
            with open(temp_path, "wb") as output:
                shutil.copyfileobj(response, output)

        temp_path.replace(zip_path)

        with ZipFile(zip_path, "r") as archive:
            excel_member = next(
                (
                    name for name in archive.namelist()
                    if Path(name).name.lower() == "online retail.xlsx"
                ),
                None,
            )

            if excel_member is None:
                raise FileNotFoundError(
                    "Online Retail.xlsx was not found inside the UCI ZIP."
                )

            with archive.open(excel_member) as source:
                with open(RAW_EXCEL_PATH, "wb") as destination:
                    shutil.copyfileobj(source, destination)

    finally:
        if temp_path.exists():
            temp_path.unlink()


def ensure_data_ready() -> None:
    """Prepare dataset, cleaned CSVs, and SQLite database if missing."""
    if DB_PATH.exists():
        return

    if not RAW_EXCEL_PATH.exists():
        download_dataset()

    run_cleaning_pipeline()
    build_database()
