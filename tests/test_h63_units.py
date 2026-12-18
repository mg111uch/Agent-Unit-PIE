"""H63: gap resolutions sourced, gate classification total, conversion guards."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))
sys.path.insert(0, str(ROOT / "scripts" / "sim" / "engine"))

from modules.simulators.popula_dyn.ext.units_layer import conversions, gaps  # noqa: E402


def test_top4_gap_resolutions_recorded():
    by_id = {g["id"]: g for g in gaps.GAP_LEDGER}
    for gid in ("gap-labor-anchor", "gap-materials-scale",
                "gap-energy-flow-price", "gap-finance-anchor"):
        g = by_id[gid]
        assert g["resolution"] and g["source_citation"] and g["missing"], gid
    assert by_id["gap-materials-scale"]["declared"] is True
    assert "unep_mfa" in by_id["gap-materials-scale"]["source_citation"]
    # H68: PWT emp Legend in vault states persons engaged (millions) -> declared.
    assert by_id["gap-labor-anchor"]["declared"] is True
    assert "pwt110" in by_id["gap-labor-anchor"]["source_citation"]
    assert by_id["gap-energy-flow-price"]["declared"] is False
    assert by_id["gap-finance-anchor"]["declared"] is False


def test_classification_covers_every_failed_gate_exactly_once():
    import h63_classify_gates as h63
    gates = {"stamp": {"gates_passed": "3/11",
                       "failed_gates": ["G1", "G2", "G3", "G5", "G6", "G8", "G10", "G11"]}}
    out = h63.classify(gates)
    assert set(out["classification"]) == set(gates["stamp"]["failed_gates"])
    for v in out["classification"].values():
        assert v["class"] in h63.CLASSES and v["evidence"]
    assert sum(out["counts"].values()) == 8


def test_classification_applied_to_model_gaps_shape():
    import h63_classify_gates as h63
    gaps_doc = {"gaps": [{"id": "gate_g1"}, {"id": "other"}, {"id": "gate_g6"}]}
    classified = {"classification": {
        "G1": {"class": "model structure", "evidence": "e1"},
        "G6": {"class": "data gap", "evidence": "e6"}}}
    out = h63.apply(gaps_doc, classified)
    by_id = {g["id"]: g for g in out["gaps"]}
    assert by_id["gate_g1"]["classification"] == "model structure"
    assert by_id["gate_g6"]["classification"] == "data gap"
    assert "classification" not in by_id["other"]


def test_materials_quantity_roundtrip_and_forbidden_mix():
    q = conversions.quantity("materials", 2.0)
    assert abs(q.to("kilogram/year").magnitude - 2000.0) < 1e-9
    with pytest.raises(Exception):  # DimensionalityError: currency2017 vs mass
        conversions.quantity("output", 1.0) + conversions.quantity("materials", 1.0)
