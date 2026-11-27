"""H32: run the admission protocol once on `core_v2`, then the scenario layer.

    conda run -n myenv python scripts/sim/engine/h32_extensions.py
    conda run -n myenv python scripts/sim/engine/h32_extensions.py --no-write

Decisions are fixed by `system_devpt_reports/sim_twn/h32_protocol.md`:
held-out improvement >= 10%, <= 4 new active parameters and <= 30 total, no
passing gate regresses, own pin and engine-changes entry. Candidates run once
in the fixed order; results are never re-tested in a different order to pass.
"""
from __future__ import annotations

import argparse
import json
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import (packs, pins, registry)  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    model_gaps, must_be_true, regimes, sensitivity)
from modules.simulators.popula_dyn.ext.calibration import targets  # noqa: E402
from modules.simulators.popula_dyn.ext.core_v2 import (  # noqa: E402
    calibration, extensions, frontier, model)
from modules.simulators.popula_dyn.ext.gates import ledger, run_all  # noqa: E402

REPORTS = ROOT / "data" / "reports"
DOCS = ROOT / "docs"
BASELINE = 0.3839  # h31_core_v2.json fit.held_out.median_abs_log mean
FIT_MARGIN = 0.10
WORSE_MARGIN = 0.05
ACTIVE_BUDGET = 30

# Fixed before any candidate was run. Values are registry midpoints or the
# documented H25/H15 prior; none was chosen after seeing a fit result.
FIXED = {
    "energy": {},
    "materials": {},
    "learning": {},
    "satiation": {
        "engel_saturation": float(np.mean(registry.entry("engel_saturation")["range"])),
        "engel_income_scale": float(np.mean(registry.entry("engel_income_scale")["range"])),
    },
    "shocks": {"mode": "draw", "seed": 17, "regime": "recession"},
    "governance": {"weight": 0.25},
    "adoption": {"adoption": 0.5, "adoption_output_gain": 0.25},
}


def _write(name: str, doc: dict, no_write: bool) -> None:
    path = REPORTS / name
    if not no_write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"[h32] {path.relative_to(ROOT)}: {len(json.dumps(doc))} bytes"
          + (" (dry run)" if no_write else ""))


def _draws() -> dict:
    doc = json.loads((REPORTS / "h31_core_v2.json").read_text())
    return {k: np.asarray(v, float) for k, v in
            doc["posterior"]["samples"].items()}


def _held_out_score(extension: str | None, draws: dict) -> dict:
    codes = calibration.held_out()
    rows = targets.observed(rows=targets.instances(per_group=10 ** 6))
    obs = {"instances": rows["instances"], "summary": rows["summary"]}
    median = {k: np.full(1, float(np.median(v))) for k, v in draws.items()}
    original = model.build_config

    if extension:
        def patched(*args, **kwargs):
            cfg = original(*args, **kwargs)
            return extensions.config_with(cfg, extension, **FIXED[extension])
        model.build_config = patched
    try:
        res = calibration.discrepancy(median, codes, obs)
    finally:
        model.build_config = original
    errors = {k: float(np.median(v)) for k, v in
              res["median_abs_log"].items()}
    score = float(np.mean(list(errors.values())))
    return {"score": score, "by_target": errors,
            "countries": res["n_countries"]}


@contextmanager
def _gate_config(extension: str | None):
    """Select core_v2 (and one adapter) at every packs.build call site."""
    original = packs.build
    values = json.loads((REPORTS / "h31_core_v2.json").read_text())[
        "posterior"]["median"]

    def patched(name="urban", adoption=0.0, *, defaults="sourced"):
        cfg, overrides = original(name, adoption, defaults=defaults)
        if defaults == "legacy":
            return cfg, overrides
        cfg = model.attach_start(cfg, "IND", 1970)
        cfg["core"] = "core_v2"
        cfg["core_v2_params"] = dict(values)
        if extension:
            cfg = extensions.config_with(cfg, extension, **FIXED[extension])
        return cfg, overrides

    packs.build = patched
    try:
        yield
    finally:
        packs.build = original


def _gate_effect(extension: str | None) -> dict:
    with _gate_config(extension):
        ctl = run_all()
    passed = sorted(r["name"] for r in ctl["rows"]
                    if r["status"] == "pass")
    return {"passed": passed,
            "stamp": ctl["stamp"].get("gates_passed_valid"),
            "controls_invalid": (ctl.get("controls") or {}).get("invalid", [])}


