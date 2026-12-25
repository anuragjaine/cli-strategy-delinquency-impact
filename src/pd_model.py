"""Out-of-sample, non-demographic logistic-regression PD model.

The model uses an explicit credit-behaviour feature allow-list only. In
particular, age, sex, education, marriage and all derived demographic fields
are intentionally excluded.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    BILL_COLS, BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED, LOSS_GIVEN_DEFAULT,
    MODEL_CLI_INCREASE_PCT, MODEL_UTILISATION_CUTOFF, OUTPUT_DIR,
    PAYMENT_COLS, PAYMENT_STATUS_COLS, RISK_LIMIT_PD,
)
from src.risk_return import economics

RANDOM_STATE = 42
TEST_SIZE = 0.25
SPEND_CONVERSION = 0.50

# Explicit, auditable behavioural allow-list. Nothing outside this list can
# enter the PD model, even if the cleaned data contains other numeric fields.
PD_FEATURE_ALLOWLIST = tuple([
    "LIMIT_BAL",
    *PAYMENT_STATUS_COLS,
    *BILL_COLS,
    *PAYMENT_COLS,
    "UTILISATION_LATEST",
    "UTILISATION_AVG",
    "PAYMENT_TO_BILL_LATEST",
    "PAYMENT_TO_BILL_AVG",
    "DELAYED_REPAYMENT_COUNT",
    "MAX_DELAY",
    "RECENT_CLEAN",
])


def get_feature_frame(data: pd.DataFrame) -> pd.DataFrame:
    """Return only allow-listed credit behaviour features.

    Demographics and their derivatives (including category labels and
    one-hot encoded columns) are not in the allow-list and are ignored.
    """
    missing = [column for column in PD_FEATURE_ALLOWLIST if column not in data.columns]
    if missing:
        raise ValueError(f"Dataset is missing required PD behaviour features: {missing}")
    features = data.loc[:, list(PD_FEATURE_ALLOWLIST)].copy()
    features = features.replace([np.inf, -np.inf], np.nan)
    return features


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
    # Imputation and scaling are learned from training data only.
    model = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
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
    for column in [
        "RISK_SEGMENT", "UTILISATION_LATEST", "UTILISATION_AVG", "LIMIT_BAL",
        "RECENT_CLEAN", "CLI_ELIGIBLE",
    ]:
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
        "model": "Logistic regression (credit-behaviour features only)",
        "train_accounts": len(train_idx),
        "test_accounts": len(test_idx),
        "feature_count": X.shape[1],
        "feature_allowlist": ";".join(PD_FEATURE_ALLOWLIST),
        "demographics_included": False,
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "auc_roc": roc_auc_score(y_test, probability),
        "ks": ks_statistic(y_test, probability),
        "brier_score": brier_score_loss(y_test, probability),
    }])
    return metrics, calibration, predictions


def bootstrap_policy_comparison(
    predictions: pd.DataFrame,
    rule_mask: pd.Series,
    model_mask: pd.Series,
    n_bootstrap: int = BOOTSTRAP_REPLICATES,
    random_state: int = BOOTSTRAP_SEED,
) -> tuple[dict[str, tuple[float, float]], tuple[float, float], float]:
    """Paired row-bootstrap CIs for two holdout rates and their difference.

    The difference is model-policy default rate minus segment-rule default
    rate. Resampling whole held-out rows preserves overlap between policies.
    """
    y = predictions["DEFAULT"].to_numpy(dtype=float)
    rule = rule_mask.to_numpy(dtype=bool)
    model = model_mask.to_numpy(dtype=bool)
    if not rule.any() or not model.any():
        raise ValueError("Both policies must select at least one holdout account.")

    rng = np.random.default_rng(random_state)
    n = len(predictions)
    rule_rates = np.empty(n_bootstrap, dtype=float)
    model_rates = np.empty(n_bootstrap, dtype=float)
    differences = np.empty(n_bootstrap, dtype=float)
    for iteration in range(n_bootstrap):
        sampled = rng.integers(0, n, size=n)
        sampled_rule = rule[sampled]
        sampled_model = model[sampled]
        sampled_y = y[sampled]
        rule_rates[iteration] = sampled_y[sampled_rule].mean()
        model_rates[iteration] = sampled_y[sampled_model].mean()
        differences[iteration] = model_rates[iteration] - rule_rates[iteration]

    intervals = {
        "segment_rule": tuple(np.quantile(rule_rates, [0.025, 0.975]).tolist()),
        "model_policy": tuple(np.quantile(model_rates, [0.025, 0.975]).tolist()),
    }
    difference_interval = tuple(np.quantile(differences, [0.025, 0.975]).tolist())
    point_difference = float(y[model].mean() - y[rule].mean())
    return intervals, difference_interval, point_difference


def build_selection_audit(
    predictions: pd.DataFrame,
    raw_model_mask: pd.Series,
    final_model_mask: pd.Series,
) -> pd.DataFrame:
    """Report raw model-selected account counts before/after recent-late exclusion."""
    rows: list[dict] = []
    for stage, mask in [
        ("before_recent_late_exclusion", raw_model_mask),
        ("after_recent_late_exclusion", final_model_mask),
    ]:
        selected = predictions.loc[mask]
        for segment in ["Prime", "Standard", "Subprime"]:
            group = selected.loc[selected["RISK_SEGMENT"] == segment]
            rows.append({
                "stage": stage,
                "segment": segment,
                "selected_accounts": len(group),
                "recent_late_accounts": int((~group["RECENT_CLEAN"].astype(bool)).sum()),
                "observed_next_month_default_rate": (
                    float(group["DEFAULT"].mean()) if len(group) else np.nan
                ),
                "mean_model_pd": float(group["MODEL_PD"].mean()) if len(group) else np.nan,
            })
        rows.append({
            "stage": stage,
            "segment": "TOTAL",
            "selected_accounts": len(selected),
            "recent_late_accounts": int((~selected["RECENT_CLEAN"].astype(bool)).sum()),
            "observed_next_month_default_rate": (
                float(selected["DEFAULT"].mean()) if len(selected) else np.nan
            ),
            "mean_model_pd": float(selected["MODEL_PD"].mean()) if len(selected) else np.nan,
        })
    return pd.DataFrame(rows)


def compare_test_policies(
    predictions: pd.DataFrame,
    n_bootstrap: int = BOOTSTRAP_REPLICATES,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compare a Prime rule with a model policy after removing recent delinquencies.

    All thresholds are fixed before holdout evaluation: utilisation >=80%,
    model PD <=15%, 10% CLI increase. The test set is not used to tune them.
    """
    util = predictions["UTILISATION_LATEST"].astype(float)
    limit = predictions["LIMIT_BAL"].astype(float)
    average_util = predictions["UTILISATION_AVG"].astype(float)
    recent_clean = predictions["RECENT_CLEAN"].astype(bool)

    rule_mask = predictions["RISK_SEGMENT"].eq("Prime") & util.ge(MODEL_UTILISATION_CUTOFF)
    raw_model_mask = util.ge(MODEL_UTILISATION_CUTOFF) & predictions["MODEL_PD"].le(RISK_LIMIT_PD)
    # Explicitly remove any selected borrower with a positive repayment status
    # in PAY_0 / PAY_2 / PAY_3, including Standard and Subprime clients.
    model_mask = raw_model_mask & recent_clean

    audit = build_selection_audit(predictions, raw_model_mask, model_mask)
    intervals, difference_interval, point_difference = bootstrap_policy_comparison(
        predictions, rule_mask, model_mask, n_bootstrap=n_bootstrap,
    )

    policies = {
        "Segment rule: Prime, utilisation >=80%": (rule_mask, "segment_rule"),
        "Model PD: utilisation >=80%, predicted PD <=15%, recent-clean": (
            model_mask, "model_policy"
        ),
    }
    rows = []
    for name, (mask, interval_key) in policies.items():
        group = predictions.loc[mask]
        accounts = len(group)
        observed_pd = float(group["DEFAULT"].mean()) if accounts else 0.0
        mean_model_pd = float(group["MODEL_PD"].mean()) if accounts else 0.0
        line = float((limit.loc[mask] * MODEL_CLI_INCREASE_PCT).sum())
        balance = float((limit.loc[mask] * MODEL_CLI_INCREASE_PCT
                         * average_util.loc[mask] * SPEND_CONVERSION).sum())
        econ = economics(balance, observed_pd)
        econ_2x = economics(balance, min(observed_pd * 2, 1.0))
        econ_3x = economics(balance, min(observed_pd * 3, 1.0))
        full_loss_1x = line * observed_pd * LOSS_GIVEN_DEFAULT
        full_loss_3x = line * min(observed_pd * 3, 1.0) * LOSS_GIVEN_DEFAULT
        rows.append({
            "policy": name,
            "accounts": accounts,
            "share_of_test_set": accounts / len(predictions),
            "observed_next_month_default_proxy": observed_pd,
            "default_rate_ci_95_low": intervals[interval_key][0],
            "default_rate_ci_95_high": intervals[interval_key][1],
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
    comparison = pd.DataFrame(rows)
    difference = pd.DataFrame([{
        "difference_definition": "model policy minus segment rule, percentage points",
        "difference_percentage_points": point_difference * 100,
        "difference_ci_95_low_pp": difference_interval[0] * 100,
        "difference_ci_95_high_pp": difference_interval[1] * 100,
        "bootstrap_replicates": n_bootstrap,
        "bootstrap_seed": BOOTSTRAP_SEED,
    }])
    return comparison, difference, audit


def main() -> None:
    """Fit the logistic model and save holdout metrics, intervals and audit."""
    source = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not source.exists():
        raise FileNotFoundError("Run \`python src/cli_simulation.py\` first.")
    data = pd.read_csv(source)
    metrics, calibration, predictions = fit_pd_model(data)
    comparison, difference, audit = compare_test_policies(predictions)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(OUTPUT_DIR / "pd_model_metrics.csv", index=False)
    calibration.to_csv(OUTPUT_DIR / "pd_model_calibration.csv", index=False)
    # Local diagnostic only; excluded from version control.
    predictions.to_csv(OUTPUT_DIR / "pd_model_test_predictions.csv", index=False)
    comparison.to_csv(OUTPUT_DIR / "policy_model_comparison.csv", index=False)
    difference.to_csv(OUTPUT_DIR / "policy_default_rate_difference.csv", index=False)
    audit.to_csv(OUTPUT_DIR / "model_policy_selection_audit.csv", index=False)
    print("Holdout model metrics:\n", metrics.to_string(index=False))
    print("\nModel-selected accounts before/after recent-late exclusion:\n", audit.to_string(index=False))
    print("\nPolicy comparison with bootstrap intervals:\n", comparison.to_string(index=False))
    print("\nPaired bootstrap default-rate difference:\n", difference.to_string(index=False))


if __name__ == "__main__":
    main()
