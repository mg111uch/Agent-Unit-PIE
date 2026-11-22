"""Run and store one H12 continuous-discovery cycle.

    conda run -n myenv python scripts/sim/discovery/run_discovery_cycle.py
    conda run -n myenv python scripts/sim/discovery/run_discovery_cycle.py --json --no-store

The cycle is driven by `model_discovery.loop.DiscoveryLoop`; a candidate is
promoted only after the independent stage validates it and the H07 gate agrees.
The full result is written under `data/discovery/cycles/` and recorded as a
stored run. Re-running is safe: a promoted version is never overwritten.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.model_discovery import cycle, storage  # noqa: E402


def render(result: Dict[str, Any]) -> str:
    lines = [f"H12 DISCOVERY CYCLE ({result['version']})",
             f"model: {result['model_id']} | hypothesis: "
             f"{result.get('hypothesis_id')} | validated: "
             f"{result['validated_on_independent']} | promoted: "
             f"{result['promoted']}", "",
             f"{'stage':17} {'status':9} detail"]
    lines.append("-" * 92)
    for stage in result["stages"]:
        name, status = stage.get("stage"), stage.get("status")
        detail = ""
        if name == "compare" and stage.get("output"):
            out = stage["output"]
            best, inc = out.get("best") or {}, out.get("incumbent") or {}
            detail = (f"best {best.get('form')} "
                      f"MAPE {((best.get('error') or {}).get('mape')):.3f} vs "
                      f"incumbent MAPE {((inc.get('error') or {}).get('mape')):.3f}")
        elif name == "test_independent" and stage.get("output"):
            out = stage["output"]
            detail = (f"2011 MAPE {out['independent_error']['mape']:.3f} "
                      f"(incumbent {out['incumbent_error']['mape']:.3f}), "
                      f"validated={out['validated']}")
        elif name == "promote" and stage.get("output"):
            out = stage["output"]
            detail = out.get("reason") or ""
            if out.get("version"):
                detail = f"{out.get('model_id')}@{out['version']} " + detail
        elif name == "propose" and stage.get("output"):
            detail = (f"{stage['output'].get('form')} hypothesis "
                      f"{stage['output'].get('hypothesis_id')}")
            held = stage["output"].get("heldout_hypothesis_ids") or []
            if held:
                detail += "; held-out gaps: " + ", ".join(held)
        lines.append(f"{str(name):17} {str(status):9} {detail}")
    decision = result.get("decision") or {}
    lines += ["", f"gate: promote={decision.get('promote')} "
                   f"reason={decision.get('reason')}"]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backcast", default="data/reports/backcast.json")
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = None
    path = Path(args.backcast)
    if not path.is_absolute():
        path = ROOT / path
    if path.is_file():
        report = json.loads(path.read_text())
    result = cycle.run_cycle(report)
    stored = {}
    if not args.no_store:
        cycle_id = (storage.utc_now().replace(":", "").replace("-", "")
                    .split("+")[0])
        cycle_path = storage.discovery_dir() / "cycles" / f"{cycle_id}.json"
        storage.write_json(cycle_path, result)
        run = run_store.start_run(
            {"handout": "H12", "model": "discovery_cycle",
             "model_id": result["model_id"],
             "hypothesis_id": result.get("hypothesis_id")},
            seed=0, note="H12 continuous discovery cycle")
        run_store.finish_run(run, {
            "promoted": result["promoted"],
            "validated_on_independent": result["validated_on_independent"],
            "decision": result.get("decision"),
            "cycle_path": str(cycle_path.relative_to(ROOT)),
        })
        stored = {"cycle_path": str(cycle_path.relative_to(ROOT)),
                  "run_id": run.run_id}
    if args.json:
        print(json.dumps({**result, "stored": stored}, indent=1))
    else:
        print(render(result))
        if stored:
            print(f"\nstored cycle: {stored['cycle_path']}")
            print(f"stored run:   {stored['run_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
