"""Download the UCI Default of Credit Card Clients workbook.

The raw workbook is intentionally not committed to version control.
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
ZIP_PATH = RAW_DIR / "uci_default_credit_card_clients.zip"
EXCEL_PATH = RAW_DIR / "default of credit card clients.xls"
DATA_URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"


def download_data(force: bool = False) -> Path:
    """Download and extract the original UCI XLS file; return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if EXCEL_PATH.exists() and not force:
        print(f"Dataset already exists: {EXCEL_PATH}")
        return EXCEL_PATH

    response = requests.get(DATA_URL, timeout=60)
    response.raise_for_status()
    ZIP_PATH.write_bytes(response.content)

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        candidates = [name for name in archive.namelist() if name.lower().endswith(".xls")]
        if not candidates:
            raise FileNotFoundError("No .xls workbook was found in the UCI ZIP archive.")
        # The UCI archive contains the original workbook; avoid extracting unrelated files.
        member = candidates[0]
        EXCEL_PATH.write_bytes(archive.read(member))

    print(f"Downloaded UCI workbook to: {EXCEL_PATH}")
    return EXCEL_PATH


if __name__ == "__main__":
    download_data()
