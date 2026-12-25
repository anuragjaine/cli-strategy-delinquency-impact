"""Unit tests for behavioural features, policy uncertainty and SQL parity."""
import pandas as pd

from src.cli_simulation import simulate_cli
from src.risk_return import economics
from src.policy_grid import build_policy_grid
from src.sensitivity import build_tornado
from src.sql_validation import validate_sql_counts
from src.pd_model import PD_FEATURE_ALLOWLIST, get_feature_frame, compare_test_policies
from src.segmentation import assign_risk_segment


def sample_frame() -> pd.DataFrame:
    return pd.DataFrame({
        "DELAYED_REPAYMENT_COUNT": [0, 1, 2],
        "MAX_DELAY": [0, 1, 2],
        "RISK_SEGMENT": ["Prime", "Standard", "Subprime"],
        "LIMIT_BAL": [100_000, 100_000, 100_000],
        "UTILISATION_LATEST": [0.80, 0.90, 0.95],
        "UTILISATION_AVG": [0.70, 0.75, 0.80],
        "RECENT_CLEAN": [True, True, False],
        "DEFAULT": [0, 0, 1],
    })


def test_segment_assignment() -> None:
    frame = pd.DataFrame({
        "DELAYED_REPAYMENT_COUNT": [0, 1, 2, 1, 1],
        "MAX_DELAY": [0, 1, 2, 2, 3],
        "PAY_0": [0, 0, 0, 0, 0],
        "PAY_2": [0, 0, 0, 0, 0],
        "PAY_3": [0, 0, 0, 0, 1],
    })
    result = assign_risk_segment(frame)
    assert result["RISK_SEGMENT"].tolist() == [
        "Prime", "Standard", "Standard", "Standard", "Subprime"
    ]


def test_cli_policy_and_spend_formula() -> None:
    result = simulate_cli(sample_frame())
    assert result["CLI_ELIGIBLE"].tolist() == [True, True, False]
    assert result.loc[0, "POLICY_INCREMENTAL_LINE"] == 25_000
    assert result.loc[0, "POLICY_SPEND_UPLIFT"] == 8_750
    assert result.loc[2, "POLICY_INCREMENTAL_LINE"] == 0


def test_annual_economics_formula_and_pd_cap() -> None:
    result = economics(balance=1_000, pd_annual=0.10)
    assert round(result["interchange_revenue"], 8) == 210
    assert round(result["interest_income"], 8) == 75
    assert round(result["funding_cost"], 8) == 30
    assert round(result["expected_loss"], 8) == 65
    assert round(result["net_benefit"], 8) == 190
    assert round(result["breakeven_pd"], 6) == 0.392308
    capped = economics(balance=1_000, pd_annual=2.0)
    assert round(capped["expected_loss"], 8) == 650


def test_policy_grid_has_expected_scenario_count_and_risk_cap() -> None:
    frame = pd.DataFrame({
        "RISK_SEGMENT": ["Prime", "Prime", "Standard", "Subprime"],
        "UTILISATION_LATEST": [0.95, 0.55, 0.80, 0.99],
        "UTILISATION_AVG": [0.80, 0.50, 0.70, 0.90],
        "LIMIT_BAL": [100_000, 100_000, 80_000, 60_000],
        "DEFAULT": [0, 0, 1, 1],
    })
    grid = build_policy_grid(frame)
    assert len(grid) == 3 * 5 * 3
    assert not grid["is_recommended"].any()
    assert grid["recommendation_status"].str.startswith("No policy recommended").all()
    assert (grid.loc[grid["risk_limit_pass"], "default_rate_1x_proxy"] <= 0.15).all()


def test_tornado_sensitivity_covers_five_assumptions() -> None:
    policy = pd.Series({
        "incremental_spend_balance": 1_000_000,
        "default_rate_1x_proxy": 0.10,
    })
    result = build_tornado(policy)
    assert set(result["assumption"]) == {
        "Annual spend turns", "Revolve share", "APR", "LGD", "PD multiplier"
    }
    assert result["base_net_benefit"].nunique() == 1


