"""Generate `docs/RESEARCH_REPORT.md` from the stored H31–H33 reports.

    conda run -n myenv python scripts/final_report.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.h33 import report  # noqa: E402


def main() -> int:
    path = report.write()
    print(f"[h33] wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
