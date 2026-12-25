"""Simulate a rule-based credit-line-increase policy."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLEAN_DATA_PATH, CLI_INCREASE_PCT, OUTPUT_DIR, SPEND_CONVERSION
from src.segmentation import assign_risk_segment


def simulate_cli(data: pd.DataFrame) -> pd.DataFrame:
    """Apply a 25% CLI to clean recent-history Prime/Standard users >70% utilised."""
    result = assign_risk_segment(data) if "RISK_SEGMENT" not in data else data.copy()
    result["CLI_ELIGIBLE"] = (
        result["RISK_SEGMENT"].isin(["Prime", "Standard"])
        & result["UTILISATION_LATEST"].gt(0.70)
        & result["RECENT_CLEAN"].astype(bool)
    )
    result["HYPOTHETICAL_INCREMENTAL_LINE"] = result["LIMIT_BAL"] * CLI_INCREASE_PCT
    result["HYPOTHETICAL_SPEND_UPLIFT"] = (
        result["HYPOTHETICAL_INCREMENTAL_LINE"]
        * result["UTILISATION_AVG"]
        * SPEND_CONVERSION
    )
    result["INCREMENTAL_SPEND_BALANCE"] = (
        result["HYPOTHETICAL_SPEND_UPLIFT"] * result["CLI_ELIGIBLE"].astype(int)
    )
    result["POLICY_INCREMENTAL_LINE"] = (
        result["HYPOTHETICAL_INCREMENTAL_LINE"] * result["CLI_ELIGIBLE"].astype(int)
    )
    result["POLICY_SPEND_UPLIFT"] = result["INCREMENTAL_SPEND_BALANCE"]
    return result


def main() -> None:
    """Write borrower-level local CLI simulation outputs."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError("Run python src/data_prep.py first.")
    data = simulate_cli(pd.read_csv(CLEAN_DATA_PATH))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUTPUT_DIR / "cli_simulation_clients.csv", index=False)
    print(f"Eligible borrowers: {data['CLI_ELIGIBLE'].sum():,} / {len(data):,}")


if __name__ == "__main__":
    main()
