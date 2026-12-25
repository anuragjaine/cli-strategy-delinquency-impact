"""Run the complete CLI strategy analysis after downloading the UCI workbook."""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_prep import main as prepare
from src.segmentation import main as segment
from src.cli_simulation import main as simulate
from src.risk_return import main as risk_return
from src.did_analysis import main as did
from src.visualization import main as visualise


def main() -> None:
    """Execute every project stage in dependency order."""
    prepare()
    segment()
    simulate()
    risk_return()
    did()
    visualise()
    print("\nPipeline complete. Review the README and outputs/ directory.")


if __name__ == "__main__":
    main()
