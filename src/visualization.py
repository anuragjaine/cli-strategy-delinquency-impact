"""Create presentation-ready charts from generated analysis tables."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import OUTPUT_DIR, SEGMENT_ORDER


def _save(fig: plt.Figure, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_charts(data: pd.DataFrame) -> None:
    """Write segment-default, utilisation and risk-return plots."""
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
        risk = pd.read_csv(risk_path)
        risk = risk.loc[risk["pd_multiplier"] == "1x"].set_index("scenario").reindex(SEGMENT_ORDER)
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


def main() -> None:
    """Read simulated client data and create charts."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    make_charts(pd.read_csv(path))
    print(f"Charts saved under {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
