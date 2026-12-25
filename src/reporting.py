"""Write portfolio-level summary and an auditable assumptions register."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    ANNUAL_SPEND_TURNS, APR, BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED,
    CLI_INCREASE_PCT, FUNDING_COST, INTERCHANGE_RATE, LOSS_GIVEN_DEFAULT,
    MODEL_CLI_INCREASE_PCT, MODEL_UTILISATION_CUTOFF, REVOLVE_SHARE,
    RISK_LIMIT_PD, SPEND_CONVERSION,
)
from src.pd_model import PD_FEATURE_ALLOWLIST, RANDOM_STATE, TEST_SIZE
from src.policy_grid import CLI_INCREASES, UTILISATION_CUTOFFS


def write_portfolio_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Create portfolio totals directly from cleaned borrower data."""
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
    """Write every key scenario/model assumption for traceability."""
    items = [
        ("baseline_cli_increase_pct", CLI_INCREASE_PCT, "share", "Baseline illustrative simulation."),
        ("policy_grid_cli_increases", ";".join(map(str, CLI_INCREASES)), "shares", "Exploratory grid assumptions."),
        ("policy_grid_utilisation_cutoffs", ";".join(map(str, UTILISATION_CUTOFFS)), "shares", "Exploratory grid assumptions on latest utilisation."),
        ("spend_conversion", SPEND_CONVERSION, "share", "Assumed conversion from line/utilisation to incremental spend balance."),
        ("annual_spend_turns", ANNUAL_SPEND_TURNS, "turns/year", "Assumed annual transaction turns."),
        ("revolve_share", REVOLVE_SHARE, "share", "Assumed fraction of incremental balance revolving."),
        ("apr", APR, "annual rate", "Assumed annual percentage rate."),
        ("funding_cost", FUNDING_COST, "annual rate", "Assumed funding cost."),
        ("interchange_rate", INTERCHANGE_RATE, "share of annual spend", "Assumed interchange rate."),
        ("loss_given_default", LOSS_GIVEN_DEFAULT, "share", "Assumed loss given default."),
        ("risk_limit_pd", RISK_LIMIT_PD, "next-month PD proxy", "Assumed 15% cap; it is not a calibrated annual-PD risk appetite."),
        ("pd_multipliers", "1;2;3", "multipliers", "Stress multipliers applied to next-month PD proxy; capped at 100%."),
        ("model_utilisation_cutoff", MODEL_UTILISATION_CUTOFF, "share", "Fixed before holdout evaluation; not tuned on the test set."),
        ("model_cli_increase_pct", MODEL_CLI_INCREASE_PCT, "share", "Assumed initial increase used in holdout policy comparison."),
        ("model_requires_recent_clean", True, "boolean", "Exclude selected accounts with a positive repayment status in PAY_0, PAY_2 or PAY_3."),
        ("pd_feature_allowlist", ";".join(PD_FEATURE_ALLOWLIST), "columns", "Explicit credit-behaviour-only model inputs."),
        ("demographic_features_in_model", False, "boolean", "AGE, SEX, EDUCATION, MARRIAGE and all columns derived from them are excluded."),
        ("bootstrap_replicates", BOOTSTRAP_REPLICATES, "replicates", "Paired row bootstrap for policy-rate confidence intervals."),
        ("bootstrap_seed", BOOTSTRAP_SEED, "integer", "Reproducibility seed for paired bootstrap."),
        ("model_test_size", TEST_SIZE, "share", "Stratified holdout fraction."),
        ("random_state", RANDOM_STATE, "integer", "Reproducibility seed for model split and estimator."),
        ("pilot_treatment_share", 0.50, "share", "Illustrative randomised treatment allocation; holdout receives the remainder."),
        ("pilot_control_share", 0.50, "share", "Illustrative randomised control allocation."),
        ("stop_30dpd_gap", 0.02, "rate difference", "Assumed stop threshold if treatment 30+ DPD exceeds control."),
        ("stop_30dpd_consecutive_reads", 2, "monthly reads", "Assumed consecutive breaches before a pause."),
        ("stop_realised_loss_budget_multiple", 1.25, "multiple", "Assumed pause if realised loss exceeds this share of test budget."),
        ("stop_spend_realisation_floor", 0.50, "share of forecast", "Assumed spend realisation floor at review."),
        ("stop_spend_review_days", 60, "days", "Assumed timing for the spend realisation review."),
        ("minimum_monitoring_months", 6, "months", "Suggested minimum follow-up window."),
        ("extended_monitoring_months", 12, "months", "Suggested extended follow-up window."),
    ]
    return pd.DataFrame(items, columns=["assumption", "value", "unit", "interpretation"])


def main() -> None:
    """Write portfolio summary and the scenario assumptions register."""
    path = PROJECT_ROOT / "outputs" / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    data = pd.read_csv(path)
    output_dir = PROJECT_ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    write_portfolio_summary(data).to_csv(output_dir / "portfolio_summary.csv", index=False)
    write_assumptions().to_csv(output_dir / "scenario_assumptions.csv", index=False)


if __name__ == "__main__":
    main()
