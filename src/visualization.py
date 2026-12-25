"""Create presentation-ready charts from the generated analysis tables."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import OUTPUT_DIR, PAYMENT_STATUS_COLS, SEGMENT_ORDER


def _save(fig: plt.Figure, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_charts(data: pd.DataFrame) -> None:
    """Write default-rate, utilisation, risk-return and delinquency-trend plots."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    profile = data.groupby("RISK_SEGMENT").agg(
        default_rate=("DEFAULT", "mean"),
        utilisation=("UTILISATION_AVG", "mean"),
    ).reindex(SEGMENT_ORDER)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    bars = ax.bar(profile.index, profile["default_rate"] * 100)
    ax.set_title("Next-month default rate by repayment-risk segment")
    ax.set_ylabel("Borrowers defaulting next month (%)")
    ax.set_xlabel("Rule-based risk segment")
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.set_ylim(0, max(55, profile["default_rate"].max() * 120))
    _save(fig, "segment_default_rates.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    for segment in SEGMENT_ORDER:
        values = data.loc[data["RISK_SEGMENT"] == segment, "UTILISATION_AVG"].clip(0, 2)
        ax.hist(values, bins=35, density=True, alpha=0.40, label=segment)
    ax.set_title("Average six-month credit utilisation distribution")
    ax.set_xlabel("Average bill / credit limit (clipped at 200% for display)")
    ax.set_ylabel("Density")
    ax.legend(frameon=False)
    _save(fig, "utilisation_distributions.png")

    risk_path = OUTPUT_DIR / "risk_return_by_segment.csv"
    if risk_path.exists():
        risk = pd.read_csv(risk_path).set_index("scenario").reindex(SEGMENT_ORDER)
        fig, ax = plt.subplots(figsize=(8.5, 4.8))
        x = np.arange(len(risk))
        width = 0.36
        ax.bar(x - width / 2, risk["interchange_revenue"] / 1e6, width,
               label="Interchange revenue")
        ax.bar(x + width / 2, risk["expected_loss"] / 1e6, width,
               label="Expected loss")
        ax.set_xticks(x, risk.index)
        ax.set_title("Illustrative 25% CLI scenario: revenue vs expected loss")
        ax.set_ylabel("NT$ million")
        ax.legend(frameon=False)
        _save(fig, "risk_return_by_segment.png")

    # Month order in the original file is reversed; restore April -> September.
    month_columns = ["PAY_6", "PAY_5", "PAY_4", "PAY_3", "PAY_2", "PAY_0"]
    month_names = ["Apr", "May", "Jun", "Jul", "Aug", "Sep"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for segment in SEGMENT_ORDER:
        subset = data.loc[data["RISK_SEGMENT"] == segment, month_columns]
        rates = subset.gt(0).mean(axis=0) * 100
        ax.plot(month_names, rates.values, marker="o", label=segment)
    ax.set_title("Historical monthly delinquency rate by risk segment")
    ax.set_ylabel("Share of borrowers with a positive delay status (%)")
    ax.set_xlabel("Observed month in 2005")
    ax.legend(frameon=False)
    _save(fig, "historical_delinquency_trend.png")


def main() -> None:
    """Read the simulated client data and create all charts."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run `python src/cli_simulation.py` first.")
    make_charts(pd.read_csv(path))
    print(f"Charts saved under {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
