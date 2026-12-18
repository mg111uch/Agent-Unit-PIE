"""H74: twin evidence-gap VoI ranking (proxy method, documented).

No twin-field sensitivity ranking exists (ext/analysis/sensitivity.py
is engine-parameter Sobol; twin fields are not engine parameters
except the four urban-calibration inputs). Ranking here is therefore
a documented linkage proxy per H74 design req. 1:

  score = calibration_linkage + gate_linkage + policy_linkage
        + missingness_bonus (missing=1, placeholder=0)

- calibration_linkage (0-3): field is an urban-calibration input
  (popula_dyn.core.calibration.from_fields maps population,
  industrial_units, municipal_budget_cr, road_km only).
- gate_linkage (0-3): field feeds/fails a current gate narrative
  (G1 frontier, G2 scaling counterfactual, G5 growth, G8/G6 energy).
- policy_linkage (0-3): field is a policy-experiment lever or its
  promotion outcome measure (SIM-03: power capex, road investment,
  industrial policy).
Uncertainty: scores are ordinal judgements with pointers, NOT measured
elasticities. The one exact effect: inserting road_km flips
Kanpur's road_capacity anchor from missing to observed (from_fields).

    conda run -n myenv python scripts/sim/twins/twin_voi.py
Writes data/twins/voi_ranking.json (deterministic).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts/sim/twins"))

# field -> (calibration, gate, policy, rationale)
LINKAGE = {
    "road_km": (3, 2, 2,
                "urban-calibration anchor (road_capacity); G2 unscored "
                "counterpart beta; road-investment lever state"),
    "power_supply_hours": (0, 1, 3,
                           "unmapped in calibration; SIM-03 power-capex "
                           "promotion OUTCOME metric (Kanpur FALSIFICATION_PASSED)"),
    "industrial_capacity": (0, 2, 2,
                            "unmapped (units observed separately); G1 "
                            "frontier/G5 growth narrative; industrial-policy lever"),
    "employment_rate": (0, 2, 1,
                        "unmapped; G5 labour-input narrative; welfare outcome"),
    "energy_reliability": (0, 1, 2,
                           "unmapped; G6-adjacent energy narrative; overlaps "
                           "power_supply_hours conceptually (redundancy noted)"),
    "water_supply_mld": (0, 0, 1,
                         "unmapped (SIM-03: water/energy/air stay unmapped); "
                         "municipal-service outcome only"),
    "air_quality_pm25": (0, 0, 1,
                         "unmapped; health/environment outcome only; "
                         "no gate linkage"),
}


def main() -> int:
    import twin_coverage as tc
    report = tc.build_states(ROOT / "data/twins/series")
    rows = []
    for city, row in report["table"]["cities"].items():
        for field, status in sorted(row["by_field"].items()):
            if status == "observed":
                continue
            cal, gate, pol, why = LINKAGE.get(field, (0, 0, 0, "no linkage recorded"))
            bonus = 1 if status == "missing" else 0
            rows.append({
                "city": city, "field": field, "status": status,
                "calibration_linkage": cal, "gate_linkage": gate,
                "policy_linkage": pol, "missingness_bonus": bonus,
                "score": cal + gate + pol + bonus, "rationale": why,
            })
    rows.sort(key=lambda r: (-r["score"], r["city"], r["field"]))
    out = {
        "method": "documented linkage proxy (see module docstring); not engine sensitivity",
        "coverage_before": report["table"],
        "ranking": rows,
    }
    dest = ROOT / "data/twins/voi_ranking.json"
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for r in rows:
        print(f"{r['score']:2} {r['city']:8} {r['field']:22} {r['status']:11} "
              f"cal={r['calibration_linkage']} gate={r['gate_linkage']} pol={r['policy_linkage']}")
    print("wrote", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
