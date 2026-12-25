"""Assign transparent repayment-risk grades."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLEAN_DATA_PATH, OUTPUT_DIR, SEGMENT_ORDER


def assign_risk_segment(data: pd.DataFrame) -> pd.DataFrame:
    """Assign grades using six-month repayment history and recent cleanliness.

    Prime: no positive repayment-status value across six months.
    Standard: at least one delayed month, latest three months clean,
    and maximum observed delay no more than two months.
    Subprime: all remaining repayment histories.
    """
    result = data.copy()
    recent_clean = result[["PAY_0", "PAY_2", "PAY_3"]].le(0).all(axis=1)
    prime = result["DELAYED_REPAYMENT_COUNT"].eq(0)
    standard = ~prime & recent_clean & result["MAX_DELAY"].le(2)
    result["RISK_SEGMENT"] = "Subprime"
    result.loc[standard, "RISK_SEGMENT"] = "Standard"
    result.loc[prime, "RISK_SEGMENT"] = "Prime"
    return result


def segment_profile(data: pd.DataFrame) -> pd.DataFrame:
    """Return segment counts, default rates and utilisation statistics."""
    rows = []
    for segment in SEGMENT_ORDER:
        group = data.loc[data["RISK_SEGMENT"] == segment]
        rows.append({
            "segment": segment,
            "borrowers": len(group),
            "portfolio_share": len(group) / len(data) if len(data) else 0.0,
            "default_rate": group["DEFAULT"].mean(),
            "avg_utilisation": group["UTILISATION_AVG"].mean(),
            "avg_latest_utilisation": group["UTILISATION_LATEST"].mean(),
            "avg_credit_limit": group["LIMIT_BAL"].mean(),
            "avg_delayed_months": group["DELAYED_REPAYMENT_COUNT"].mean(),
        })
    return pd.DataFrame(rows)


def main() -> None:
    """Load cleaned borrowers, assign segments and save the segment profile."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError("Run python src/data_prep.py first.")
    data = assign_risk_segment(pd.read_csv(CLEAN_DATA_PATH))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data.to_csv(CLEAN_DATA_PATH, index=False)
    segment_profile(data).to_csv(OUTPUT_DIR / "segment_profile.csv", index=False)
    print(segment_profile(data).to_string(index=False))


if __name__ == "__main__":
    main()
