from pathlib import Path

RESULTS_DIR = Path(__file__).parent.parent / "analysis/csv-results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)