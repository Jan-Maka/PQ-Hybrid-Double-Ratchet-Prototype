from pathlib import Path

RESULTS_DIR = Path(__file__).parent.parent / "test-results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)