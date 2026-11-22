"""Confirm a stored run re-runs identically and re-grades (H12).

    conda run -n myenv python scripts/sim/discovery/check_reproducibility.py
    conda run -n myenv python scripts/sim/discovery/check_reproducibility.py --run-id <id> --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.model_discovery import reproducibility  # noqa: E402


def render(report: Dict[str, Any]) -> str:
    rerun = report["rerun"]
    comp = rerun["comparison"]
    regrade = report["regrade"]
    lines = [f"REPRODUCIBILITY — {report['run_id']} ({rerun['city']}, "
             f"{rerun['policy']})",
             f"re-run compared: {comp['compared']} numbers | identical: "
             f"{comp['identical']} | max diff: {comp['max_abs_diff']:.3g}",
             f"regrade source: {regrade['source']}",
             f"claim tier: {', '.join(regrade['claim_strength'])}",
             f"PASSED: {report['passed']}"]
    for bad in comp["mismatches"]:
        lines.append(f"  mismatch {bad['key']}: stored {bad['stored']!r} "
                     f"fresh {bad['fresh']!r}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=reproducibility.DEFAULT_RUN)
    ap.add_argument("--out", default="data/reports/reproducibility.json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = reproducibility.check(args.run_id)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(report, indent=1) if args.json else render(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
