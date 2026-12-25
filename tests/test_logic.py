"""Unit tests for segmentation, simulation, economics and model features."""
import pandas as pd

from src.cli_simulation import simulate_cli
from src.risk_return import economics
from src.segmentation import assign_risk_segment
from src.policy_grid import build_policy_grid
from src.sensitivity import build_tornado
from src.sql_validation import validate_sql_counts
from src.pd_model import get_feature_frame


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
    assert grid["is_recommended"].sum() <= 1
    assert (grid.loc[grid["risk_limit_pass"], "default_rate_1x_proxy"] <= 0.15).all()


def test_tornado_sensitivity_covers_five_assumptions() -> None:
    policy = pd.Series({"incremental_spend_balance": 1_000_000,
                        "default_rate_1x_proxy": 0.10})
    result = build_tornado(policy)
    assert set(result["assumption"]) == {
        "Annual spend turns", "Revolve share", "APR", "LGD", "PD multiplier"
    }
    assert result["base_net_benefit"].nunique() == 1


def test_sqlite_segmentation_counts_match_pandas() -> None:
    frame = pd.DataFrame({
        "PAY_0": [0, 0, 0, 1],
        "PAY_2": [0, 0, 0, 0],
        "PAY_3": [0, 0, 0, 0],
        "PAY_4": [0, 1, 2, 0],
        "PAY_5": [0, 0, 0, 0],
        "PAY_6": [0, 0, 0, 0],
        "DELAYED_REPAYMENT_COUNT": [0, 1, 1, 1],
        "MAX_DELAY": [0, 1, 2, 1],
        "DEFAULT": [0, 0, 1, 1],
        "UTILISATION_AVG": [0.1, 0.2, 0.3, 0.4],
    })
    result = validate_sql_counts(frame)
    assert result["counts_match"].all()


def test_model_features_exclude_id_and_target() -> None:
    frame = pd.DataFrame({"ID": [1, 2], "DEFAULT": [0, 1],
                          "LIMIT_BAL": [100, 200], "AGE": [25, 40]})
    features = get_feature_frame(frame)
    assert "ID" not in features.columns
    assert "DEFAULT" not in features.columns
    assert set(features.columns) == {"LIMIT_BAL", "AGE"}
