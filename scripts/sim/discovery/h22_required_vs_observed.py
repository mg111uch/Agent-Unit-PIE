"""Required-versus-observed growth inputs and the growth-accounting table (H22).

    conda run -n myenv python scripts/sim/discovery/h22_required_vs_observed.py
    conda run -n myenv python scripts/sim/discovery/h22_required_vs_observed.py --no-write
    conda run -n myenv python scripts/sim/discovery/h22_required_vs_observed.py --json

Writes `data/reports/h22_required_vs_observed.json` and
`data/reports/growth_accounting.csv` (registered in the vault as
`h22_growth_accounting`). The numbers are scenario arithmetic on the growth
identity, not a forecast; every ratio is printed against its observed value.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    growth_accounting as ga, required_vs_observed as rvo)


def gate_stamp() -> Dict[str, Any]:
    """The stamp of the last gate run, so every headline number carries it."""
    path = ROOT / "data" / "reports" / "gates.json"
    if not path.is_file():
        return {"gates_passed": "n/a", "detail": "no gates.json yet"}
    try:
        doc = json.loads(path.read_text())
    except json.JSONDecodeError:
        return {"gates_passed": "n/a", "detail": "gates.json is unreadable"}
    rows = doc.get("rows") or []
    passed = sum(1 for r in rows if r.get("status") == "pass")
    return {"version": doc.get("version"), "gates_passed": f"{passed}/{len(rows)}",
            "passed_gates": [r["name"] for r in rows
                             if r.get("status") == "pass"]}


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "data" / "reports"
                                             / "h22_required_vs_observed.json"))
    parser.add_argument("--csv", default=str(ROOT / "data" / "reports"
                                             / "growth_accounting.csv"))
    parser.add_argument("--start", type=int, default=ga.GATE_PERIOD[0])
    parser.add_argument("--end", type=int, default=ga.GATE_PERIOD[1])
    parser.add_argument("--no-write", action="store_true",
                        help="compute and print only; do not touch the vault")
    parser.add_argument("--json", action="store_true", help="print full JSON")
    args = parser.parse_args(argv)

    stamp = gate_stamp()
    accounting = ga.report(None if args.no_write else args.csv,
                           start=args.start, end=args.end,
                           write=not args.no_write)
    doc = rvo.report(stamp)
    doc["growth_accounting"] = {
        "period": accounting["period"],
        "countries": accounting["countries"],
        "distribution": accounting["distribution"],
        "derived_source_id": accounting.get("derived_source_id"),
        "derived_path": accounting.get("derived_path"),
        "manifest_sha256": accounting.get("manifest_sha256"),
    }
    if not args.no_write:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        print(f"wrote {target} and {args.csv}")
    if args.json:
        print(json.dumps(doc, indent=1, sort_keys=True))
    else:
        print(rvo.render(doc))
        dist = accounting["distribution"]
        growth = dist.get("output_growth") or {}
        tfp = dist.get("tfp_growth") or {}
        if growth.get("n"):
            print(f"PWT {accounting['period'][0]}-{accounting['period'][1]} "
                  f"({accounting['countries']} countries): output growth "
                  f"p10/median/p90 {growth['p10']:.2%}/{growth['median']:.2%}/"
                  f"{growth['p90']:.2%}; TFP {tfp['p10']:.2%}/"
                  f"{tfp['median']:.2%}/{tfp['p90']:.2%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
