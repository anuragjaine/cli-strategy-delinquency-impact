"""Run a descriptive DiD-style comparison of delinquency trends.

This is not a causal design: treatment eligibility is defined using recent
repayment outcomes, and no actual credit-line treatment is observed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import OUTPUT_DIR

PRE_MONTHS = ["PAY_6", "PAY_5", "PAY_4"]  # April-June 2005
POST_MONTHS = ["PAY_3", "PAY_2", "PAY_0"]  # July-September 2005


def _period_rate(data: pd.DataFrame, columns: list[str]) -> pd.Series:
    """Average share of observed months with a positive delay status."""
    return data[columns].gt(0).mean(axis=1)


def descriptive_did(data: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Return treated/control pre-post rates and the descriptive DiD contrast."""
    frame = data.copy()
    frame["PRE_DELINQUENCY_RATE"] = _period_rate(frame, PRE_MONTHS)
    frame["POST_DELINQUENCY_RATE"] = _period_rate(frame, POST_MONTHS)
    frame["CLI_GROUP"] = frame["CLI_ELIGIBLE"].astype(bool).map(
        {True: "Treated proxy (CLI-eligible)", False: "Control proxy (ineligible)"}
    )
    rows = []
    for group_name, group in frame.groupby("CLI_GROUP", sort=False):
        pre = group["PRE_DELINQUENCY_RATE"].mean()
        post = group["POST_DELINQUENCY_RATE"].mean()
        rows.append({
            "group": group_name,
            "borrowers": len(group),
            "pre_delinquency_month_rate": pre,
            "post_delinquency_month_rate": post,
            "change": post - pre,
            "next_month_default_rate": group["DEFAULT"].mean(),
        })
    table = pd.DataFrame(rows)
    treated_change = table.loc[table["group"].str.startswith("Treated"), "change"].iloc[0]
    control_change = table.loc[table["group"].str.startswith("Control"), "change"].iloc[0]
    return table, treated_change - control_change


def main() -> None:
    """Save the descriptive DiD table and diagnostic caveat."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run `python src/cli_simulation.py` first.")
    table, effect = descriptive_did(pd.read_csv(path))
    table["descriptive_did_contrast"] = effect
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUTPUT_DIR / "did_summary.csv", index=False)
    print(table.to_string(index=False))
    print(f"\nDescriptive DiD contrast: {effect:.4%}")
    print("Caution: selection on recent repayment outcomes makes this non-causal.")


if __name__ == "__main__":
    main()
