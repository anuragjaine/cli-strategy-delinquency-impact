"""Run the complete CLI strategy analysis once the official UCI workbook is present."""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_prep import main as prepare
from src.segmentation import main as segment
from src.sql_validation import main as sql_validate
from src.cli_simulation import main as simulate
from src.risk_return import main as risk_return
from src.policy_grid import main as policy_grid
from src.pd_model import main as pd_model
from src.sensitivity import main as sensitivity
from src.reporting import main as reporting
from src.visualization import main as visualise


def main() -> None:
    """Execute every project stage in dependency order."""
    prepare()
    segment()
    sql_validate()
    simulate()
    risk_return()
    policy_grid()
    pd_model()
    sensitivity()
    reporting()
    visualise()
    print("\nPipeline complete. Review the README and outputs/ directory.")


if __name__ == "__main__":
    main()
