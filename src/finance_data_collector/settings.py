from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = PROJECT_ROOT / "data"
ARTIFACTS_RELATIVE_ROOT = Path("data") / "artifacts"
ARTIFACTS_ROOT = PROJECT_ROOT / ARTIFACTS_RELATIVE_ROOT
