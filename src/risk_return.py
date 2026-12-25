"""Annualised scenario economics for simulated credit-line increases.

The one-month next-period default label is used as an annual-PD proxy only
because the dataset has no annual performance window. This likely understates
annual default risk. Results are therefore shown at 1x, 2x and 3x that proxy.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    ANNUAL_SPEND_TURNS, APR, FUNDING_COST, INTERCHANGE_RATE,
    LOSS_GIVEN_DEFAULT, OUTPUT_DIR, REVOLVE_SHARE, SEGMENT_ORDER,
)


def economics(
    balance: float,
    pd_annual: float,
    turns: float = ANNUAL_SPEND_TURNS,
    revolve: float = REVOLVE_SHARE,
    apr: float = APR,
    funding: float = FUNDING_COST,
    interchange: float = INTERCHANGE_RATE,
    lgd: float = LOSS_GIVEN_DEFAULT,
) -> dict[str, float]:
    """Calculate annual fee, interest, funding cost, loss and breakeven PD.

    Balance is the simulated incremental spend amount, treated as an average
    incremental balance. Other parameters are illustrative assumptions.
    """
    balance = max(float(balance), 0.0)
    pd_annual = min(max(float(pd_annual), 0.0), 1.0)
    fee = balance * turns * interchange
    interest = balance * revolve * apr
    cost = balance * funding
    loss = balance * pd_annual * lgd
    return {
        "interchange_revenue": fee,
        "interest_income": interest,
        "funding_cost": cost,
        "expected_loss": loss,
        "net_benefit": fee + interest - cost - loss,
        "breakeven_pd": (fee + interest - cost) / (balance * lgd) if balance else 0.0,
    }


def _metrics_for_group(group: pd.DataFrame, scenario: str) -> pd.DataFrame:
    """Build 1x/2x/3x PD proxy economics plus full-new-limit drawdown stress."""
    if group.empty:
        base_pd = 0.0
        spend_balance = 0.0
        new_limit = 0.0
    else:
        base_pd = float(group["DEFAULT"].mean())
        spend_balance = float(group["HYPOTHETICAL_SPEND_UPLIFT"].sum())
        new_limit = float(group["HYPOTHETICAL_INCREMENTAL_LINE"].sum())

    rows = []
    for multiplier in (1, 2, 3):
        pd_proxy = min(base_pd * multiplier, 1.0)
        result = economics(spend_balance, pd_proxy)
        full_drawdown_loss = new_limit * pd_proxy * LOSS_GIVEN_DEFAULT
        full_drawdown_net = (
            result["interchange_revenue"] + result["interest_income"]
            - result["funding_cost"] - full_drawdown_loss
        )
        rows.append({
            "scenario": scenario,
            "pd_multiplier": f"{multiplier}x",
            "accounts": len(group),
            "pd_annual_proxy": pd_proxy,
            "incremental_spend_balance": spend_balance,
            "new_limit_full_drawdown": new_limit,
            **result,
            "full_drawdown_expected_loss": full_drawdown_loss,
            "full_drawdown_net_benefit": full_drawdown_net,
        })
    return pd.DataFrame(rows)


def build_risk_return(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create segment/policy economics and PD-multiplier sensitivity tables."""
    segment_table = pd.concat([
        _metrics_for_group(data.loc[data["RISK_SEGMENT"] == segment], segment)
        for segment in SEGMENT_ORDER
    ], ignore_index=True)
    eligible = data.loc[data["CLI_ELIGIBLE"].astype(bool)]
    policy_table = _metrics_for_group(eligible, "CLI policy eligible")

    sensitivity_rows = []
    base_pd = float(eligible["DEFAULT"].mean()) if len(eligible) else 0.0
    balance = float(eligible["INCREMENTAL_SPEND_BALANCE"].sum()) if len(eligible) else 0.0
    new_limit = float(eligible["HYPOTHETICAL_INCREMENTAL_LINE"].sum()) if len(eligible) else 0.0
    for multiplier in (1, 2, 3):
        stressed_pd = min(base_pd * multiplier, 1.0)
        metrics = economics(balance, stressed_pd)
        full_loss = new_limit * stressed_pd * LOSS_GIVEN_DEFAULT
        sensitivity_rows.append({
            "pd_multiplier": f"{multiplier}x",
            "pd_annual_proxy": stressed_pd,
            "incremental_spend_balance": balance,
            **metrics,
            "full_drawdown_expected_loss": full_loss,
            "full_drawdown_net_benefit": (
                metrics["interchange_revenue"] + metrics["interest_income"]
                - metrics["funding_cost"] - full_loss
            ),
        })
    return segment_table, policy_table, pd.DataFrame(sensitivity_rows)


def main() -> None:
    """Read simulated client data and save annual economics tables."""
    path = OUTPUT_DIR / "cli_simulation_clients.csv"
    if not path.exists():
        raise FileNotFoundError("Run python src/cli_simulation.py first.")
    data = pd.read_csv(path)
    segments, policy, sensitivity = build_risk_return(data)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    segments.to_csv(OUTPUT_DIR / "risk_return_by_segment.csv", index=False)
    policy.to_csv(OUTPUT_DIR / "policy_risk_return.csv", index=False)
    sensitivity.to_csv(OUTPUT_DIR / "policy_sensitivity.csv", index=False)
    print("Segment annual economics:\n", segments.to_string(index=False))
    print("\nPolicy PD sensitivity:\n", sensitivity.to_string(index=False))


if __name__ == "__main__":
    main()
