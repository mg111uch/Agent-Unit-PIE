"""Rolling-origin Delhi backcast (H12).

    conda run -n myenv python scripts/sim/discovery/run_backcast.py
    conda run -n myenv python scripts/sim/discovery/run_backcast.py --json --fields population
    conda run -n myenv python scripts/sim/discovery/run_backcast.py --out data/reports/backcast.json

Writes a full JSON report and prints one row per scored segment. Missing years
are omitted, never filled with zero. `derived` targets are labelled.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.model_discovery import backcast  # noqa: E402


def render(report: Dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [f"DELHI BACKCAST {report['window_requested'][0]}-"
             f"{report['window_requested'][1]} (H12, DATA_VALIDATION)",
             f"city: {report['city']} | fields: {summary['fields']} | "
             f"scored segments: {summary['scored_segments']} | "
             f"points: {summary['scored_points']} | "
             f"failing: {summary['failing_segments']}",
             "",
             f"{'field':30} {'window':11} {'truth':9} {'n':>3} {'MAE':>12} "
             f"{'MAPE':>7} {'bias':>7} verdict"]
    lines.append("-" * 110)
    for field, body in report["fields"].items():
        for seg in body["segments"]:
            err = seg["scored_error"]
            window = f"{seg['window'][0]}-{seg['window'][1]}"
            mae = "—" if err["mae"] is None else f"{err['mae']:,.0f}"
            mape = "—" if err["mape"] is None else f"{err['mape']:.1%}"
            bias = "—" if err["bias"] is None else f"{err['bias']:+.1%}"
            lines.append(f"{field:30} {window:11} {seg['scored_truth']:9} "
                         f"{err['n']:>3} {mae:>12} {mape:>7} {bias:>7} "
                         f"{seg['verdict']}")
    notes = sorted({n for body in report["fields"].values()
                    for n in body["notes"]})
    if notes:
        lines += ["", "NOTES"]
        lines += [f"  - {n}" for n in notes]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--city", default=backcast.CITY)
    ap.add_argument("--fields", nargs="*", default=None)
    ap.add_argument("--out", default="data/reports/backcast.json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = backcast.run(args.city, fields=args.fields)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print(render(report))
        print(f"\nstored: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
