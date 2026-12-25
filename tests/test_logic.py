"""Small unit tests for the transparent segmentation and simulation rules."""
import pandas as pd

from src.cli_simulation import simulate_cli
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
    frame = pd.DataFrame({"DELAYED_REPAYMENT_COUNT": [0, 1, 2, 1],
                          "MAX_DELAY": [0, 1, 2, 2]})
    result = assign_risk_segment(frame)
    assert result["RISK_SEGMENT"].tolist() == ["Prime", "Standard", "Subprime", "Subprime"]


def test_cli_policy_and_spend_formula() -> None:
    result = simulate_cli(sample_frame())
    assert result["CLI_ELIGIBLE"].tolist() == [True, True, False]
    assert result.loc[0, "POLICY_INCREMENTAL_LINE"] == 25_000
    assert result.loc[0, "POLICY_SPEND_UPLIFT"] == 8_750
    assert result.loc[2, "POLICY_INCREMENTAL_LINE"] == 0
