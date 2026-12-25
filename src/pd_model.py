"""Out-of-sample logistic-regression PD estimate and policy comparison."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import OUTPUT_DIR, RISK_LIMIT_PD
from src.risk_return import economics

RANDOM_STATE = 42
TEST_SIZE = 0.25
UTILISATION_CUTOFF = 0.80
CLI_INCREASE_PCT = 0.10
SPEND_CONVERSION = 0.50

EXCLUDED_COLUMNS = {
    "ID", "DEFAULT", "RISK_SEGMENT", "CLI_ELIGIBLE",
    "HYPOTHETICAL_INCREMENTAL_LINE", "HYPOTHETICAL_SPEND_UPLIFT",
    "INCREMENTAL_SPEND_BALANCE", "POLICY_INCREMENTAL_LINE", "POLICY_SPEND_UPLIFT",
}


def get_feature_frame(data: pd.DataFrame) -> pd.DataFrame:
    """Select numeric/boolean pre-outcome features, excluding ID and target."""
    numeric = data.select_dtypes(include=["number", "bool"]).copy()
    features = numeric.drop(columns=[c for c in EXCLUDED_COLUMNS if c in numeric.columns])
    features = features.replace([np.inf, -np.inf], np.nan)
    features = features.fillna(features.median()).fillna(0)
    if features.empty:
        raise ValueError("No usable numeric features remain after excluding ID and target.")
    return features.astype(float)


def ks_statistic(y_true: pd.Series, probability: np.ndarray) -> float:
    """Return the maximum separation between ROC true- and false-positive rates."""
    false_positive, true_positive, _ = roc_curve(y_true, probability)
    return float(np.max(true_positive - false_positive))


def fit_pd_model(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fit a stratified logistic model and return metrics, calibration and test PDs."""
    y = data["DEFAULT"].astype(int)
    X = get_feature_frame(data)
    train_idx, test_idx = train_test_split(
        np.arange(len(data)), test_size=TEST_SIZE, random_state=RANDOM_STATE,
        stratify=y,
    )
    model = Pipeline([
        ("scale", StandardScaler()),
        ("logit", LogisticRegression(max_iter=3000, random_state=RANDOM_STATE)),
    ])
    model.fit(X.iloc[train_idx], y.iloc[train_idx])
    probability = model.predict_proba(X.iloc[test_idx])[:, 1]
    y_test = y.iloc[test_idx].reset_index(drop=True)

    predictions = pd.DataFrame({
        "row_index": test_idx,
        "DEFAULT": y_test,
        "MODEL_PD": probability,
    })
    if "ID" in data.columns:
        predictions.insert(1, "ID", data.iloc[test_idx]["ID"].to_numpy())
    for column in ["RISK_SEGMENT", "UTILISATION_LATEST", "UTILISATION_AVG", "LIMIT_BAL", "CLI_ELIGIBLE"]:
        if column in data.columns:
            predictions[column] = data.iloc[test_idx][column].to_numpy()

    predictions["pd_decile"] = pd.qcut(
        predictions["MODEL_PD"].rank(method="first"), q=10,
        labels=False, duplicates="drop",
    ) + 1
    calibration = (
        predictions.groupby("pd_decile", observed=True)
        .agg(
            accounts=("DEFAULT", "size"),
            mean_predicted_pd=("MODEL_PD", "mean"),
            observed_default_rate=("DEFAULT", "mean"),
            min_predicted_pd=("MODEL_PD", "min"),
            max_predicted_pd=("MODEL_PD", "max"),
        )
        .reset_index()
    )
    metrics = pd.DataFrame([{
        "model": "Logistic regression",
        "train_accounts": len(train_idx),
        "test_accounts": len(test_idx),
        "feature_count": X.shape[1],
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "auc_roc": roc_auc_score(y_test, probability),
        "ks": ks_statistic(y_test, probability),
        "brier_score": brier_score_loss(y_test, probability),
    }])
    return metrics, calibration, predictions


def compare_test_policies(predictions: pd.DataFrame) -> pd.DataFrame:
    """Compare the rule-based Prime policy with a model-PD constrained policy."""
    util = predictions["UTILISATION_LATEST"].astype(float)
    limit = predictions["LIMIT_BAL"].astype(float)
    average_util = predictions["UTILISATION_AVG"].astype(float)

    policies = {
        "Segment rule: Prime, utilisation >=80%": (
            predictions["RISK_SEGMENT"].eq("Prime") & util.ge(UTILISATION_CUTOFF)
        ),
        "Model PD: utilisation >=80%, predicted PD <=15%": (
            util.ge(UTILISATION_CUTOFF) & predictions["MODEL_PD"].le(RISK_LIMIT_PD)
        ),
    }
    rows = []
    for name, mask in policies.items():
        group = predictions.loc[mask]
        accounts = len(group)
        observed_pd = float(group["DEFAULT"].mean()) if accounts else 0.0
        mean_model_pd = float(group["MODEL_PD"].mean()) if accounts else 0.0
        line = float((limit.loc[mask] * CLI_INCREASE_PCT).sum())
        balance = float((limit.loc[mask] * CLI_INCREASE_PCT
                         * average_util.loc[mask] * SPEND_CONVERSION).sum())
        econ = economics(balance, observed_pd)
        econ_2x = economics(balance, min(observed_pd * 2, 1.0))
        econ_3x = economics(balance, min(observed_pd * 3, 1.0))
        full_loss_1x = line * observed_pd * 0.65
        full_loss_3x = line * min(observed_pd * 3, 1.0) * 0.65
        rows.append({
            "policy": name,
            "accounts": accounts,
            "share_of_test_set": accounts / len(predictions),
            "observed_next_month_default_proxy": observed_pd,
            "mean_model_pd": mean_model_pd,
            "risk_limit_proxy": RISK_LIMIT_PD,
            "risk_limit_pass_observed": observed_pd <= RISK_LIMIT_PD,
            "incremental_credit_line": line,
            "incremental_spend_balance": balance,
            "net_benefit_1x_proxy": econ["net_benefit"],
            "net_benefit_2x_proxy": econ_2x["net_benefit"],
            "net_benefit_3x_proxy": econ_3x["net_benefit"],
            "breakeven_pd": econ["breakeven_pd"],
            "full_drawdown_net_1x": (
                econ["interchange_revenue"] + econ["interest_income"]
                - econ["funding_cost"] - full_loss_1x
            ),
            "full_drawdown_net_3x": (
                econ["interchange_revenue"] + econ["interest_income"]
                - econ["funding_cost"] - full_loss_3x
            ),
        })
    return pd.DataFrame(rows)


def main() -> None:
    """Fit the logistic model and save holdout metrics and policy comparisons."""
    source = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not source.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    data = pd.read_csv(source)
    metrics, calibration, predictions = fit_pd_model(data)
    comparison = compare_test_policies(predictions)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(OUTPUT_DIR / "pd_model_metrics.csv", index=False)
    calibration.to_csv(OUTPUT_DIR / "pd_model_calibration.csv", index=False)
    predictions.to_csv(OUTPUT_DIR / "pd_model_test_predictions.csv", index=False)
    comparison.to_csv(OUTPUT_DIR / "policy_model_comparison.csv", index=False)
    print("Holdout model metrics:\n", metrics.to_string(index=False))
    print("\nPolicy comparison on holdout:\n", comparison.to_string(index=False))


if __name__ == "__main__":
    main()
