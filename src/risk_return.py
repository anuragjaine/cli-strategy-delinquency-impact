"""Quantify simulated incremental interchange revenue and expected loss."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    CLI_INCREASE_PCT, DEFAULT_RATE_UPLIFTS, INTERCHANGE_RATE,
    LOSS_GIVEN_DEFAULT, OUTPUT_DIR, SEGMENT_ORDER, SPEND_CONVERSION,
)


def _scenario_metrics(group: pd.DataFrame, scenario: str) -> dict:
    """Calculate aggregate risk/return metrics for a segment or policy cohort."""
    if group.empty:
        return {"scenario": scenario, "borrowers": 0, "default_rate": 0.0,
                "incremental_line": 0.0, "incremental_spend": 0.0,
                "interchange_revenue": 0.0, "expected_loss": 0.0, "net_benefit": 0.0}

    if "POLICY_INCREMENTAL_LINE" in group.columns and scenario == "CLI policy eligible":
        incremental_line = group["POLICY_INCREMENTAL_LINE"].sum()
        incremental_spend = group["POLICY_SPEND_UPLIFT"].sum()
    else:
        incremental_line = (group["LIMIT_BAL"] * CLI_INCREASE_PCT).sum()
        incremental_spend = (
            group["LIMIT_BAL"] * CLI_INCREASE_PCT * group["UTILISATION_AVG"] * SPEND_CONVERSION
        ).sum()

    default_rate = group["DEFAULT"].mean()
    revenue = incremental_spend * INTERCHANGE_RATE
    expected_loss = default_rate * incremental_line * LOSS_GIVEN_DEFAULT
    return {
        "scenario": scenario,
        "borrowers": len(group),
        "default_rate": default_rate,
        "avg_utilisation": group["UTILISATION_AVG"].mean(),
        "incremental_line": incremental_line,
        "incremental_spend": incremental_spend,
        "interchange_revenue": revenue,
        "expected_loss": expected_loss,
        "net_benefit": revenue - expected_loss,
    }


def build_risk_return(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build segment scenarios and default-rate sensitivity for the policy cohort."""
    segment_rows = [
        _scenario_metrics(data.loc[data["RISK_SEGMENT"] == segment], segment)
        for segment in SEGMENT_ORDER
    ]
    segment_table = pd.DataFrame(segment_rows)
    eligible = data.loc[data["CLI_ELIGIBLE"].astype(bool)]
    policy = _scenario_metrics(eligible, "CLI policy eligible")
    sensitivity_rows = []
    for uplift in DEFAULT_RATE_UPLIFTS:
        stressed_pd = min(1.0, policy["default_rate"] + uplift)
        expected_loss = stressed_pd * policy["incremental_line"] * LOSS_GIVEN_DEFAULT
        sensitivity_rows.append({
            "default_rate_uplift_pp": uplift * 100,
            "stressed_default_rate": stressed_pd,
            "incremental_revenue": policy["interchange_revenue"],
            "incremental_expected_loss": expected_loss,
            "net_benefit": policy["interchange_revenue"] - expected_loss,
        })
    policy_table = pd.DataFrame([policy])
    sensitivity = pd.DataFrame(sensitivity_rows)
    return segment_table, policy_table, sensitivity


def main() -> None:
    """Read simulated borrower data and save risk-return tables."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run `python src/cli_simulation.py` first.")
    data = pd.read_csv(path)
    segments, policy, sensitivity = build_risk_return(data)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    segments.to_csv(OUTPUT_DIR / "risk_return_by_segment.csv", index=False)
    policy.to_csv(OUTPUT_DIR / "policy_risk_return.csv", index=False)
    sensitivity.to_csv(OUTPUT_DIR / "policy_sensitivity.csv", index=False)
    print("Segment scenarios:\n", segments.to_string(index=False))
    print("\nPolicy sensitivity:\n", sensitivity.to_string(index=False))


if __name__ == "__main__":
    main()
