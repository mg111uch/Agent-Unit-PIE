"""H31 calibration: directABC on all training-fold countries.

No emulator: with nine parameters a sequential screen plus ABC is cheap and
avoids H26's 121-parameter surrogate. Priors come from `core_v2/params.py`;
targets come only from ledger-free slices declared in `calibration/targets.py`.
Every draw is scored on every training country, and the held-out fold is scored
once at the end (never used to set a parameter).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import registry
from modules.simulators.popula_dyn.ext.calibration import (identifiability,
                                                           targets)
from modules.simulators.popula_dyn.ext.core_v2 import model, params
from modules.simulators.popula_dyn.ext.gates import splits

#: H26 used 3 for 12 instances; with 87 countries the cross-country median
#: error is far tighter, so H31 uses a proportionally stricter threshold.
THRESHOLD = 2.0
ACCEPT = 1.0  # after per-target normalisation in `discrepancy`
#: Rate/ratio targets have a much smaller cross-country spread than the
#: growth multiples, so they get a tighter acceptance threshold on purpose.
TARGET_THRESHOLDS = {"growth_multiple": 2.0, "investment_share": 2.0,
                     "capital_output": 2.0, "population_growth": 2.0,
                     "human_capital_growth": 2.0, "death_rate": 1.0,
                     "employment_rate": 1.0,
                      "implied_depreciation": 3.0,
                      # PWT rtfpna covers only 36 countries in 1970-1989 and
                      # its log spread is ~0.8; it is a descriptive target.
                      "tfp_growth": 8.0}
MODEL_DISCREPANCY = 0.02
SCREEN_N = 384
ABC_N = 1500
SEED = 31


def training(conn=None) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    rows = targets.instances(conn, per_group=10 ** 6)
    parts = splits.country_split([r["code"] for r in rows])
    train = [r for r in rows if r["code"] in parts["train"]]
    return [r["code"] for r in train], targets.observed(conn, train)


def held_out(conn=None) -> List[Dict[str, Any]]:
    rows = targets.instances(conn, per_group=10 ** 6)
    parts = splits.country_split([r["code"] for r in rows])
    return [r["code"] for r in rows if r["code"] in parts["test"]]


def _starts(codes: Sequence[str], conn=None):
    from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
    hc = (ga.panel().get("variables") or {}).get("hc") or {}
    out = {}
    for code in codes:
        try:
            start = model.start_states(code, 1970, conn=conn)
        except ValueError:
            continue
        human = (hc.get(code) or {}).get(1970)
        if not human or not np.isfinite(human) or human <= 0:
            continue
        out[code] = {**start, "human": float(human)}
    return out


def _predicted(cfg: Mapping[str, Any], draws: Mapping[str, np.ndarray],
               start: Mapping[str, Any]) -> Dict[str, np.ndarray]:
    block = dict(cfg["core_v2"])
    block.update(output=start["output"], capital=start["capital"],
                 population=start["population"], energy=start["energy"],
                 human=start["human"], frontier=None)
    cfg = {**cfg, "core_v2": block, "scenarios": len(next(iter(draws.values())))}
    run = model.run(cfg, draws)
    y = np.maximum(run["output_trajectory"], 1e-12)
    k = np.maximum(run["state_trajectory"]["capital"], 1e-12)
    p = run["population_trajectory"]
    h = run["human_trajectory"]
    return {
        "growth_multiple": run["final_multiple"],
        "investment_share": np.asarray(draws["savings_rate"], float),
        "capital_output": np.mean(k / y, axis=1),
        "population_growth": p[:, -1] / np.maximum(p[:, 0], 1e-12),
        "human_capital_growth": h[:, -1] / np.maximum(h[:, 0], 1e-12),
        "death_rate": np.asarray(draws["death_rate"], dtype=float),
        "employment_rate": np.mean(
            run["labor_trajectory"] / np.maximum(p, 1e-12), axis=1),
        "implied_depreciation": np.asarray(draws["capital_depreciation"],
                                           dtype=float),
        "tfp_growth": (np.log(np.maximum(run["tfp_trajectory"][:, -1], 1e-12))
                       - np.log(np.maximum(run["tfp_trajectory"][:, 0], 1e-12)))
                      / (len(run["record_years"]) - 1),
    }


@lru_cache(maxsize=1)
def _reference_spread() -> Dict[str, float]:
    """Log spread on H26's 12-instance reference panel (computed once)."""
    rows = targets.observed().get("instances") or {}
    out = {}
    for name in targets.CORE_V2_TARGETS:
        vals = [float(r[name]) for r in rows.values()
                if r.get(name) and np.isfinite(r[name]) and r[name] > 0]
        mad = (float(np.median(np.abs(np.log(vals) - np.median(np.log(vals)))))
               if len(vals) >= 2 else 0.0)
        out[name] = mad
    return out


