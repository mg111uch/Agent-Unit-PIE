"""H31: calibrate `core_v2`, run its gates once, pin it, write the frontier.

    conda run -n myenv python scripts/sim/engine/h31_core_v2.py
    conda run -n myenv python scripts/sim/engine/h31_core_v2.py --no-write

The old engine is untouched: `extended_v1` keeps its pins and stamp. One gated
rerun is allowed; no parameter is iterated to make a gate pass.
"""
from __future__ import annotations

import argparse
import json
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import (packs, pins)  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.calibration import targets  # noqa: E402
from modules.simulators.popula_dyn.ext.core_v2 import (  # noqa: E402
    calibration, frontier, model, params)
from modules.simulators.popula_dyn.ext.gates import run_all  # noqa: E402

REPORTS = ROOT / "data" / "reports"
DOCS = ROOT / "docs"


def _write(name: str, doc: dict, no_write: bool, *, path: Path | None = None
           ) -> None:
    target = path or (REPORTS / name)
    if not no_write:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h31] {target.relative_to(ROOT)}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def _load(name: str) -> dict:
    path = REPORTS / name
    return json.loads(path.read_text()) if path.is_file() else {}


@contextmanager
def core_v2_build(values: dict, region: str = "IND", year: int = 1970):
    """Select core_v2 at every packs.build call site for one gated rerun."""
    original = packs.build

    def patched(name="urban", adoption=0.0, *, defaults="sourced"):
        cfg, overrides = original(name, adoption, defaults=defaults)
        if defaults == "legacy":
            return cfg, overrides
        cfg = model.attach_start(cfg, region, year)
        cfg["core"] = "core_v2"
        cfg["core_v2_params"] = dict(values)
        return cfg, overrides

    packs.build = patched
    try:
        yield
    finally:
        packs.build = original


def fit(draws: dict, codes: list[str]) -> dict:
    """One posterior-median pass over train and held-out countries."""
    all_rows = targets.instances(per_group=10 ** 6)
    obs = targets.observed(rows=all_rows)
    rows = obs["instances"]
    median = {k: np.full(1, float(np.median(v))) for k, v in draws.items()}
    usable = [c for c in codes if c in rows]
    res = calibration.discrepancy(median, usable, {"instances": rows,
                                                   "summary": obs["summary"]})
    return {"countries": res["countries"],
            "median_abs_log": {k: round(float(np.median(v)), 4)
                               for k, v in res["median_abs_log"].items()},
            "worst": round(float(np.median(res["worst"])), 4)}


def gate_report(values: dict, *, no_write: bool = False) -> dict:
    from modules.simulators.popula_dyn.ext.gates import ledger
    with core_v2_build(values):
        ctl = run_all()
    if not no_write:
        ledger.write(ledger.build(ctl["rows"]),
                     REPORTS / "data_use_ledger.json")
    old = (_load("gates.json").get("stamp") or {})
    return {"version": "h31-v1", "label": "MECHANISTIC_SCENARIO",
            "core": "core_v2",
            "core_v2_stamp": ctl["stamp"],
            "extended_v1_stamp": {k: old.get(k) for k in
                                  ("gates_passed", "gates_passed_valid",
                                   "passed", "failed", "unavailable")},
            "rows": [{"name": r["name"], "status": r["status"],
                      "metric": r["metric"], "detail": r["detail"]}
                     for r in ctl["rows"]],
            "controls_invalid": (ctl.get("controls") or {}).get("invalid", []),
            "reruns": 1,
            "note": "one rerun only; parameters are never iterated to pass a gate"}


def gaps(doc: dict, gate: dict, front: dict) -> list:
    rows = []
    counts = doc["identifiability"]["counts"]
    if counts["identified"] + counts["weakly identified"] < 8:
        rows.append(model_gaps.entry(
            "h31_identification", "calibration",
            "fewer than eight of nine core_v2 parameters are identified or "
            "weakly identified; catch-up absorption and capital depreciation "
            "lack an informative free observed series",
            {"counts": counts,
             "unidentified": sorted(n for n, r in
                                    doc["identifiability"]["rows"].items()
                                    if r["class"] == "unidentified")}, status="open",
            source="H31 task 3",
            action="obtain an observed human-capital/factor-share series "
                   "with a free year window"))
    failed = [r["name"] for r in gate["rows"] if r["status"] == "fail"]
    if failed:
        rows.append(model_gaps.entry(
            "h31_gate_misfit", "gates",
            f"core_v2 gates failed on the single allowed rerun: {failed}",
            {"stamp": gate["core_v2_stamp"]}, status="open",
            source="H31 task 4",
            action="record as structural misfit; do not tune to pass"))
    if any(not r["world_share"]["plausible"] for r in front["rows"]):
        rows.append(model_gaps.entry(
            "h31_world_share", "scenario",
            "the required target output exceeds the observed world GDP of "
            "the start year; the frontier is a scenario, not a forecast",
            {"rows": front["rows"]}, status="documented", source="H31 task 6",
            action="do not quote the frontier as a predicted path"))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--screen", type=int, default=calibration.SCREEN_N)
    ap.add_argument("--abc", type=int, default=calibration.ABC_N)
    ap.add_argument("--seed", type=int, default=calibration.SEED)
    ap.add_argument("--gaps", action="store_true")
    args = ap.parse_args(argv)

    doc = calibration.run(screen_n=args.screen, abc_n=args.abc, seed=args.seed)
    values = doc["posterior"]["median"]
    draws = {k: np.asarray(v, float) for k, v in
             doc["posterior"]["samples"].items()}
    doc["fit"] = {"training": fit(draws, doc["training_countries"]),
                  "held_out": fit(draws, calibration.held_out())}
    doc["manifest"] = params.manifest()
    _write("h31_core_v2.json", doc, args.no_write)

    gate = gate_report(values, no_write=args.no_write)
    _write("h31_gates.json", gate, args.no_write)
    front = frontier.build(draws, stamp=gate["core_v2_stamp"])
    _write("h31_frontier.json", front, args.no_write)
    if not args.no_write:
        (DOCS / "feasibility_frontier.md").write_text(frontier.render(front))

    if not args.no_write:
        row = {"id": "core_v2_h31", "status": "pinned", "core": "core_v2",
               "region": "IND", "start_year": 1970, "pack": "urban",
               "defaults": "sourced", "horizon": 50,
               "value": round(pins.compute({
                   "core": "core_v2", "region": "IND", "start_year": 1970,
                   "horizon": 50, "core_v2_params": values}), 4),
               "tolerance": 0.0005, "since": "2026-11-25",
               "stamp": gate["core_v2_stamp"].get("gates_passed_valid"),
               "core_v2_params": values,
               "note": "H31 core_v2 posterior-median 50-year multiple; "
                       "MECHANISTIC_SCENARIO, not a forecast"}
        path = pins.PINS_PATH
        pins_doc = json.loads(path.read_text())
        pins_doc["pins"] = [r for r in pins_doc["pins"]
                            if r["id"] != row["id"]] + [row]
        path.write_text(json.dumps(pins_doc, indent=2) + "\n")

    if args.gaps and not args.no_write:
        out = model_gaps.write(gaps(doc, gate, front),
                               REPORTS / "model_gaps.json", derived=("h31_",))
        print("model gaps:", out["count"], out["status_counts"])

    ident = doc["identifiability"]["counts"]
    print(f"[h31] identified {ident['identified']}, weakly "
          f"{ident['weakly identified']}; core stamp "
          f"{gate['core_v2_stamp'].get('gates_passed_valid')} vs extended "
          f"{gate['extended_v1_stamp'].get('gates_passed_valid')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
