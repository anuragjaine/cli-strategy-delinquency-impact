"""Load the UCI workbook, clean fields, and engineer borrower features."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import BILL_COLS, CLEAN_DATA_PATH, PAYMENT_COLS, PAYMENT_STATUS_COLS, RAW_DATA_PATH


def _normalise_columns(columns: pd.Index) -> list[str]:
    """Normalise workbook headers to stable uppercase snake case."""
    cleaned = []
    for column in columns:
        name = str(column).strip().replace(".", "_").replace(" ", "_")
        while "__" in name:
            name = name.replace("__", "_")
        cleaned.append(name.upper())
    aliases = {
        "DEFAULT_PAYMENT_NEXT_MONTH": "DEFAULT",
        "DEFAULT_PAYMENT_NEXT_MONTH_": "DEFAULT",
        "DEFAULT_PAYMENT_NEXT_MONTH__": "DEFAULT",
    }
    return [aliases.get(name, name) for name in cleaned]


def load_workbook(path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Read the UCI data worksheet, with a LibreOffice fallback when xlrd is absent."""
    if not path.exists():
        raise FileNotFoundError(
            f"Workbook not found at {path}. Place the official UCI workbook there "
            "or run data/download_data.py."
        )

    source_path = Path(path)
    read_path = source_path
    engine = None
    temporary_directory = None
    if importlib.util.find_spec("xlrd") is None:
        temporary_directory = tempfile.TemporaryDirectory(prefix="uci_xls_")
        conversion = subprocess.run(
            ["soffice", "--headless", "--convert-to", "xlsx", "--outdir",
             temporary_directory.name, str(source_path)],
            capture_output=True, text=True, check=False,
        )
        converted = Path(temporary_directory.name) / f"{source_path.stem}.xlsx"
        if conversion.returncode != 0 or not converted.exists():
            temporary_directory.cleanup()
            raise RuntimeError(
                "Could not read the .xls workbook: install xlrd>=2.0 or LibreOffice. "
                f"Converter output: {conversion.stderr or conversion.stdout}"
            )
        read_path = converted
        engine = "openpyxl"

    try:
        excel = pd.ExcelFile(read_path, engine=engine)
        sheet = next((s for s in excel.sheet_names if s.strip().lower() == "data"), None)
        if sheet is None:
            sheet = excel.sheet_names[1] if len(excel.sheet_names) > 1 else excel.sheet_names[0]
        frame = pd.read_excel(read_path, sheet_name=sheet, header=1, engine=engine)
    finally:
        if temporary_directory is not None:
            temporary_directory.cleanup()

    frame.columns = _normalise_columns(frame.columns)
    if "DEFAULT" not in frame.columns and "DEFAULT_PAYMENT_NEXT_MONTH" in frame.columns:
        frame = frame.rename(columns={"DEFAULT_PAYMENT_NEXT_MONTH": "DEFAULT"})
    return frame


def prepare_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Clean client-level data and create utilisation and repayment features."""
    data = frame.copy()
    data.columns = _normalise_columns(data.columns)
    if "DEFAULT_PAYMENT_NEXT_MONTH" in data.columns and "DEFAULT" not in data.columns:
        data = data.rename(columns={"DEFAULT_PAYMENT_NEXT_MONTH": "DEFAULT"})

    required = ["LIMIT_BAL", "SEX", "EDUCATION", "MARRIAGE", "AGE", *PAYMENT_STATUS_COLS,
                *BILL_COLS, *PAYMENT_COLS, "DEFAULT"]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")

    numeric_columns = [c for c in required if c not in {"SEX", "EDUCATION", "MARRIAGE"}]
    for column in numeric_columns + ["SEX", "EDUCATION", "MARRIAGE"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=["DEFAULT"])
    if "ID" in data.columns:
        data = data.drop_duplicates(subset=["ID"])

    predictors = [c for c in numeric_columns if c != "DEFAULT"]
    for column in predictors:
        median = data[column].median()
        data[column] = data[column].fillna(0 if pd.isna(median) else median)
    data["DEFAULT"] = data["DEFAULT"].astype(int)

    for column in ["SEX", "EDUCATION", "MARRIAGE"]:
        mode = data[column].mode(dropna=True)
        data[column] = data[column].fillna(mode.iloc[0] if not mode.empty else 0).astype(int)

    data["SEX_LABEL"] = data["SEX"].map({1: "Male", 2: "Female"}).fillna("Other/Unknown")
    data["EDUCATION_LABEL"] = data["EDUCATION"].map(
        {1: "Graduate school", 2: "University", 3: "High school"}
    ).fillna("Other/Unknown")
    data["MARRIAGE_LABEL"] = data["MARRIAGE"].map(
        {1: "Married", 2: "Single", 3: "Other"}
    ).fillna("Other/Unknown")

    denominator = data["LIMIT_BAL"].replace(0, np.nan)
    monthly_utilisation = pd.concat(
        [(data[bill].clip(lower=0) / denominator).rename(f"UTIL_{i}")
         for i, bill in enumerate(BILL_COLS, start=1)], axis=1
    )
    data["UTILISATION_LATEST"] = monthly_utilisation["UTIL_1"].fillna(0)
    data["UTILISATION_AVG"] = monthly_utilisation.mean(axis=1).fillna(0)

    monthly_payment_to_bill = pd.concat(
        [data[payment].clip(lower=0).div(data[bill].where(data[bill] > 0)).rename(f"PAY_BILL_{i}")
         for i, (payment, bill) in enumerate(zip(PAYMENT_COLS, BILL_COLS), start=1)], axis=1
    )
    data["PAYMENT_TO_BILL_LATEST"] = monthly_payment_to_bill["PAY_BILL_1"].fillna(0)
    data["PAYMENT_TO_BILL_AVG"] = monthly_payment_to_bill.mean(axis=1).fillna(0)

    statuses = data[PAYMENT_STATUS_COLS]
    data["DELAYED_REPAYMENT_COUNT"] = statuses.gt(0).sum(axis=1)
    data["MAX_DELAY"] = statuses.clip(lower=0).max(axis=1)
    data["RECENT_CLEAN"] = data[["PAY_0", "PAY_2", "PAY_3"]].le(0).all(axis=1)

    encoded = pd.get_dummies(
        data[["SEX_LABEL", "EDUCATION_LABEL", "MARRIAGE_LABEL"]],
        prefix=["SEX", "EDUCATION", "MARRIAGE"], dtype=int
    )
    return pd.concat([data, encoded], axis=1)


def main() -> None:
    """Prepare the manually supplied official workbook and write cleaned clients."""
    CLEAN_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean = prepare_data(load_workbook())
    clean.to_csv(CLEAN_DATA_PATH, index=False)
    print(f"Prepared {len(clean):,} borrowers -> {CLEAN_DATA_PATH}")


if __name__ == "__main__":
    main()
