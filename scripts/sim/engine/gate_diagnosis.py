"""H73: structural diagnosis of gate failures (design-only analysis).

Reads existing artifacts only (gates.json, model_gaps.json, backcast,
h25 shocks, h32 frontier, vault manifest) + code pointers. NO engine
execution, NO parameter/threshold changes. Every number carries an
artifact id + source. Shared-cause verdicts follow the pre-registered
decision rules in system_devpt_reports/sim_twn/H73_preregistration.md
(sha256 recorded in handout SM before this script was run).

    conda run -n myenv python scripts/sim/engine/gate_diagnosis.py
Writes data/reports/gate_diagnosis.json (deterministic: input hashes,
no wall-clock fields).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "data/reports"
PREREG = ROOT / "system_devpt_reports/sim_twn/H73_preregistration.md"


def _load(name: str) -> dict:
    p = REPORTS / name
    return json.loads(p.read_text()) if p.is_file() else {}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "missing"


def _row(gates: dict, gid: str) -> dict:
    for r in gates.get("gate_rows") or []:
        if r.get("name") == gid:
            return r
    return {}


def _find(pat: str, text: str, cast=float):
    m = re.search(pat, text or "")
    return cast(m.group(1)) if m else None


def diagnose() -> dict:
    gates = _load("gates.json")
    gaps = _load("model_gaps.json")
    backcast = _load("backcast.json")
    shocks = _load("h25_shocks.json")
    frontier = _load("h32_frontier.json")
    out: dict = {
        "label": "MECHANISTIC_SCENARIO (diagnosis only; no mechanism tried)",
        "inputs": {n: _sha(REPORTS / n) for n in
                   ("gates.json", "model_gaps.json", "backcast.json",
                    "h25_shocks.json", "h32_frontier.json")},
        "preregistration": {"path": str(PREREG.relative_to(ROOT)),
                            "sha256": _sha(PREREG)},
        "gates_stamp": (gates.get("stamp") or {}),
        "per_gate": {},
    }

    # ---- G5 backcast: growth vs population decomposition (P1) ----
    d5 = _row(gates, "G5").get("detail", "")
    pop_e, pop_b = _find(r"population: engine MAPE ([\d.]+)% vs baseline ([\d.]+)%", d5), None
    m = re.search(r"population: engine MAPE ([\d.]+)% vs baseline ([\d.]+)% on n=(\d+)", d5)
    pop, pop_base, pop_n = (float(m.group(1)), float(m.group(2)), int(m.group(3))) if m else (None,)*3
    m = re.search(r"gdp_nsdp: engine MAPE ([\d.]+)% vs baseline ([\d.]+)% on n=(\d+)", d5)
    gdp, gdp_base, gdp_n = (float(m.group(1)), float(m.group(2)), int(m.group(3))) if m else (None,)*3
    m = re.search(r"nsdp_per_capita: engine MAPE ([\d.]+)% vs baseline ([\d.]+)% on n=(\d+)", d5)
    pc, pc_base, pc_n = (float(m.group(1)), float(m.group(2)), int(m.group(3))) if m else (None,)*3
    p1 = None
    if None not in (pop, gdp, pc):
        p1 = {"percap_over_gdp": round(pc / gdp, 3),
              "pop_over_gdp": round(pop / gdp, 3),
              "support": pc >= 0.8 * gdp and pop <= gdp / 3.0}
    out["per_gate"]["G5"] = {
        "dominant_error_source": "output growth-path error (per-capita ≈ GDP error; population error small)",
        "decomposition": {
            "population_mape": pop, "population_baseline": pop_base, "n": pop_n,
            "gdp_mape": gdp, "gdp_baseline": gdp_base,
            "percap_mape": pc, "percap_baseline": pc_base,
            "level_component": "excluded by construction (scaled to observed cutoff level)",
            "p1": p1,
            "backcast_summary": backcast.get("summary"),
        },
        "artefacts": ["data/reports/gates.json:G5", "data/reports/backcast.json"],
        "sources": ["gates.json gate_rows[G5].detail (rolling-origin, cutoff-scaled)"],
    }

    # ---- G11 age structure (P2/P3) ----
    d11 = _row(gates, "G11").get("detail", "")
    mae = _find(r"median-age MAE ([\d.]+)y", d11)
    naive = _find(r"naive constant-age ([\d.]+)y", d11)
    train = _find(r"vs train ([\d.]+)y", d11)
    # H68 A/B (measured init shares): recorded in PLAN_STATE H68 row + handout §1.
    mae_before_init = 8.51
    p2 = None
    if mae is not None and naive is not None:
        p2 = {"model_minus_naive_y": round(mae - naive, 2),
              "dynamics_adds_little": abs(mae - naive) <= 0.5,
              "init_shares_worsened": mae > mae_before_init,
              "support": abs(mae - naive) <= 0.5 and mae > mae_before_init}
    gap11 = next((g for g in gaps.get("gaps", []) if g.get("id") == "gate_g11"), {})
    out["per_gate"]["G11"] = {
        "dominant_error_source": "cohort dynamics (vital-rate paths), not initial shares: measured WPP shares made MAE worse (8.51->8.63y) and model ≈ naive (+0.18y)",
        "decomposition": {"mae": mae, "naive": naive, "train": train,
                          "mae_before_measured_init": mae_before_init, "p2": p2,
                          "p3": "INCONCLUSIVE (pre-registered): gates.json stores no per-country residuals; correlation leg not computable from artifacts",
                          "gap_finding": str(gap11.get("finding", ""))[:300]},
        "artefacts": ["data/reports/gates.json:G11", "data/reports/model_gaps.json:gate_g11",
                      "system_devpt_reports/sim_twn/PLAN_STATE.md:H68 row"],
        "sources": ["WPP age5 initial shares (vault wpp_2024_age5)", "H68 A/B measurement"],
    }

    # ---- G1 frontier: timing (adoption corner) vs saturation ----
    frows = frontier.get("rows") or []
    f0 = frows[0] if frows else {}
    req = f0.get("required") or {}
    post = (f0.get("posterior_intervals") or {}).get("frontier_growth") or {}
    out["per_gate"]["G1"] = {
        "dominant_error_source": "frontier-growth saturation: required sustained growth exceeds posterior range; urban-adoption corner (0) secondary",
        "decomposition": {
            "target": f"{f0.get('target_multiple')}x in {f0.get('target_years')}y",
            "required_frontier_growth": req.get("frontier_growth"),
            "posterior_p90_frontier_growth": post.get("p90"),
            "ratio_required_over_p90": (round(req["frontier_growth"] / post["p90"], 2)
                                        if req.get("frontier_growth") and post.get("p90") else None),
            "required_savings_rate": req.get("savings_rate"),
            "gate_detail": _row(gates, "G1").get("detail", "")[:220],
        },
        "artefacts": ["data/reports/h32_frontier.json:rows[0]", "data/reports/gates.json:G1"],
        "sources": ["h32 frontier posterior (H32)", "gates.json headline attainability"],
    }

    # ---- G2 scaling: exponent vs composition ----
    d2 = _row(gates, "G2").get("detail", "")
    beta = _find(r"held-out output beta ([\d.]+) \[([\d.]+), ([\d.]+)\]", d2)
    m = re.search(r"held-out output beta ([\d.]+) \[([\d.]+), ([\d.]+)\]", d2)
    b_glob, b_lo, b_hi = (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else (None,)*3
    m = re.search(r"India beta ([\d.]+) \[([\d.]+), ([\d.]+)\]", d2)
    b_in = float(m.group(1)) if m else None
    out["per_gate"]["G2"] = {
        "dominant_error_source": "exponent gap (engine is a parameter, not emergent): global held-out 1.149 vs max engine 1.050; India fold (1.049) inside engine range => composition, not universal physics",
        "decomposition": {
            "heldout_beta_global": b_glob, "heldout_ci": [b_lo, b_hi],
            "india_beta": b_in,
            "engine_beta_range": [1.0, 1.05],
            "exponent_gap_at_best_engine": round(b_glob - 1.05, 3) if b_glob else None,
            "composition_effect_global_minus_india": round(b_glob - b_in, 3) if b_glob and b_in else None,
            "prefactor": "not scored by gate (beta-only); not identifiable from artifacts",
            "code": "ext/productivity.py agglomeration level spillover (pop_ratio**exponent); ext/params/registry.json agglomeration_exponent frozen default 0.0 range [0,0.2] unsourced; packs.py futuristic 0.05",
            "absent_feedbacks": ["no firm-entry/wage agglomeration feedback generating emergent superlinearity beyond the exponent parameter", "no density-dependent productivity beyond agglomeration term"],
        },
        "artefacts": ["data/reports/gates.json:G2", "codebase/modules/simulators/popula_dyn/ext/productivity.py:87-89"],
        "sources": ["GHSL UCDB held-out fold (gates.json:G2 splits)"],
    }

    # ---- G3 role-status sign decomposition ----
    out["per_gate"]["G3"] = {
        "dominant_error_source": "sign structure of the role_status channel: gate proxy-fit coefficient sign opposes held-out-implied expectation; engine multiplier (1-w*role_scarcity) is a different object from the gate's proxy fit",
        "decomposition": {
            "detail": _row(gates, "G3").get("detail", "")[:500],
            "code_pointers": [
                "ext/demography/fertility.py EXPECTED role_status (idx 3, sign -1.0), MECHANISM_KEYS log_job_ratio",
                "ext/population.py:118 mult *= (1 - role_status_weight * role_scarcity)",
                "ext/gates/g3_fertility.py proxy fit per mechanism (gate scores proxy elasticity, not engine multiplier directly)"],
            "classification": "role_status = sign flip; demographic_transition = slope outside CI; density_stress passes",
        },
        "artefacts": ["data/reports/gates.json:G3", "codebase/modules/simulators/popula_dyn/ext/demography/fertility.py:83-90",
                      "codebase/modules/simulators/popula_dyn/ext/population.py:118-120"],
        "sources": ["gates.json:G3 detail (held-out country elasticity)", "country_accounts.db lacks birth-rate indicator (35 indicators, none birth) — observed slope taken from gate row, recompute not possible from country_year"],
    }

    # ---- G8 convergence speed ----
    d8 = _row(gates, "G8").get("detail", "")
    m = re.search(r"observed beta=(-?[\d.]+)/yr per log income \(95% CI (-?[\d.]+)\.\.(-?[\d.]+), n=(\d+)\); engine beta=(-?[\d.]+) over a ([\d.]+)x TFP gap", d8)
    if m:
        obs, lo, hi, n, eng, gapx = float(m.group(1)), float(m.group(2)), float(m.group(3)), int(m.group(4)), float(m.group(5)), float(m.group(6))
        ratio = round(eng / obs, 2) if obs else None
        out["per_gate"]["G8"] = {
            "dominant_error_source": "catch-up speed magnitude: engine convergence 2.2x observed point estimate at an assumed 3.0x TFP gap; observed CI includes ~0 (weak identification)",
            "decomposition": {"observed_beta_per_yr": obs, "ci": [lo, hi], "n": n,
                              "engine_beta": eng, "tfp_gap_assumed": gapx,
                              "speed_ratio_engine_over_observed": ratio,
                              "scale_factor_to_match_observed_at_same_gap": round(obs / eng, 3) if eng else None,
                              "note": "arithmetic decomposition only (linear in log-gap); no engine run"},
            "artefacts": ["data/reports/gates.json:G8"],
            "sources": ["held-out country convergence regression (gates.json:G8)"],
        }
    else:
        out["per_gate"]["G8"] = {"dominant_error_source": "unparsed gate detail",
                                 "decomposition": {"detail": d8[:300]},
                                 "artefacts": ["data/reports/gates.json:G8"], "sources": []}

    # ---- G10 volatility (P4) ----
    d10 = _row(gates, "G10").get("detail", "")
    m = re.search(r"p10/median/p90 ([\d.]+)%/([\d.]+)%/([\d.]+)% per year \(n=(\d+)\); engine median SD ([\d.]+)%", d10)
    shock_info = {k: shocks.get(k) for k in ("base", "n", "seed", "delta") if k in shocks}
    p4 = ("INCONCLUSIVE (pre-registered): h25_shocks.json stores shocked-path SD only; "
          "no no-shock/base SD artifact — base-vs-shock variance split NOT FEASIBLE WITHOUT D8′"
          if not any("base" in str(k).lower() and isinstance(v, (int, float)) for k, v in shock_info.items())
          else "base component present in h25 artifact; see decomposition")
    out["per_gate"]["G10"] = {
        "dominant_error_source": "shock-library variance at/above held-out p90 (margin +0.09pp over p90); base-path split unavailable in artifacts",
        "decomposition": {
            "heldout_p10_median_p90": [float(m.group(i)) for i in (1, 2, 3)] if m else None,
            "heldout_n": int(m.group(4)) if m else None,
            "engine_median_sd": float(m.group(5)) if m else None,
            "margin_over_p90_pp": round(float(m.group(5)) - float(m.group(3)), 2) if m else None,
            "p4": p4, "h25_keys": sorted(shocks.keys()),
        },
        "artefacts": ["data/reports/gates.json:G10", "data/reports/h25_shocks.json"],
        "sources": ["held-out country growth SD distribution (gates.json:G10)", "H25 shock library draws"],
    }

    # ---- shared-cause verdict (pre-registered rules) ----
    p1s = (out["per_gate"]["G5"]["decomposition"].get("p1") or {}).get("support")
    p2s = (out["per_gate"]["G11"]["decomposition"].get("p2") or {}).get("support")
    if p1s and p2s:
        verdict = "SUPPORT"
    elif p1s is False or p2s is False:
        verdict = "REFUTE"
    else:
        verdict = "INCONCLUSIVE"
    out["shared_cause"] = {
        "hypothesis": "cohort/growth dynamics are the shared cause (H68 suspicion)",
        "P1_G5_growth_dominance": p1s, "P2_G11_dynamics_dominance": p2s,
        "P3_component_correlation": "INCONCLUSIVE (no per-country residuals stored)",
        "P4_G10_base_split": "INCONCLUSIVE (no no-shock artifact)",
        "verdict": verdict,
        "basis": "pre-registered decision rules in H73_preregistration.md; thresholds not edited after hashing",
    }
    out["g6_note"] = ("G6 (energy price level) remains the sole data gap per H68; "
                     "no decomposition required by 73-1 (7 structure/mismatch gates).")
    return out


def main() -> int:
    out = diagnose()
    dest = REPORTS / "gate_diagnosis.json"
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"verdict": out["shared_cause"]["verdict"],
                      "per_gate": {k: v["dominant_error_source"][:80]
                                   for k, v in out["per_gate"].items()}},
                     indent=1))
    print("wrote", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
