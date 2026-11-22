"""Leave-one-city-out report by tier (H12).

    conda run -n myenv python scripts/sim/discovery/holdout_report.py
    conda run -n myenv python scripts/sim/discovery/holdout_report.py --json
    conda run -n myenv python scripts/sim/discovery/holdout_report.py --out data/reports/holdout.json

Covers the fitted H08 links and the aggregate outcomes with enough city rows.
A refused LOCO is printed as refused, never as a pass.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.model_discovery import holdout  # noqa: E402


def _row(name: str, entry: Dict[str, Any]) -> str:
    loco = entry.get("loco") or {}
    mae = loco.get("mae")
    mape = loco.get("mape")
    tiers = entry.get("per_tier") or {}
    tier_text = ", ".join(
        f"{tier}={v['mape']:.1%}" for tier, v in tiers.items()
        if v.get("mape") is not None) or "—"
    return (f"{name:28} {str(entry.get('form')):11} "
            f"{entry.get('rows') or 0:>3} {entry.get('loco_status'):>9} "
            f"{'—' if mae is None else f'{mae:,.1f}':>12} "
            f"{'—' if mape is None else f'{mape:.1%}':>7}  {tier_text}")


def render(report: Dict[str, Any]) -> str:
    lines = [f"HELD-OUT CITIES BY TIER (H12) | "
             f"min cities for LOCO: {report['minimum_loco_cities']}",
             "",
             f"{'link':28} {'form':11} {'n':>3} {'LOCO':>9} {'MAE':>12} "
             f"{'MAPE':>7}  by tier"]
    lines.append("-" * 105)
    lines.append("FITTED LINKS")
    for name, entry in report["fitted_links"].items():
        lines.append(_row(name, entry))
    lines.append("")
    lines.append("AGGREGATE OUTCOMES")
    for name, entry in report["outcome_links"].items():
        lines.append(_row(name, entry))
    refused = [n for table in (report["fitted_links"], report["outcome_links"])
               for n, e in table.items() if e.get("loco_status") == "refused"]
    if refused:
        lines += ["", "REFUSED: " + ", ".join(refused)]
    lines += ["", report["note"]]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="data/reports/holdout.json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = holdout.run()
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
