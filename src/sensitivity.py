"""One-at-a-time tornado sensitivity for the model-assisted holdout scenario."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    ANNUAL_SPEND_TURNS, APR, FUNDING_COST, INTERCHANGE_RATE,
    LOSS_GIVEN_DEFAULT, OUTPUT_DIR, REVOLVE_SHARE,
)
from src.risk_return import economics


def build_tornado(policy: pd.Series) -> pd.DataFrame:
    """Calculate low/base/high net benefit when one assumption changes at a time."""
    balance = float(policy["incremental_spend_balance"])
    pd_base = float(policy["default_rate_1x_proxy"])
    settings = [
        ("Annual spend turns", "turns", [6, ANNUAL_SPEND_TURNS, 18]),
        ("Revolve share", "revolve", [0.25, REVOLVE_SHARE, 0.75]),
        ("APR", "apr", [0.10, APR, 0.20]),
        ("LGD", "lgd", [0.50, LOSS_GIVEN_DEFAULT, 0.80]),
        ("PD multiplier", "pd_multiplier", [1, 1, 3]),
    ]
    rows = []
    base_params = {
        "turns": ANNUAL_SPEND_TURNS,
        "revolve": REVOLVE_SHARE,
        "apr": APR,
        "funding": FUNDING_COST,
        "interchange": INTERCHANGE_RATE,
        "lgd": LOSS_GIVEN_DEFAULT,
    }
    base_result = economics(balance, pd_base, **base_params)["net_benefit"]
    for label, key, values in settings:
        low, base, high = values
        low_params = base_params.copy()
        high_params = base_params.copy()
        low_pd = pd_base
        high_pd = pd_base
        if key == "pd_multiplier":
            low_pd = min(pd_base * low, 1.0)
            high_pd = min(pd_base * high, 1.0)
        else:
            low_params[key] = low
            high_params[key] = high
        low_net = economics(balance, low_pd, **low_params)["net_benefit"]
        high_net = economics(balance, high_pd, **high_params)["net_benefit"]
        rows.append({
            "assumption": label,
            "low_value": low,
            "base_value": base,
            "high_value": high,
            "base_net_benefit": base_result,
            "low_net_benefit": low_net,
            "high_net_benefit": high_net,
            "low_delta": low_net - base_result,
            "high_delta": high_net - base_result,
            "min_delta": min(low_net, high_net) - base_result,
            "max_delta": max(low_net, high_net) - base_result,
        })
    return pd.DataFrame(rows).sort_values(
        "max_delta", key=lambda values: values.abs(), ascending=True
    )


def make_tornado_chart(table: pd.DataFrame, path: Path) -> None:
    """Create a horizontal tornado chart around the baseline net benefit."""
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    for position, row in enumerate(table.itertuples(index=False)):
        ax.barh(
            position,
            (row.max_delta - row.min_delta) / 1e6,
            left=row.min_delta / 1e6,
            alpha=0.80,
        )
    ax.axvline(0, linewidth=1)
    ax.set_yticks(range(len(table)), table["assumption"])
    ax.set_xlabel("Change in net benefit vs base (NT$ million)")
    ax.set_title("One-at-a-time sensitivity — model-assisted holdout scenario (not a recommendation)")
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Generate tornado sensitivity outputs for the fixed model-assisted scenario."""
    comparison_path = OUTPUT_DIR / "policy_model_comparison.csv"
    if not comparison_path.exists():
        raise FileNotFoundError("Run python src/pd_model.py first.")
    comparison = pd.read_csv(comparison_path)
    candidate = comparison.loc[comparison["policy"].str.startswith("Model PD:")]
    if candidate.empty:
        raise RuntimeError("The model-assisted holdout scenario is missing.")
    source = candidate.iloc[0].copy()
    source["default_rate_1x_proxy"] = source["observed_next_month_default_proxy"]
    table = build_tornado(source)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUTPUT_DIR / "sensitivity_tornado.csv", index=False)
    make_tornado_chart(table, OUTPUT_DIR / "sensitivity_tornado.png")
    print(table[["assumption", "low_delta", "high_delta"]].to_string(index=False))


if __name__ == "__main__":
    main()
