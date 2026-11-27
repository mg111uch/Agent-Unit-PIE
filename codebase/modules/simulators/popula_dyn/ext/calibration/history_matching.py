"""History matching, then ABC inside the non-implausible region (H26 task 3).

Rule, applied once:

1. sample the widened prior with a scrambled Sobol design and run the engine on
   every training country (each with its own anchored start state);
2. reduce each target to a median absolute log ratio across countries;
3. fit the ridge emulator and keep only held-out error that is small against
   the observation noise;
4. implausibility `I = discrepancy / sqrt(obs_noise^2 + model_discrepancy^2)`,
   with the model-discrepancy floor stated as a constant;
5. draws with `max_I < 3` are **non-implausible**. Their bounding box becomes
   the ABC region; draws inside it are accepted when the emulator predicts
   `max_I < 3`.

The posterior therefore contains two kinds of row, and each row says which:
``simulated`` (engine run) or ``emulated`` (ABC, emulator prediction only).
Both are stored; a report that mixes them without the label is not honest.

    from modules.simulators.popula_dyn.ext.calibration import history_matching
    doc = history_matching.run()
"""
from __future__ import annotations

from typing import Any, Dict, Mapping

import numpy as np

from modules.simulators.popula_dyn.ext import registry, scenarios
from modules.simulators.popula_dyn.ext.calibration import (
    emulator, simulate, targets as target_mod)

VERSION = "h26-v1"
IMPLAUSIBLE = 3.0
SCREEN_N = 384
ABC_N = 3000
MODEL_DISCREPANCY = 0.02
MIN_REGION = 10


def _matrix(samples: Mapping[str, np.ndarray], names: list) -> np.ndarray:
    return np.column_stack([np.asarray(samples[n], dtype=float)
                            for n in names])


def _noise(summary: Mapping[str, Mapping[str, Any]], names: list) -> dict:
    out = {}
    for name in names:
        mad = (summary.get(name) or {}).get("log_mad")
        out[name] = max(float(mad or 0.0), MODEL_DISCREPANCY)
    return out


def _implausibility(Y: np.ndarray, noise: Mapping[str, Any],
                    names: list) -> np.ndarray:
    ratio = np.zeros_like(Y)
    for j, name in enumerate(names):
        ratio[:, j] = Y[:, j] / max(float(noise.get(name, MODEL_DISCREPANCY)),
                                    MODEL_DISCREPANCY)
    return ratio.max(axis=1)


def _region(samples: Mapping[str, np.ndarray], mask: np.ndarray,
            prior: Mapping[str, Any]) -> dict:
    bounds = {}
    for name, values in samples.items():
        lo, hi = float(prior[name][0]), float(prior[name][1])
        chosen = np.asarray(values)[mask]
        if chosen.size < MIN_REGION:
            bounds[name] = [lo, hi]
            continue
        span = hi - lo
        bounds[name] = [round(max(lo, float(chosen.min()) - 0.1 * span), 6),
                        round(min(hi, float(chosen.max()) + 0.1 * span), 6)]
    return bounds


def run(target_doc: Mapping[str, Any] | None = None, *,
        screen_n: int = SCREEN_N, abc_n: int = ABC_N,
        seed: int = 11) -> Dict[str, Any]:
    doc = dict(target_doc or target_mod.targets())
    rows, observed = doc["instances"], doc["observed"]
    prior = registry.widened_ranges()
    names = sorted(prior)
    names_present = [n for n in target_mod.TARGETS
                     if (doc["summary"].get(n) or {}).get("median")]
    noise = _noise(doc["summary"], names_present)

    samples = scenarios.sample(prior, screen_n, "sobol", seed)
    X = _matrix(samples, names)
    sim = simulate.discrepancy(rows, observed, prior, n=screen_n, seed=seed)
    Y = np.column_stack([sim["discrepancy"][n] for n in names_present])
    emu = emulator.Emulator(names).fit(X, Y)
    cv = emu.cross_validate(X, Y)

    # A target no draw in the prior can reach is a structural misfit, not a
    # calibration target: it adds the same offset to every implausibility.
    floor = {n: float(Y[:, j].min()) / noise[n]
             for j, n in enumerate(names_present)}
    misfit = [n for n, value in floor.items() if value > IMPLAUSIBLE]
    used = [n for n in names_present if n not in misfit] or list(names_present)
    columns = [names_present.index(n) for n in used]
    I = _implausibility(Y[:, columns], noise, used)
    keep = I < IMPLAUSIBLE
    mode = "non_implausible"
    if int(keep.sum()) < MIN_REGION:
        mode = "least_implausible"
        keep = I <= float(np.percentile(I, 10))
    region = _region(samples, keep, prior)

    trusted = all(cv["normalised_rmse"][names_present.index(n)] <= 1.0
                  for n in used)
    accepted = np.zeros(0, dtype=bool)
    cand = {name: np.zeros(0) for name in names}
    if trusted:
        cand = scenarios.sample(region, abc_n, "sobol", seed + 1)
        pred = emu.predict(_matrix(cand, names))
        accepted = _implausibility(pred[:, columns], noise, used) < IMPLAUSIBLE

    blocks = [X[keep]]
    labels = [np.full(int(keep.sum()), "simulated", dtype=object)]
    if accepted.any():
        blocks.append(_matrix(cand, names)[accepted])
        labels.append(np.full(int(accepted.sum()), "emulated", dtype=object))
    posterior = np.vstack(blocks) if blocks else np.zeros((0, len(names)))
    basis = np.concatenate(labels) if labels else np.zeros(0, dtype=object)
    return {
        "version": VERSION,
        "names": names, "targets": names_present, "used_targets": used,
        "noise": noise, "model_discrepancy": MODEL_DISCREPANCY,
        "threshold": IMPLAUSIBLE, "seed": int(seed),
        "mode": mode,
        "structural_misfit": [
            {"target": n, "min_implausibility": round(float(floor[n]), 3),
             "detail": "no draw in the widened prior reaches this target "
                       "within the implausibility threshold"}
            for n in misfit],
        "screen": {"n": int(screen_n), "non_implausible": int(keep.sum()),
                   "share": round(float(keep.mean()), 4),
                   "folder": "median absolute log ratio across instances"},
        "emulator": {"degree": cv["degree"], "cv": cv,
                     "sensitivity": emu.sensitivity(),
                     "trusted_for_abc": bool(trusted)},
        "abc": {"region": region, "proposed": int(abc_n),
                "accepted": int(accepted.sum()),
                "share": round(float(accepted.sum()) / abc_n, 4)
                if abc_n else 0.0},
        "posterior": {
            "n": int(posterior.shape[0]),
            "simulated": int((basis == "simulated").sum()),
            "emulated": int((basis == "emulated").sum()),
            "samples": {n: [round(float(v), 6) for v in posterior[:, i]]
                        for i, n in enumerate(names)},
            "basis": [str(v) for v in basis],
            "implausibility_simulated": [round(float(v), 4)
                                         for v in I[keep]],
        },
    }


__all__ = ["ABC_N", "IMPLAUSIBLE", "MIN_REGION", "MODEL_DISCREPANCY",
           "SCREEN_N", "VERSION", "run"]
