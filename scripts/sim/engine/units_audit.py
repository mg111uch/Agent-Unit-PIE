#!/usr/bin/env python3
"""H58 units audit CLI: coverage + gap ledger -> data/reports/units_audit.json.

    conda run -n myenv python scripts/sim/engine/units_audit.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))  # noqa: E402

from modules.simulators.popula_dyn.ext.units_layer import audit  # noqa: E402

OUT = ROOT / "data/reports/units_audit.json"


def main() -> int:
    rep = audit.report()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    for cat, cov in rep["coverage"].items():
        print(f"{cat}: declared {cov['declared']}/{cov['total']} "
              f"({cov['pct_declared']}%) inferred={cov['inferred_needs_review']} "
              f"undeclared={cov['undeclared']}")
    print(f"gaps: {len(rep['gap_ledger'])} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
