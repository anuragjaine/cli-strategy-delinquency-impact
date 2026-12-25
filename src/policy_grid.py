"""Risk-constrained grid of utilisation cut-offs and credit-line increases."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    CLI_INCREASE_PCT, LOSS_GIVEN_DEFAULT, OUTPUT_DIR, RISK_LIMIT_PD,
    SEGMENT_ORDER, SPEND_CONVERSION,
)
from src.risk_return import economics

UTILISATION_CUTOFFS = (0.50, 0.60, 0.70, 0.80, 0.90)
CLI_INCREASES = (0.10, 0.15, 0.25)


def build_policy_grid(data: pd.DataFrame) -> pd.DataFrame:
    """Evaluate segment × utilisation threshold × line-increase scenarios.

    The observed next-month default frequency is used as a PD proxy. Net
    benefits use incremental spend as the average incremental balance.
    Full-drawdown loss stress uses the entire incremental credit line.
    """
    rows: list[dict] = []
    for segment in SEGMENT_ORDER:
        segment_data = data.loc[data["RISK_SEGMENT"] == segment]
        for cutoff in UTILISATION_CUTOFFS:
            cohort = segment_data.loc[segment_data["UTILISATION_LATEST"] >= cutoff]
            for increase in CLI_INCREASES:
                accounts = len(cohort)
                default_rate = float(cohort["DEFAULT"].mean()) if accounts else 0.0
                new_limit = float((cohort["LIMIT_BAL"] * increase).sum())
                spend_balance = float(
                    (cohort["LIMIT_BAL"] * increase * cohort["UTILISATION_AVG"]
                     * SPEND_CONVERSION).sum()
                )
                base = economics(spend_balance, default_rate)
                pd_2x = min(default_rate * 2, 1.0)
                pd_3x = min(default_rate * 3, 1.0)
                econ_2x = economics(spend_balance, pd_2x)
                econ_3x = economics(spend_balance, pd_3x)
                full_drawdown_loss_1x = new_limit * default_rate * LOSS_GIVEN_DEFAULT
                full_drawdown_loss_3x = new_limit * pd_3x * LOSS_GIVEN_DEFAULT
                rows.append({
                    "segment": segment,
                    "utilisation_cutoff": cutoff,
                    "cli_increase_pct": increase,
                    "accounts": accounts,
                    "default_rate_1x_proxy": default_rate,
                    "incremental_credit_line": new_limit,
                    "incremental_spend_balance": spend_balance,
                    "interchange_revenue": base["interchange_revenue"],
                    "interest_income": base["interest_income"],
                    "funding_cost": base["funding_cost"],
                    "expected_loss_1x": base["expected_loss"],
                    "net_benefit_1x": base["net_benefit"],
                    "net_benefit_2x": econ_2x["net_benefit"],
                    "net_benefit_3x": econ_3x["net_benefit"],
                    "breakeven_pd": base["breakeven_pd"],
                    "full_drawdown_loss_1x": full_drawdown_loss_1x,
                    "full_drawdown_net_1x": (
                        base["interchange_revenue"] + base["interest_income"]
                        - base["funding_cost"] - full_drawdown_loss_1x
                    ),
                    "full_drawdown_loss_3x": full_drawdown_loss_3x,
                    "full_drawdown_net_3x": (
                        base["interchange_revenue"] + base["interest_income"]
                        - base["funding_cost"] - full_drawdown_loss_3x
                    ),
                    "risk_limit_pd": RISK_LIMIT_PD,
                    "risk_limit_pass": default_rate <= RISK_LIMIT_PD,
                    "is_recommended": False,
                })

    grid = pd.DataFrame(rows)
    # Conservative pilot selection: prefer Prime; apply the strictest tested
    # utilisation hurdle and smallest line step, subject to the PD-proxy cap.
    chosen = grid.loc[
        (grid["segment"] == "Prime")
        & (grid["utilisation_cutoff"] == 0.90)
        & (grid["cli_increase_pct"] == 0.10)
        & (grid["risk_limit_pass"])
    ]
    if chosen.empty:
        candidates = grid.loc[(grid["segment"] == "Prime") & grid["risk_limit_pass"]]
        if not candidates.empty:
            chosen_index = candidates.sort_values(
                ["cli_increase_pct", "utilisation_cutoff"], ascending=[True, False]
            ).index[0]
            grid.loc[chosen_index, "is_recommended"] = True
    else:
        grid.loc[chosen.index[0], "is_recommended"] = True
    return grid


def main() -> None:
    """Create the scenario grid from the simulated borrower-level file."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    grid = build_policy_grid(pd.read_csv(path))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_columns = [
        "segment", "utilisation_cutoff", "cli_increase_pct", "accounts",
        "default_rate_1x_proxy", "incremental_credit_line", "incremental_spend_balance",
        "net_benefit_1x", "net_benefit_2x", "net_benefit_3x", "breakeven_pd",
        "full_drawdown_net_1x", "full_drawdown_net_3x", "risk_limit_pd",
        "risk_limit_pass", "is_recommended",
    ]
    grid[output_columns].to_csv(OUTPUT_DIR / "policy_grid.csv", index=False)
    print("Risk-constrained recommendation:")
    print(grid.loc[grid["is_recommended"]].to_string(index=False))


if __name__ == "__main__":
    main()
