"""Shared paths and transparent simulation assumptions."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RANDOM_STATE = 42  # Reserved for any stochastic extension; current rules are deterministic.
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "default of credit card clients.xls"
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_clients.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

PAYMENT_STATUS_COLS = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAYMENT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]
SEGMENT_ORDER = ["Prime", "Standard", "Subprime"]

# Scenario assumptions; these are not values estimated from the UCI dataset.
CLI_INCREASE_PCT = 0.25
SPEND_CONVERSION = 0.50
INTERCHANGE_RATE = 0.0175
LOSS_GIVEN_DEFAULT = 0.65
DEFAULT_RATE_UPLIFTS = [0.00, 0.01, 0.02, 0.05]

# Illustrative annual economics assumptions (not estimated from the dataset).
ANNUAL_SPEND_TURNS = 12
REVOLVE_SHARE = 0.50
APR = 0.15
FUNDING_COST = 0.03
RISK_LIMIT_PD = 0.15  # Assumed cap applied to the next-month PD proxy.
MODEL_UTILISATION_CUTOFF = 0.80
MODEL_CLI_INCREASE_PCT = 0.10
BOOTSTRAP_REPLICATES = 5_000
BOOTSTRAP_SEED = 42
