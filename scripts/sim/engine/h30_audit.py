"""H30 result audit: findings, gate controls, corrected stamp, governor metrics.

    conda run -n myenv python scripts/sim/engine/h30_audit.py
    conda run -n myenv python scripts/sim/engine/h30_audit.py --no-write

Writes `data/reports/h30_{audit,controls,governor_metrics}.json`. It never
tunes a parameter; findings stay open gaps and invalid numbers are superseded.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import audit_h30, model_gaps  # noqa
from modules.simulators.popula_dyn.ext.gates import controls  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import metrics  # noqa: E402

REPORTS = ROOT / "data" / "reports"


def _write(name: str, doc: dict, no_write: bool) -> None:
    if not no_write:
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / name).write_text(
            json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h30] {name}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def _load(name: str) -> dict:
    path = REPORTS / name
    return json.loads(path.read_text()) if path.is_file() else {}


def control_report() -> dict:
    gates = _load("gates.json")
    rows = gates.get("rows") or []
    ctl = controls.check({r["name"]: r for r in rows})
    ctl["stamp_before"] = (gates.get("stamp") or {}).get("gates_passed")
    ctl["controlled_stamp"] = controls.stamp(rows, ctl)
    ctl["raw_stamp"] = (gates.get("stamp") or {})
    return ctl


def governor_report() -> dict:
    docs = []
    for name in ("h29_governors.json", "h25_shocks.json"):
        doc = _load(name)
        gov = doc.get("governors") or {}
        if gov.get("governors"):
            docs.append(gov)
    if not docs:
        return {"status": "unavailable",
                "reason": "no governor comparison report on file"}
    return metrics.report(docs)


def gaps(doc: dict, ctl: dict) -> list:
    leak = doc["leakage"]
    return [
        model_gaps.entry(
            "h30_calibration_leak", "audit",
            "Delhi calibration held-out cutoffs entered their own start "
            "state and anchor; 2012-2025 rows are derived projections, not "
            "independent observations",
            {"leakage": leak}, status="documented", source="H30 task 1",
            action="mark the 0.01-0.02% held-out errors superseded; use the "
                   "leak-free error in all later reports"),
        model_gaps.entry(
            "h30_city_wiring", "audit",
            "Delhi and Kanpur received the same pack and calibrated medians; "
            "Kanpur's mapped twin fields were never applied and its output "
            "multiple is city-invariant",
            {"paths": doc["paths"]}, status="open", source="H30 task 2",
            action="fix start-state wiring inside ext/ before H33; do not "
                   "average the two city runs"),
        model_gaps.entry(
            "h30_no_effect", "audit",
            f"{doc['knobs']['n_no_effect']} of 30 active parameters have zero "
            "effect on the 50-year output multiple in the urban pack",
            {"no_effect": doc["knobs"]["no_effect"]}, status="open",
            source="H30 task 3",
            action="fix wiring where a parameter is consumed but has no path, "
                   "or document it as reporting-only"),
        model_gaps.entry(
            "h30_dependency_estimand", "audit",
            "engine dependency ratio (~0.95) and the WPP-derived proxy (p90 "
            "0.245) are different estimands; both are reported, not compared",
            {"dependency": doc["dependency"]}, status="documented",
            source="H30 task 4",
            action="do not tune dependency_max to the engine value; obtain "
                   "an observed age/sex table before claiming alignment"),
        model_gaps.entry(
            "h30_gate_controls", "gates",
            "gate controls now run on every gate; "
            f"invalid: {ctl['controlled_stamp']['invalid_gates']}",
            {"controls": ctl["gates"]}, status="documented",
            source="H30 task 5",
            action="exclude invalid gates from the controlled stamp"),
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--gaps", action="store_true")
    ap.add_argument("--skip-knobs", action="store_true")
    args = ap.parse_args(argv)

    doc = audit_h30.build()
    if args.skip_knobs:
        doc["knobs"] = {"status": "skipped", "rows": [],
                        "no_effect": [], "n_no_effect": 0}
    _write("h30_audit.json", doc, args.no_write)
    ctl = control_report()
    _write("h30_controls.json", ctl, args.no_write)
    gov = governor_report()
    _write("h30_governor_metrics.json", gov, args.no_write)
    if args.gaps and not args.no_write:
        model_gaps.write(gaps(doc, ctl), REPORTS / "model_gaps.json")
    print(f"[h30] controlled stamp {ctl['controlled_stamp']['gates_passed_valid']}; "
          f"invalid {ctl['controlled_stamp']['invalid_gates']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
