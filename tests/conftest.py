from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from finance_data_collector.dev_guard import ensure_package_within_root

ensure_package_within_root(
    "finance_data_collector",
    ROOT,
    extra_modules=("finance_data_collector.runtime.live_fetch",),
)
