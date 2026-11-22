"""Required dematerialization for 100x / 1000x and the H23 material answer.

    conda run -n myenv python scripts/sim/earth/h23_required_dematerialization.py
    conda run -n myenv python scripts/sim/earth/h23_required_dematerialization.py --no-write
    conda run -n myenv python scripts/sim/earth/h23_required_dematerialization.py --json

Writes `data/reports/h23_required_dematerialization.json`. Every headline number
carries the gate stamp from `data/reports/gates.json`.

The engine block answers the handout question directly: over the 50-year urban
run, in what share of years is `materials` the binding constraint, and how does
the material requirement compare with the observed dematerialization.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    dematerialization as dm)

HORIZON = 50


def gate_stamp() -> dict:
    path = ROOT / "data" / "reports" / "gates.json"
    if not path.is_file():
        return {"gates_passed": "n/a", "detail": "no gates.json yet"}
    doc = json.loads(path.read_text())
    rows = doc.get("rows") or []
    passed = sum(1 for r in rows if r.get("status") == "pass")
    return {"version": doc.get("version"),
            "gates_passed": f"{passed}/{len(rows)}",
            "passed_gates": [r["name"] for r in rows
                             if r.get("status") == "pass"]}


def engine_binding() -> dict:
    cfg, params = packs.build("urban")
    cfg["horizon_years"] = HORIZON
    cfg["record_every_years"] = HORIZON
    cfg["scenarios"] = 1
    out = AggregateModel(cfg, params).run()
    names = list(out["binder_names"])
    sequence = np.asarray(out["binder_sequence"])[0]
    counts = np.bincount(sequence, minlength=len(names))
    share = {name: float(c / max(sequence.size, 1))
             for name, c in zip(names, counts)}
    block = dict(out["resources"])
    return {
        "horizon": HORIZON,
        "final_multiple": float(out["final_multiple"][0]),
        "binding_share": share.get("materials", 0.0),
        "binding_shares": share,
        "renewable_share_end": float(
            np.asarray(out["renewable_share_trajectory"])[0][-1]),
        "circularity_end": float(
            np.asarray(out["circularity_trajectory"])[0][-1]),
        "resources": {name: {k: v for k, v in entry.items() if k != "last"}
                      for name, entry in block.items()},
    }


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(
        ROOT / "data" / "reports" / "h23_required_dematerialization.json"))
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    stamp = gate_stamp()
    doc = dm.report(stamp, engine=engine_binding())
    if not args.no_write:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        print(f"wrote {target}")
    if args.json:
        print(json.dumps(doc, indent=1, sort_keys=True))
    else:
        print(dm.render(doc))
        engine = doc["engine"]
        print(f"engine urban 50y multiple {engine['final_multiple']:.2f}; "
              f"materials binds {engine['binding_share']:.0%} of years")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
