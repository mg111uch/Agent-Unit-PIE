"""H33: city/world closure on core_v2, final report and one stored run.

    conda run -n myenv python scripts/sim/engine/h33_final.py
    conda run -n myenv python scripts/sim/engine/h33_final.py --no-write

Nothing is tuned to pass a criterion. Gate stamps are read from H31/H32;
rejected extensions stay behind their flags.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.governance import entry  # noqa: E402
from modules.simulators.popula_dyn.ext.h33 import (  # noqa: E402
    attribution, city, report, stress, world)

REPORTS = ROOT / "data" / "reports"


def _write(name: str, doc: dict, no_write: bool) -> None:
    path = REPORTS / name
    if not no_write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h33] {path.relative_to(ROOT)}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def _doc(name: str) -> dict:
    path = REPORTS / name
    return json.loads(path.read_text()) if path.is_file() else {}


def entry_criteria(city_doc: dict, stress_doc: dict) -> dict:
    h31 = _doc("h31_gates.json")
    stamp = dict(h31.get("core_v2_stamp") or {})
    stamp["gates_passed"] = stamp.get("gates_passed_valid")
    gates = {"stamp": stamp, "rows": h31.get("rows") or []}
    rows = city_doc.get("held_out") or []
    engine = float(np.mean([r["engine_mape"] for r in rows])) if rows else None
    baseline = float(np.mean([r["baseline_mape"] for r in rows])) if rows else None
    g5 = {"engine_mape": engine, "baseline_mape": baseline,
          "calibrated_mape": engine, "n": sum(r["n"] for r in rows)}
    return entry.check(gates, g5, stress_doc["governor_doc"], root=ROOT / "data")


def _gaps(city_doc: dict, world_doc: dict, stress_doc: dict) -> list:
    rows = []
    transfer = city_doc.get("transfer") or {}
    if transfer.get("status") == "unavailable":
        rows.append(model_gaps.entry(
            "h33_transfer_unavailable", "calibration",
            "Kanpur transfer remains unavailable: one observed population year",
            transfer, status="blocked", source="H33 task 1"))
    rows.append(model_gaps.entry(
        "h33_city_invariant_paths", "scenario",
        "anchored Delhi/Kanpur paths stay city-invariant: the core consumes "
        "only population scale and one twin field after anchoring",
        {k: v["anchored_multiple"] for k, v in
         (world_doc["world_share"]["cities"]).items()},
        status="open", source="H33 task 3",
        action="report the artifact; never average the city paths"))
    if not stress_doc.get("winners"):
        rows.append(model_gaps.entry(
            "h33_governor_no_gain", "governance",
            "no governance weight beats null_with_friction on the 100x dual "
            "under recession shocks",
            {"null": stress_doc["friction_null_holdout_dual"],
             "winners": stress_doc["winners"]}, status="open",
            source="H33 task 4"))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--n", type=int, default=city.N_DRAWS)
    args = ap.parse_args(argv)

    city_doc = city.fit(n=args.n)
    city_doc["transfer"] = city.transfer(city_doc.get("values") or {})
    attribution_doc = attribution.report()
    world_doc = world.report()
    stress_doc = stress.report()
    entry_doc = entry_criteria(city_doc, stress_doc)

    _write("h33_city.json", city_doc, args.no_write)
    _write("h33_attribution.json", attribution_doc, args.no_write)
    _write("h33_world.json", world_doc, args.no_write)
    _write("h33_stress.json", stress_doc, args.no_write)
    _write("h33_entry_criteria.json", entry_doc, args.no_write)

    if not args.no_write:
        out = model_gaps.write(_gaps(city_doc, world_doc, stress_doc),
                               REPORTS / "model_gaps.json", derived=("h33_",))
        print("model gaps:", out["count"], out["status_counts"])
        run = run_store.start_run({
            "core": "core_v2", "model": "h33 final", "region": "IND",
            "start_year": 1970, "horizon_years": 50,
            "core_v2_params": world._posterior(),
            "gate_stamp": (entry_doc["criteria"][0]["observed"].get("stamp")),
            "admitted": _doc("h32_extensions.json").get("admitted") or []},
            seed=city.SEED, note="H33 reproducible core_v2 run")
        outputs = {
            "final_multiple": world_doc["headline_multiple"],
            "city": city_doc.get("held_out"),
            "entry": {"pass_count": entry_doc["pass_count"],
                      "start_allowed": entry_doc["start_allowed"]},
            "label": "MECHANISTIC_SCENARIO"}
        run_store.finish_run(run, outputs)
        print("[h33] stored run", run.run_id)
        path = report.write()
        print(f"[h33] wrote {path.relative_to(ROOT)}")
    print(f"[h33] stamp {entry_doc['criteria'][0]['observed']['stamp']} "
          f"entry {entry_doc['pass_count']}/{entry_doc['total']} "
          f"start_allowed={entry_doc['start_allowed']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
