"""H88 reconciliation replays (pre-registered in H88_preregistration.md).

Runs EXISTING analyses only (scenarios.run_sweep + must_be_true.analyse)
over config variants A-F + sensitivity S on the current engine. No engine,
parameter-registry, or model_city.json edits: variants are in-memory run
inputs, each recorded with a config hash. Output:
data/reports/h88_reconciliation.json (deterministic).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from modules.simulators.popula_dyn.ext import scenarios  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import must_be_true, sourcing  # noqa: E402

OUT = ROOT / "data/reports/h88_reconciliation.json"
ARCHIVED = ROOT / "data/runs/20261111T121059Z-f7aa2e/config.json"
CURRENT = ROOT / "codebase/modules/simulators/popula_dyn/ext/params/model_city.json"
H18 = ROOT / "data/reports/h18_sourcing.json"


def cfg_hash(cfg) -> str:
    blob = json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def energy_pc_growth(results) -> dict:
    e = np.asarray(results["energy_demand_trajectory"], dtype=float)
    p = np.asarray(results["population_trajectory"], dtype=float)
    years = float(results.get("horizon_years") or 50)
    with np.errstate(divide="ignore", invalid="ignore"):
        epc = e / np.where(p > 0, p, np.nan)
        g = (epc[:, -1] / epc[:, 0]) ** (1.0 / years) - 1.0
    g = g[np.isfinite(g)]

    def stats(v):
        return None if len(v) == 0 else {
            "n": int(len(v)), "min": round(float(v.min()), 6),
            "median": round(float(np.median(v)), 6),
            "p90": round(float(np.quantile(v, 0.9)), 6)}
    out = {"all": stats(g)}
    for t in (100, 1000):
        mask = np.asarray(results[f"dual_pass_{t}x"], dtype=bool)
        gg = (epc[:, -1] / epc[:, 0]) ** (1.0 / years) - 1.0
        out[f"dual{t}"] = stats(gg[mask & np.isfinite(gg)])
    return out


def run_variant(name, cfg, *, n, seed):
    c = copy.deepcopy(cfg)
    c["sampling"] = {"n": int(n), "method": "sobol", "seed": int(seed)}
    results = scenarios.run_sweep(c, n=n, method="sobol", seed=seed)
    records = scenarios.scenario_records(results)
    cond = must_be_true.analyse(records, targets=(100, 1000))
    summ = scenarios.summary(results)
    row = {
        "variant": name, "n": int(n), "seed": int(seed),
        "config_sha256_16": cfg_hash(c),
        "ranges_sampled": sorted((c.get("ranges") or {}).keys()),
        "share_reach_100x": round(float(summ["share_reach_100x"]), 4),
        "share_reach_1000x": round(float(summ["share_reach_1000x"]), 4),
        "dual_pass_100x_n": int(round(summ["share_dual_pass_100x"] * n)),
        "dual_pass_1000x_n": int(round(summ["share_dual_pass_1000x"] * n)),
        "median_multiple": round(float(np.median(results["final_multiple"])), 4),
        "max_multiple": round(float(np.max(results["final_multiple"])), 4),
        "share_sustainable": round(float(summ["share_sustainable"]), 4),
        "conditions": {t: r.get("conditions") for t, r in cond["targets"].items()},
        "energy_pc_growth": energy_pc_growth(results),
    }
    return row


def build_configs() -> dict:
    archived = json.loads(ARCHIVED.read_text())["config"]
    current = json.loads(CURRENT.read_text())
    h18 = json.loads(H18.read_text())
    att = h18["attainability"]
    wide = sourcing.widened_config(current)
    sourced = {k: v[0] for k, v in att["hybrid_changes"].items()}
    hybrid = sourcing.hybrid_ranges(wide["ranges"], sourced)
    cur_hybrid = copy.deepcopy(wide)
    cur_hybrid["ranges"] = hybrid
    return {
        "A_archived_s7": (archived, 512, 7),
        "B_current_s7": (current, 512, 7),
        "C_current_s0": (current, 512, 0),
        "D_archived_s0": (archived, 512, 0),
        "E_widened_s7": (wide, 512, 7),
        "F_hybrid_s7": (cur_hybrid, 512, 7),
    }, {"archived": archived, "current": current, "wide": wide, "hybrid": cur_hybrid}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="recompute and compare byte-identical")
    a = ap.parse_args()
    jobs, cfgs = build_configs()
    rows = [run_variant(name, cfg, n=n, seed=seed) for name, (cfg, n, seed) in jobs.items()]
    best = max(rows, key=lambda r: (r["dual_pass_1000x_n"], r["dual_pass_100x_n"]))["variant"]
    base_name = {"A_archived_s7": "archived", "B_current_s7": "current",
                 "C_current_s0": "current", "D_archived_s0": "archived",
                 "E_widened_s7": "wide", "F_hybrid_s7": "hybrid"}[best]
    sens = []
    for seed in (0, 1, 2):
        sens.append(run_variant(f"S_{best}_s{seed}", cfgs[base_name], n=512, seed=seed))
    sens.append(run_variant(f"S_{best}_n2048_s0", cfgs[base_name], n=2048, seed=0))
    doc = {"handout": "H88", "preregistration": "system_devpt_reports/sim_twn/H88_preregistration.md",
           "variants": rows, "sensitivity_on": best, "sensitivity": sens}
    blob = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if a.check:
        ok = OUT.exists() and OUT.read_text() == blob
        print("h88_reconciliation --check:", "OK" if ok else "DRIFT")
        return 0 if ok else 1
    OUT.write_text(blob)
    for r in rows + sens:
        print(f"{r['variant']:24} dual100={r['dual_pass_100x_n']:4} "
              f"dual1000={r['dual_pass_1000x_n']:3} reach100={r['share_reach_100x']:.3f} "
              f"med={r['median_multiple']:.2f}")
    print(f"-> {OUT} (sensitivity on {best})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
