"""H79 Step B fit (train fold only): catch-up saturation kappa for K3.

Fit uses only the training country fold from the G8 split. Held-out fold rows
are never read; the function accepts an explicit train list.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
sys.path.insert(0, str(ROOT / "codebase"))

import numpy as np  # noqa: E402

from modules.simulators.popula_dyn.ext.gates import g8_convergence as g8, data  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import splits  # noqa: E402


def split_panel():
    rows = g8._observed()
    split = splits.country_split([r["code"] for r in rows])
    by = {r["code"]: r for r in rows}
    train = [by[c] for c in split["train"] if c in by]
    return train, split


def fit(train, held_out_codes=None):
    """Fit kappa from the TRAIN fold only; refuse any held-out row."""
    held = {str(c) for c in (held_out_codes or ())}
    leaked = sorted({str(r.get("code")) for r in train} & held)
    if leaked:
        raise ValueError(f"held-out rows passed to the fit: {leaked}")
    fit_row = g8._ols(train)
    beta_train = -fit_row["slope"]  # positive convergence speed
    base_gap_ratio = 3.0
    base = g8._engine_speed(base_gap_ratio)
    # linear map kappa -> beta from the nearest grid points (kappa=1 = ablation)
    pts = {}
    for kappa in (1.0, 0.95, 0.9, 0.88, 0.85, 0.8, 0.7, 0.6, 0.4):
        cfg, p = g8.packs.build("urban")
        import copy
        cfg = copy.deepcopy(cfg)
        cfg["params"] = {**cfg.get("params", {}),
                         "catch_up_saturation": kappa}
        orig = g8.packs.build
        g8.packs.build = lambda name="urban": (cfg, p)
        try:
            pts[kappa] = g8._engine_speed(base_gap_ratio)["convergence_speed"]
        finally:
            g8.packs.build = orig
    kappa = None
    items = sorted(pts.items())
    for (k0, b0), (k1, b1) in zip(items, items[1:]):
        if b0 <= beta_train <= b1:
            kappa = k0 + (beta_train - b0) * (k1 - k0) / (b1 - b0)
            break
    return {"train_n": len(train), "beta_train": beta_train,
            "engine_beta_base": base["convergence_speed"],
            "kappa_points": pts, "kappa": kappa,
            "gap_ratio": base_gap_ratio,
            "multiplier_at_3x": (base_gap_ratio ** (kappa - 1.0)
                                 if kappa is not None else None)}


if __name__ == "__main__":
    train, split = split_panel()
    out = fit(train, held_out_codes=split["test"])
    out["split"] = {"by": split["by"], "n_train": split["n_train"],
                    "n_test": split["n_test"], "test_fold": split["test_fold"]}
    print(json.dumps(out, indent=2))