def _pin_value(extension: str) -> float:
    values = json.loads((REPORTS / "h31_core_v2.json").read_text())[
        "posterior"]["median"]
    return round(float(pins.compute({
        "core": "core_v2", "region": "IND", "start_year": 1970,
        "pack": "urban", "defaults": "sourced", "horizon": 50,
        "core_v2_params": values,
        "extensions": {extension: FIXED[extension]}})), 4)


def _admission(draws: dict) -> dict:
    base_fit = _held_out_score(None, draws)
    base_gates = _gate_effect(None)
    base_active = len(registry.active_parameters())
    rows = []
    admitted = []
    for name in extensions.ORDER:
        fit = _held_out_score(name, draws)
        delta = (base_fit["score"] - fit["score"]) / base_fit["score"]
        step = 1 if name in ("energy", "materials") else 0
        active = base_active + step
        gates = _gate_effect(name)
        regress = sorted(set(base_gates["passed"]) - set(gates["passed"]))
        reasons = []
        if delta < FIT_MARGIN:
            reasons.append(f"held_out_delta {delta:.4f} < 0.10")
        if any(fit["by_target"][k] > base_fit["by_target"][k]
               * (1 + WORSE_MARGIN) for k in fit["by_target"]):
            reasons.append("a target worsened by more than 5%")
        if step > 4 or active > ACTIVE_BUDGET:
            reasons.append("active-parameter budget exceeded")
        if regress:
            reasons.append(f"gates regressed: {regress}")
        decision = "admitted" if not reasons else "rejected"
        row = {"id": name, "order": len(rows) + 1, "decision": decision,
               "source": extensions.SPECS[name]["source"],
               "base_score": round(base_fit["score"], 4),
               "score": round(fit["score"], 4),
               "held_out_delta": round(delta, 4),
               "by_target": fit["by_target"], "n_held_out": fit["countries"],
               "parameters_added": step, "active_total": active,
               "gates_before": base_gates, "gates_after": gates,
               "reasons": reasons}
        if decision == "admitted":
            admitted.append(name)
            row["pin"] = {"id": f"h32_{name}",
                          "value": _pin_value(name)}
        rows.append(row)
        print(f"[h32] {name}: {decision} delta={delta:.4f} reasons={reasons}")
    return {"version": "h32-v1", "label": "MECHANISTIC_SCENARIO",
            "protocol": "system_devpt_reports/sim_twn/h32_protocol.md",
            "baseline_score": round(base_fit["score"], 4),
            "baseline_gates": base_gates, "admitted": admitted,
            "candidates": rows}


def _scenario_layer() -> dict:
    cfg = model.build_config("IND", 1970, horizon=50, scenarios=1)
    zero = model.run(cfg)
    noop = model.run(extensions.config_with(cfg, "adoption", adoption=0.0))
    half = model.run(extensions.config_with(
        cfg, "adoption", **FIXED["adoption"]))
    same = bool(np.array_equal(zero["output_trajectory"],
                               noop["output_trajectory"]))
    return {"label": "MECHANISTIC_SCENARIO", "source": extensions.SPECS["adoption"]["source"],
            "adoption": FIXED["adoption"]["adoption"],
            "baseline_multiple": round(float(zero["final_multiple"][0]), 4),
            "scenario_multiple": round(float(half["final_multiple"][0]), 4),
            "adoption_zero_equals_baseline": same,
            "observed_comparator": extensions.SPECS["adoption"]["observed_comparator"],
            "note": "no fit claim; the equality guard runs in the fast test"}


def _admitted_analysis(admitted: list, draws: dict, gate: dict) -> dict:
    cfg = model.build_config("IND", 1970, horizon=50, scenarios=16)
    for name in admitted:
        cfg = extensions.config_with(cfg, name, **FIXED[name])
    sample = {k: np.asarray(v, float)[:16] for k, v in draws.items()}
    records = []
    for i in range(16):
        params = {k: float(v[i]) for k, v in sample.items()}
        out = model.run(cfg, params)
        effects = out.get("extension_effects") or {}
        flags = [k for k, e in effects.items()
                 if e.get("binding_years", 0) > 0]
        world = 1.0 + float(out["final_multiple"][0]) * 89903 / 161701949
        records.append({
            "params": params,
            "final_multiple": float(out["final_multiple"][0]),
            "dual_pass_100x": bool(out["dual_pass_100x"]),
            "dual_pass_1000x": bool(out["dual_pass_1000x"]),
            "implausible_growth": bool(np.any(out["implausible_growth"])),
            "world_share_plausible": world <= 1.0,
            "binder_sequence": flags or ["none"]})
    from modules.simulators.popula_dyn.ext.core_v2 import params as cparams
    sobol = sensitivity.saltelli_indices(
        lambda p: model.run(cfg, p)["final_multiple"],
        cparams.ranges(), n_base=16, seed=7)
    return {"n": len(records),
            "reachability": must_be_true.analyse(records),
            "sobol": sobol,
            "regimes": regimes.analyse(records, k=2, min_leaf=2),
            "flags": {"implausible_growth": "measured, never clipped",
                      "world_share": "H31 flag on 1970 world GDP"}}


