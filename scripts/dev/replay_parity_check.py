#!/usr/bin/env python3
"""Archived-replay parity gate (ARCH-D03 increment, 2026-12-19).

Replays the archived H10 config (n=512 sobol seed 7) on the CURRENT engine
and asserts per-scenario mask hashes equal the D_006 anchor
(`8ee831f` == both-legacy at `787545e`). Catches silent envelope/default
regressions at commit time instead of months later. ~1s runtime.

    conda run -n myenv python scripts/dev/replay_parity_check.py
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

ANCHOR = {
    "dual_pass_1000x": {"count": 5, "mask_sha256_16": "18e94dd28cb8a3c0"},
    "dual_pass_100x": {"count": 336, "mask_sha256_16": "a00ac7cb1faf04ef"},
    "reach_1000x": {"count": 6, "mask_sha256_16": "cb5d5a5de060ed53"},
    "reach_100x": {"count": 390, "mask_sha256_16": "101cbfe82d3d57e1"},
}
ANCHOR_FM = "5a45ecc216985bd0"


def main() -> int:
    from modules.simulators.popula_dyn.ext import scenarios
    cfg = copy.deepcopy(json.loads(
        (ROOT / "data/runs/20261111T121059Z-f7aa2e/config.json").read_text())["config"])
    cfg["sampling"] = {"n": 512, "method": "sobol", "seed": 7}
    res = scenarios.run_sweep(cfg, n=512, method="sobol", seed=7)
    got = {}
    for key in ANCHOR:
        mask = bytes(1 if bool(v) else 0 for v in res[key])
        got[key] = {"count": int(sum(res[key])),
                    "mask_sha256_16": hashlib.sha256(mask).hexdigest()[:16]}
    fm = [round(float(v), 10) for v in res["final_multiple"]]
    got["final_multiple_sha256_16"] = hashlib.sha256(
        json.dumps(fm, sort_keys=True).encode()).hexdigest()[:16]
    ok = got == {**ANCHOR, "final_multiple_sha256_16": ANCHOR_FM}
    print(json.dumps({"ok": ok, "expected": {**ANCHOR,
                                             "final_multiple_sha256_16": ANCHOR_FM},
                      "got": got}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
