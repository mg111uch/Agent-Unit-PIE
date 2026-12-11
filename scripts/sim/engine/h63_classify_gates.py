"""H63: classify every non-pass H20 gate into exactly one class.

    conda run -n myenv python scripts/sim/engine/h63_classify_gates.py

Reads data/reports/gates.json (fresh run_gates output) and
data/reports/model_gaps.json; writes classification fields onto the gate_*
entries in model_gaps.json and a summary to
data/reports/h63_gate_classification.json. Idempotent: rerunning after a
gates rerun re-applies the same classification. Classes (H63 §4.4):
unit-resolved | data gap | model structure | real mismatch.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GATES = ROOT / "data/reports/gates.json"
GAPS = ROOT / "data/reports/model_gaps.json"
OUT = ROOT / "data/reports/h63_gate_classification.json"

CLASSES = {"unit-resolved", "data gap", "model structure", "real mismatch"}

# gate id -> (class, evidence). Evidence cites the gate finding + the gap
# ledger / anchors entries that pin the primary cause. Exactly one class each.
CLASSIFICATION = {
    "G1": ("model structure",
           "urban adoption 0 in calibration run sits outside held-out band at >=1 horizon; "
           "adoption mechanism absent/zero in pack, units comparable (multiples)"),
    "G2": ("real mismatch",
           "held-out agglomeration beta 1.149 [1.115,1.185] vs engine 1.000-1.050; "
           "dimensionless elasticity on both sides, CI excludes engine"),
    "G3": ("model structure",
           "density_stress subcheck passes; role_status elasticity has opposite sign "
           "to held-out countries — sign/mechanism error, not a unit issue"),
    "G5": ("data gap",
           "GDP/NSDP legs compare engine constant-2017 output to vault current-price "
           "NSDP (rbi_nsdp_table19) with no declared deflator (gap-constant-current-"
           "deflator); like-for-like comparison blocked until deflator fetched"),
    "G6": ("data gap",
           "energy CAGR outside held-out band while capex-flow->kg_oe stock conversion "
           "has no sourced energy price (gap-energy-flow-price, INFERRED-NEEDS-REVIEW)"),
    "G8": ("real mismatch",
           "structural-change speed beta -0.0067/yr vs held-out -0.0030 [-0.0066,0.0006]; "
           "rates comparable, engine speed outside interval"),
    "G10": ("model structure",
            "engine median growth SD 9.57%/yr vs held-out p90 9.48%; shock-draw "
            "amplitude parameterisation, not a basis artefact"),
    "G11": ("data gap",
            "median-age MAE tolerance tight vs naive baseline; WPP carries no age "
            "distribution in vault, dependency ratio is a derived proxy (finding text)"),
}


def classify(gates: dict) -> dict:
    stamp = gates.get("stamp") or {}
    failed = list(stamp.get("failed_gates") or [])
    out = {}
    for gid in failed:
        cls, ev = CLASSIFICATION.get(gid, ("real mismatch", "unclassified in H63 table — review"))
        assert cls in CLASSES
        out[gid] = {"class": cls, "evidence": ev}
    return {"stamp": stamp, "failed": failed, "classification": out,
            "counts": {c: sum(1 for v in out.values() if v["class"] == c) for c in sorted(CLASSES)}}


def apply(gaps: dict, classified: dict) -> dict:
    by_id = {f"gate_{k.lower()}": v for k, v in classified["classification"].items()}
    for g in gaps.get("gaps") or []:
        if g.get("id") in by_id:
            g["classification"] = by_id[g["id"]]["class"]
            g["classification_evidence"] = by_id[g["id"]]["evidence"]
            g["classification_source"] = "H63 h63_classify_gates.py"
    return gaps


def main(argv=None) -> int:
    gates = json.loads(GATES.read_text(encoding="utf-8"))
    gaps = json.loads(GAPS.read_text(encoding="utf-8"))
    classified = classify(gates)
    gaps = apply(gaps, classified)
    GAPS.write_text(json.dumps(gaps, indent=1) + "\n", encoding="utf-8")
    OUT.write_text(json.dumps(classified, indent=1) + "\n", encoding="utf-8")
    print(f"stamp={classified['stamp'].get('gates_passed')} counts={classified['counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
