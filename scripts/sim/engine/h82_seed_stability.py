"""H82 Diagnosis II part 2: gate-stamp stability over a fixed seed set.

Analysis only (never imported by production): monkeypatches the seed
constants in scratch processes to run G10 (shock seed) and G2
(bootstrap seed) over seeds 0..19; verifies determinism of G1/G5
engine paths by repeat equality. Writes data/reports/h82_seed_stability.json.
Pre-registration: system_devpt_reports/sim_twn/H82_preregistration.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.gates import g10_volatility as g10  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import g2_scaling as g2  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import g1_growth as g1  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import g5_backcast as g5  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import data  # noqa: E402

OUT = ROOT / "data/reports/h82_seed_stability.json"
SEEDS = list(range(20))


def _wilson(k: int, n: int) -> List[float]:
    if n == 0:
        return [0.0, 1.0]
    z = 1.96
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * float(np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def _pass_rate(statuses: List[str]) -> Dict[str, Any]:
    k = sum(1 for s in statuses if s == "pass")
    return {"seeds": len(statuses), "passed": k,
            "pass_rate": round(k / len(statuses), 3) if statuses else None,
            "wilson95": [round(x, 3) for x in _wilson(k, len(statuses))],
            "class": ("stable" if k in (0, len(statuses)) else "noisy")}


def main() -> int:
    out: Dict[str, Any] = {"seeds": SEEDS, "gates": {}}
    # G10 over shock seeds (monkeypatch module constant, scratch only)
    g10_statuses, g10_sds = [], []
    for s in SEEDS:
        g10.SEED = s
        r = g10.run()
        g10_statuses.append(r.get("status"))
        eng = r.get("model") or {}
        g10_sds.append(eng.get("median_sd"))
    out["gates"]["G10"] = {**_pass_rate(g10_statuses),
                          "seed_median_sds": g10_sds,
                          "note": "shock-draw seed via cfg shocks.seed (default_rng)"}
    # G2 over bootstrap seeds
    g2_statuses = []
    for s in SEEDS:
        g2.SEED = s
        g2_statuses.append(g2.run().get("status"))
    out["gates"]["G2"] = {**_pass_rate(g2_statuses),
                          "note": "bootstrap rng seeded by g2.SEED"}
    # Deterministic gates: repeat-equality spot checks (G1 multiple, one G5 origin)
    a1, a2 = g1._engine_multiple(20), g1._engine_multiple(20)
    pop = g5._population(data.delhi("population"))
    area = float((data.city("delhi_ua") or {}).get("area_km2") or 0)
    start = g5._start_year(pop, 2000) or 2000
    p1 = g5._engine_path(pop[start], area, 10, year=start)
    p2 = g5._engine_path(pop[start], area, 10, year=start)
    det = {
        "G1_multiple_repeat_equal": bool(a1 == a2),
        "G5_origin_path_repeat_equal": bool(
            np.array_equal(p1["output"], p2["output"])
            and np.array_equal(p1["population"], p2["population"])),
    }
    out["determinism_checks"] = det
    for gate in ("G1", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G11"):
        out["gates"][gate] = {"seeds": 1, "passed": None, "pass_rate": None,
                              "wilson95": None, "class": "deterministic",
                              "note": "no RNG reaches scoring (code inspection); see determinism_checks for G1/G5 spot checks"}
    # baseline stamp distribution from measured pass-rates + recorded statuses
    base = json.loads((ROOT / "data/reports/gates.json").read_text())
    rows = base.get("gates") or base.get("rows") or base
    if isinstance(rows, dict):
        rows = list(rows.values())
    stamp_status = {r["name"]: r["status"] for r in rows}
    expected = 0.0
    lo = hi = 0
    for gate, info in out["gates"].items():
        if info["pass_rate"] is not None:
            expected += info["pass_rate"]
            lo += 1 if info["class"] == "stable" and info["pass_rate"] == 1.0 else 0
            hi += 1 if info["pass_rate"] > 0 else 0
        elif stamp_status.get(gate) == "pass":
            expected += 1.0
            lo += 1
            hi += 1
    out["baseline_stamp"] = {"recorded_statuses": stamp_status,
                             "expected_passes": round(expected, 2),
                             "range": [lo, hi],
                             "note": "deterministic gates contribute their recorded status; G2/G10 contribute measured pass-rates"}
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({g: {k: v for k, v in info.items() if k != "seed_median_sds"}
                      for g, info in out["gates"].items()}, indent=1)[:2500])
    print("determinism:", det)
    print("baseline stamp:", out["baseline_stamp"]["expected_passes"],
          out["baseline_stamp"]["range"])
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