def test_sqlite_segmentation_counts_match_pandas() -> None:
    frame = pd.DataFrame({
        "PAY_0": [0, 0, 0, 1], "PAY_2": [0, 0, 0, 0],
        "PAY_3": [0, 0, 0, 0], "PAY_4": [0, 1, 2, 0],
        "PAY_5": [0, 0, 0, 0], "PAY_6": [0, 0, 0, 0],
        "DELAYED_REPAYMENT_COUNT": [0, 1, 1, 1],
        "MAX_DELAY": [0, 1, 2, 1], "DEFAULT": [0, 0, 1, 1],
        "UTILISATION_AVG": [0.1, 0.2, 0.3, 0.4],
    })
    result = validate_sql_counts(frame)
    assert result["counts_match"].all()


def test_pd_features_use_only_behaviour_allowlist_and_exclude_demographics() -> None:
    from src.config import BILL_COLS, PAYMENT_COLS, PAYMENT_STATUS_COLS

    values = {column: [1.0, 2.0] for column in PD_FEATURE_ALLOWLIST}
    values.update({
        "ID": [101, 102], "DEFAULT": [0, 1],
        "AGE": [22, 68], "SEX": [1, 2], "EDUCATION": [1, 3], "MARRIAGE": [1, 2],
        "AGE_BUCKET": ["young", "older"], "SEX_LABEL": ["Male", "Female"],
        "EDUCATION_LABEL": ["Graduate", "High school"],
        "MARRIAGE_LABEL": ["Married", "Single"],
        "SEX_Male": [1, 0], "SEX_Female": [0, 1],
        "EDUCATION_Graduate": [1, 0], "MARRIAGE_Married": [1, 0],
    })
    features = get_feature_frame(pd.DataFrame(values))
    assert tuple(features.columns) == PD_FEATURE_ALLOWLIST
    forbidden = {
        "AGE", "SEX", "EDUCATION", "MARRIAGE", "AGE_BUCKET", "SEX_LABEL",
        "EDUCATION_LABEL", "MARRIAGE_LABEL", "SEX_Male", "SEX_Female",
        "EDUCATION_Graduate", "MARRIAGE_Married",
    }
    assert forbidden.isdisjoint(features.columns)
    assert set(features.columns) == {
        "LIMIT_BAL", *PAYMENT_STATUS_COLS, *BILL_COLS, *PAYMENT_COLS,
        "UTILISATION_LATEST", "UTILISATION_AVG", "PAYMENT_TO_BILL_LATEST",
        "PAYMENT_TO_BILL_AVG", "DELAYED_REPAYMENT_COUNT", "MAX_DELAY", "RECENT_CLEAN",
    }


def test_model_policy_excludes_recent_delinquencies_and_reports_bootstrap_cis() -> None:
    rows = []
    for i in range(60):
        rows.append({
            "DEFAULT": int(i % 5 == 0),
            "MODEL_PD": 0.10 if i < 40 else 0.30,
            "RISK_SEGMENT": ["Prime", "Standard", "Subprime"][i % 3],
            "UTILISATION_LATEST": 0.90,
            "UTILISATION_AVG": 0.70,
            "LIMIT_BAL": 100_000.0,
            "RECENT_CLEAN": not (i < 40 and i % 4 == 0),
        })
    predictions = pd.DataFrame(rows)
    comparison, difference, audit = compare_test_policies(predictions, n_bootstrap=300)

    raw_total = audit.loc[
        (audit["stage"] == "before_recent_late_exclusion") & (audit["segment"] == "TOTAL"),
        "selected_accounts",
    ].iloc[0]
    raw_recent_late = audit.loc[
        (audit["stage"] == "before_recent_late_exclusion") & (audit["segment"] == "TOTAL"),
        "recent_late_accounts",
    ].iloc[0]
    final_total = audit.loc[
        (audit["stage"] == "after_recent_late_exclusion") & (audit["segment"] == "TOTAL"),
        "selected_accounts",
    ].iloc[0]
    final_recent_late = audit.loc[
        (audit["stage"] == "after_recent_late_exclusion") & (audit["segment"] == "TOTAL"),
        "recent_late_accounts",
    ].iloc[0]
    assert raw_total == 40
    assert raw_recent_late > 0
    assert final_total == raw_total - raw_recent_late
    assert final_recent_late == 0
    assert comparison["default_rate_ci_95_low"].notna().all()
    assert comparison["default_rate_ci_95_high"].notna().all()
    assert difference["difference_ci_95_low_pp"].notna().all()
    assert difference["difference_ci_95_high_pp"].notna().all()
    assert set(audit.loc[audit["stage"] == "before_recent_late_exclusion", "segment"]) == {
        "Prime", "Standard", "Subprime", "TOTAL"
    }
