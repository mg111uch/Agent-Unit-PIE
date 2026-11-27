"""H26 calibration, identifiability and the regenerated headline.

    conda run -n myenv python scripts/sim/engine/h26_calibration.py
    conda run -n myenv python scripts/sim/engine/h26_calibration.py --no-write

Writes `data/reports/h26_{targets,calibration,headline}.json`, the calibrated
ensemble `ext/calibration/posterior.json`, and the `status` column in
`ext/params/registry.json`. No engine default is changed, so both baseline pins
still reproduce.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import pins, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.calibration import (  # noqa: E402
    ensemble, history_matching, identifiability, targets)
from modules.simulators.popula_dyn.ext.gates import ledger  # noqa: E402

REPORTS = ROOT / "data" / "reports"
GAPS = REPORTS / "model_gaps.json"
POSTERIOR = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
             / "ext" / "calibration" / "posterior.json")


def _gaps(hm: dict, ident: dict, gated: dict, target_doc: dict) -> list:
    misfit = hm["structural_misfit"]
    return [
        model_gaps.entry(
            "h26_structural_misfit", "calibration",
            "no draw in the widened prior matches the four training targets "
            "jointly; the ensemble is the least-implausible decile",
            {"mode": hm["mode"], "misfit": misfit,
             "used_targets": hm["used_targets"],
             "screen": hm["screen"], "abc": hm["abc"]},
            status="open", source="H26 task 3",
            action=("change the production structure or add a mechanism that "
                    "can move population growth and investment share; do not "
                    "widen priors until the targets pass")),
        model_gaps.entry(
            "h26_unidentified", "calibration",
            "0 of the sampled parameters are identified at the stated "
            "shrinkage/sensitivity thresholds; 64 are weakly identified and "
            "57 unidentified",
            {"counts": ident["counts"], "active": ident["active_count"],
             "frozen": ident["frozen_count"], "budget": ident["budget"],
             "emulator_cv": hm["emulator"]["cv"]},
            status="open", source="H26 task 4",
            action="more free targets are needed before the budget can be met "
                   "with identified parameters"),
        model_gaps.entry(
            "h26_ensemble_gates", "gates",
            "the calibrated ensemble median scores 1/10 against the baseline "
            "3/10; fitting growth and capital-output costs G4/G7/G9",
            {"median_stamp": gated.get("median_draw_stamp"),
             "pass_share": gated["pass_share"]},
            status="open", source="H26 task 5",
            action="treat the calibrated set as a trade-off study, not a "
                   "replacement baseline"),
        model_gaps.entry(
            "h26_no_free_slice", "calibration",
            "energy intensity, material intensity and factor shares have no "
            "free data slice, so they are absent targets rather than "
            "approximate ones",
            {"blocked": target_doc["blocked"]}, status="blocked",
            source="H26 task 2",
            action="fetch an earlier or independent series before adding them"),
    ]


def _write(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1, default=float) + "\n")


def _stamp() -> dict:
    path = REPORTS / "gates.json"
    if not path.is_file():
        return pins.gate_stamp()
    doc = json.loads(path.read_text())
    return doc.get("stamp") or pins.gate_stamp()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--budget", type=int, default=identifiability.BUDGET)
    ap.add_argument("--screen", type=int, default=history_matching.SCREEN_N)
    ap.add_argument("--abc", type=int, default=history_matching.ABC_N)
    ap.add_argument("--draws", type=int, default=ensemble.DRAWS)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    target_doc = targets.targets()
    print("instances:", len(target_doc["instances"]),
          "targets:", [k for k, v in target_doc["summary"].items()
                       if v.get("median")])
    print("blocked:", [b["target"] for b in target_doc["blocked"]])

    hm = history_matching.run(target_doc, screen_n=args.screen,
                              abc_n=args.abc)
    print("emulator cv r2:", hm["emulator"]["cv"]["r2"],
          "trusted:", hm["emulator"]["trusted_for_abc"])
    print("mode:", hm["mode"], "structural misfit:",
          [r["target"] for r in hm["structural_misfit"]])
    print("screen kept:", hm["screen"]["non_implausible"],
          "abc accepted:", hm["abc"]["accepted"],
          "posterior:", hm["posterior"]["n"])

    ident = identifiability.report(hm, budget=args.budget)
    print("active:", ident["active_count"], "<= budget", ident["budget"],
          "| classes:", ident["counts"])
    if not args.no_write:
        stats = identifiability.apply(ident)
        print("registry status:", stats)

    posterior = identifiability.posterior_document(ident, hm)
    baseline_stamp = _stamp()
    gated = ensemble.gate_ensemble(hm, draws=args.draws)
    stamp = gated.get("median_draw_stamp") or baseline_stamp
    print("ensemble stamp:", stamp)
    print("baseline stamp:", baseline_stamp)
    print("pass share:", gated["pass_share"])

    headline = ensemble.headline(ident, posterior, stamp=stamp)
    headline["baseline_gate_stamp"] = baseline_stamp
    for name, row in headline["configurations"].items():
        print(f"  {name:22s} 100x={row['reach_100x']:.1%} "
              f"1000x={row['reach_1000x']:.1%} "
              f"dual1000={row['dual_pass_1000x']:.1%} "
              f"median={row['median_multiple']}")
    required = ensemble.required_vs_observed(ident, posterior, stamp)

    if not args.no_write:
        _write(REPORTS / "h26_targets.json", target_doc)
        _write(REPORTS / "h26_calibration.json",
               {**hm, "identifiability": ident, "gate_ensemble": gated})
        _write(REPORTS / "h26_headline.json", headline)
        _write(REPORTS / "h26_required_vs_observed.json", required)
        _write(POSTERIOR, posterior)
        gate_path = REPORTS / "gates.json"
        if gate_path.is_file():
            rows = json.loads(gate_path.read_text()).get("rows") or []
            ledger.write(ledger.build(rows),
                         REPORTS / "data_use_ledger.json")
            gaps = model_gaps.write(_gaps(hm, ident, gated, target_doc), GAPS,
                                    derived=("h26_",))
            print("model gaps:", gaps["count"], gaps["status_counts"])
        print("written:", REPORTS.relative_to(ROOT),
              "and", POSTERIOR.relative_to(ROOT))
    if args.json:
        print(json.dumps({"headline": headline, "identifiability": ident},
                         indent=1, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
