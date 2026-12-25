"""Cross-check rule-based segment counts using a SQLite implementation."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLEAN_DATA_PATH, OUTPUT_DIR
from src.segmentation import assign_risk_segment

SQL_PATH = PROJECT_ROOT / "sql" / "segmentation.sql"


def validate_sql_counts(data: pd.DataFrame) -> pd.DataFrame:
    """Execute segmentation SQL in SQLite and assert parity with pandas."""
    connection = sqlite3.connect(":memory:")
    try:
        data.to_sql("clients", connection, index=False, if_exists="replace")
        sql_result = pd.read_sql_query(SQL_PATH.read_text(encoding="utf-8"), connection)
    finally:
        connection.close()

    pandas_result = (
        assign_risk_segment(data)
        .groupby("RISK_SEGMENT", as_index=False)
        .agg(
            pandas_accounts=("DEFAULT", "size"),
            pandas_default_rate=("DEFAULT", "mean"),
            pandas_utilisation=("UTILISATION_AVG", "mean"),
        )
        .rename(columns={"RISK_SEGMENT": "segment"})
    )
    comparison = sql_result.merge(pandas_result, on="segment", how="outer", validate="one_to_one")
    comparison["counts_match"] = comparison["accounts"].eq(comparison["pandas_accounts"])
    if not comparison["counts_match"].all():
        raise AssertionError("SQLite segment account counts do not match pandas.")
    comparison["default_rate_abs_diff"] = (
        comparison["default_rate"] - comparison["pandas_default_rate"]
    ).abs()
    comparison["utilisation_abs_diff"] = (
        comparison["utilisation"] - comparison["pandas_utilisation"]
    ).abs()
    return comparison


def main() -> None:
    """Run SQLite SQL against cleaned clients and save parity results."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError("Run python src/data_prep.py first.")
    result = validate_sql_counts(pd.read_csv(CLEAN_DATA_PATH))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_DIR / "sql_segmentation_validation.csv", index=False)
    print("SQLite vs pandas segmentation:")
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