def discrepancy(draws: Mapping[str, np.ndarray], codes: Sequence[str],
                obs: Mapping[str, Any], *, conn=None
                ) -> Dict[str, Any]:
    """Median absolute log error per target over all supplied countries."""
    starts = _starts(codes, conn=conn)
    rows = obs.get("instances", obs)
    usable = [c for c in codes if c in starts and c in rows]
    errors: Dict[str, List[np.ndarray]] = {t: [] for t in targets.CORE_V2_TARGETS}
    for code in usable:
        cfg = model.build_config(code, 1970, horizon=20, record_every=1,
                                 human=starts[code]["human"], conn=conn)
        pred = _predicted(cfg, draws, starts[code])
        row = rows[code]
        for name in targets.CORE_V2_TARGETS:
            observed = row.get(name)
            if not observed or not np.isfinite(observed) or observed <= 0:
                continue
            errors[name].append(np.log(np.maximum(pred[name], 1e-12)
                                       / float(observed)))
    median_log = {name: np.median(np.abs(np.asarray(errors[name])), axis=0)
                  if errors[name] else np.full(len(next(iter(draws.values()))),
                                               np.inf)
                  for name in targets.CORE_V2_TARGETS}
    noise = {}
    for name in targets.CORE_V2_TARGETS:
        vals = [float(rows[c][name]) for c in usable
                if rows[c].get(name) and np.isfinite(rows[c][name])
                and rows[c][name] > 0]
        mad = float(np.median(np.abs(np.log(vals) - np.median(np.log(vals))))) \
            if vals else 0.05
        noise[name] = max(mad, _reference_spread().get(name, 0.0), 0.05)
    implausible = {
        name: median_log[name]
        / np.sqrt(noise[name] ** 2 + MODEL_DISCREPANCY ** 2)
        / TARGET_THRESHOLDS.get(name, THRESHOLD)
        for name in targets.CORE_V2_TARGETS}
    worst = np.max(np.vstack(list(implausible.values())), axis=0)
    return {"countries": usable, "n_countries": len(usable),
            "median_abs_log": median_log, "noise": noise,
            "implausible_by_target": implausible, "worst": worst}


def _jitter(box: Mapping[str, np.ndarray], n: int, rng: np.random.Generator
            ) -> Dict[str, np.ndarray]:
    out: Dict[str, np.ndarray] = {}
    limits = params.ranges()
    for name, (lo, hi) in sorted(limits.items()):
        low, high = float(np.min(box[name])), float(np.max(box[name]))
        width = max((high - low) * 0.2, (hi - lo) * 0.02)
        picks = np.asarray(box[name])[rng.integers(0, len(box[name]), n)]
        out[name] = np.clip(picks + rng.uniform(-width, width, n), lo, hi)
    return out


def _fit(codes: Sequence[str], obs: Mapping[str, Any], draws, conn=None):
    res = discrepancy(draws, codes, obs, conn=conn)
    return draws, res