def _registry_update(protocol: dict, scenario: dict) -> dict:
    path = registry.REGISTRY_PATH
    doc = registry.load(path)
    doc["h32_extensions"] = {
        "version": "h32-v1",
        "status": {r["id"]: r["decision"] for r in protocol["candidates"]},
        "scenario": {scenario["source"]: "scenario"},
        "parameters": {
            name: {"status": "scenario", "source": "unsourced",
                   "observed_comparator": None,
                   "note": "no fetched comparator; no fit claim"}
            for name in ("engel_saturation", "engel_income_scale",
                         "governance_coordination_weight", "adoption",
                         "adoption_output_gain")},
        "unsourced_ledger": extensions.SPECS,
    }
    path.write_text(json.dumps(doc, indent=1) + "\n")
    return doc["h32_extensions"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--reuse", action="store_true",
                    help="reuse a completed h32_extensions.json instead of "
                         "re-running the one-shot protocol")
    args = ap.parse_args(argv)

    from modules.simulators.popula_dyn.ext.shocks import library
    FIXED["shocks"]["calibration"] = library.report()["calibration"]["recession"]

    # Behaviour-preserving memoisation: gates and fit repeatedly re-read the
    # same anchored start rows. Cached values are identical to a fresh read.
    from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
    model.start_states = lru_cache(maxsize=512)(model.start_states)
    ga.panel = lru_cache(maxsize=1)(ga.panel)

    draws = _draws()
    if args.reuse and (REPORTS / "h32_extensions.json").is_file():
        protocol = json.loads((REPORTS / "h32_extensions.json").read_text())
        print("[h32] reusing the completed one-shot protocol report")
    else:
        protocol = _admission(draws)
        _write("h32_extensions.json", protocol, args.no_write)
    scenario = _scenario_layer()
    gate = {"version": "h32-v1", "core": "core_v2",
            "admitted": protocol["admitted"],
            "baseline": protocol["baseline_gates"],
            "gates": [c["gates_after"] for c in protocol["candidates"]],
            "reruns": len(protocol["candidates"]),
            "note": "one rerun per candidate; never iterated to pass"}
    analysed = _admitted_analysis(protocol["admitted"], draws, gate)
    cfg = model.build_config("IND", 1970, horizon=50, scenarios=16)
    for name in protocol["admitted"]:
        cfg = extensions.config_with(cfg, name, **FIXED[name])
    # The frontier is regenerated on the admitted set by re-running the same
    # builder with the patched config (below), never by editing the report.
    original = model.build_config
    def patched(*a, **k):
        built = original(*a, **k)
        for name in protocol["admitted"]:
            built = extensions.config_with(built, name, **FIXED[name])
        return built
    model.build_config = patched
    try:
        front = frontier.build(
            {k: v[:16] for k, v in draws.items()},
            stamp={"gates_passed_valid": gate["baseline"]["stamp"],
                   "gates_passed": gate["baseline"]["stamp"],
                   "version": "h32-v1"})
    finally:
        model.build_config = original
    if not args.no_write:
        (DOCS / "feasibility_frontier.md").write_text(frontier.render(front))

    _write("h32_extensions.json", protocol, args.no_write)
    _write("h32_gates.json", gate, args.no_write)
    _write("h32_scenario.json", scenario, args.no_write)
    _write("h32_analysis.json", analysed, args.no_write)
    _write("h32_frontier.json", front, args.no_write)
    if not args.no_write:
        reg = _registry_update(protocol, scenario)
        rows = [model_gaps.entry(
            f"h32_rejected_{r['id']}", "extension",
            f"candidate {r['id']} did not meet the fixed admission margin",
            {"held_out_delta": r["held_out_delta"],
             "reasons": r["reasons"]}, status="documented",
            source="H32 task 1") for r in protocol["candidates"]
            if r["decision"] == "rejected"]
        out = model_gaps.write(rows, REPORTS / "model_gaps.json",
                               derived=("h32_",))
        print("model gaps:", out["count"], out["status_counts"])
        print("registry:", reg["status"])
    print(f"[h32] admitted={protocol['admitted']} "
          f"scenario_adoption={scenario['adoption']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
