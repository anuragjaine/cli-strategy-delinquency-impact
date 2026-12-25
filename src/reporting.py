"""Write portfolio-level summary and a machine-readable assumptions register."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    ANNUAL_SPEND_TURNS, APR, CLI_INCREASE_PCT, FUNDING_COST,
    INTERCHANGE_RATE, LOSS_GIVEN_DEFAULT, REVOLVE_SHARE, RISK_LIMIT_PD,
    SPEND_CONVERSION,
)
from src.policy_grid import CLI_INCREASES, UTILISATION_CUTOFFS
from src.pd_model import RANDOM_STATE, TEST_SIZE, UTILISATION_CUTOFF as MODEL_UTIL_CUTOFF


def write_portfolio_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Create portfolio totals directly from cleaned simulation output."""
    return pd.DataFrame([{
        "borrowers": len(data),
        "overall_next_month_default_rate": float(data["DEFAULT"].mean()),
        "rule_cli_eligible_accounts": int(data["CLI_ELIGIBLE"].sum()),
        "rule_cli_eligible_share": float(data["CLI_ELIGIBLE"].mean()),
        "rule_cli_eligible_next_month_default_rate": float(
            data.loc[data["CLI_ELIGIBLE"], "DEFAULT"].mean()
        ),
    }])


def write_assumptions() -> pd.DataFrame:
    """Write scenario and proposed monitoring assumptions for traceability."""
    items = [
        ("baseline_cli_increase_pct", CLI_INCREASE_PCT, "share", "Baseline illustrative simulation."),
        ("policy_grid_cli_increases", ";".join(map(str, CLI_INCREASES)), "shares", "Grid assumptions."),
        ("policy_grid_utilisation_cutoffs", ";".join(map(str, UTILISATION_CUTOFFS)), "shares", "Grid assumptions on latest utilisation."),
        ("spend_conversion", SPEND_CONVERSION, "share", "Assumed conversion from line/utilisation to incremental spend balance."),
        ("annual_spend_turns", ANNUAL_SPEND_TURNS, "turns/year", "Assumed annual transaction turns."),
        ("revolve_share", REVOLVE_SHARE, "share", "Assumed fraction of incremental balance revolving."),
        ("apr", APR, "annual rate", "Assumed annual percentage rate."),
        ("funding_cost", FUNDING_COST, "annual rate", "Assumed funding cost."),
        ("interchange_rate", INTERCHANGE_RATE, "share of annual spend", "Assumed interchange rate."),
        ("loss_given_default", LOSS_GIVEN_DEFAULT, "share", "Assumed LGD."),
        ("risk_limit_pd", RISK_LIMIT_PD, "next-month PD proxy", "Illustrative risk cap; not a validated annual PD appetite."),
        ("pd_multipliers", "1;2;3", "multipliers", "Stress multipliers; capped at 100%."),
        ("model_utilisation_cutoff", MODEL_UTIL_CUTOFF, "share", "Latest utilisation threshold in holdout policy comparison."),
        ("model_cli_increase_pct", 0.10, "share", "Assumed initial increase in holdout policy comparison."),
        ("model_test_size", TEST_SIZE, "share", "Stratified holdout fraction."),
        ("random_state", RANDOM_STATE, "integer", "Reproducibility seed."),
        ("pilot_treatment_share", 0.50, "share", "Illustrative randomised treatment allocation; matched holdout receives the remainder."),
        ("pilot_control_share", 0.50, "share", "Illustrative randomised control allocation."),
        ("stop_30dpd_gap", 0.02, "percentage-point share", "Pause if treatment exceeds control by this amount."),
        ("stop_30dpd_consecutive_reads", 2, "monthly reads", "Required consecutive breaches before a pause."),
        ("stop_realised_loss_budget_multiple", 1.25, "multiple", "Pause if realised loss exceeds this share of approved test budget."),
        ("stop_spend_realisation_floor", 0.50, "share of forecast", "Spend realisation floor for the review point."),
        ("stop_spend_review_days", 60, "days", "Timing for the spend realisation review."),
        ("minimum_monitoring_months", 6, "months", "Lower end of recommended follow-up window."),
        ("extended_monitoring_months", 12, "months", "Upper end of recommended follow-up window."),
    ]
    return pd.DataFrame(items, columns=["assumption", "value", "unit", "interpretation"])


def main() -> None:
    """Write portfolio and assumption output files."""
    path = PROJECT_ROOT / "outputs" / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    data = pd.read_csv(path)
    output_dir = PROJECT_ROOT / "outputs"
    write_portfolio_summary(data).to_csv(output_dir / "portfolio_summary.csv", index=False)
    write_assumptions().to_csv(output_dir / "scenario_assumptions.csv", index=False)


if __name__ == "__main__":
    main()