def run(*, screen_n: int = SCREEN_N, abc_n: int = ABC_N, seed: int = SEED
        ) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    train, obs = training()
    screen = params.prior(screen_n, seed=seed)
    _, first = _fit(train, obs, screen)
    keep = np.asarray(first["worst"]) <= ACCEPT
    survivors = {n: np.asarray(v)[keep] for n, v in screen.items()}
    accepted = survivors
    basis = "screen"
    if np.count_nonzero(keep) == 0:
        # No draw clears the threshold: keep the closest draws and record the
        # structural misfit, never tune the target to make one clear it.
        order = np.argsort(np.asarray(first["worst"]))[:10]
        accepted = {n: np.asarray(v)[order] for n, v in screen.items()}
        basis = "screen-best (threshold not met)"
    elif len(next(iter(survivors.values()))) >= 3:
        proposed = _jitter(survivors, abc_n, rng)
        _, second = _fit(train, obs, proposed)
        ok = np.asarray(second["worst"]) <= ACCEPT
        if np.any(ok):
            accepted = {n: np.asarray(v)[ok] for n, v in proposed.items()}
            basis = "simulated"
        else:
            basis = "screen (ABC proposed none)"
    n_draws = len(next(iter(accepted.values())))
    samples = {n: [float(v) for v in accepted[n]] for n in sorted(accepted)}
    # Standardised linear sensitivity: the partial effect of each parameter
    # on implausibility over the prior screen, so one dominant parameter
    # (savings_rate) cannot mask the others as a simple correlation does.
    worst = np.asarray(first["worst"])
    ordered = sorted(accepted)
    cols = []
    for name in ordered:
        x = np.asarray(screen[name], dtype=float)
        sd = float(np.std(x))
        cols.append((x - float(np.mean(x))) / sd if sd > 0 else np.zeros_like(x))
    design = np.column_stack(cols + [np.ones(len(worst))])
    coef, *_ = np.linalg.lstsq(design, worst, rcond=None)
    corr = {name: abs(float(coef[i])) for i, name in enumerate(ordered)}
    total = sum(corr.values()) or 1.0
    ident = identifiability.report({
        "names": sorted(accepted),
        "posterior": {"samples": samples, "n": n_draws},
        "emulator": {"sensitivity": {n: c / total for n, c in corr.items()}},
    }, budget=12)
    return {
        "version": "h31-v1", "label": "MECHANISTIC_SCENARIO",
        "method": "direct sequential screen + ABC (no emulator)",
        "seed": seed, "threshold": ACCEPT,
        "target_thresholds": TARGET_THRESHOLDS,
        "model_discrepancy": MODEL_DISCREPANCY,
        "targets": list(targets.CORE_V2_TARGETS),
        "slices": list(targets.SLICES) + list(targets.CORE_V2_SLICES),
        "training_countries": first["countries"],
        "n_training": first["n_countries"],
        "screen": {"n": screen_n,
                   "non_implausible": int(np.count_nonzero(keep)),
                   "median_abs_log": {k: float(np.median(v))
                                      for k, v in first["median_abs_log"].items()}},
        "abc": {"proposed": abc_n if basis == "simulated" else 0,
                "accepted": n_draws, "basis": basis},
        "posterior": {"n": n_draws, "samples": samples, "basis": basis,
                      "median": {n: float(np.median(v))
                                 for n, v in samples.items()},
                      "p10": {n: float(np.percentile(v, 10))
                              for n, v in samples.items()},
                      "p90": {n: float(np.percentile(v, 90))
                              for n, v in samples.items()}},
        "identifiability": ident,
        "structural_misfit": [
            {"target": name, "min_implausible": float(np.min(first[
                "implausible_by_target"][name]))}
            for name in targets.CORE_V2_TARGETS
            if np.min(first["implausible_by_target"][name]) > ACCEPT],
    }


__all__ = ["ABC_N", "SCREEN_N", "discrepancy", "held_out", "run", "training"]
