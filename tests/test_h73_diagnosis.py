"""H73: gate-diagnosis artifacts are well-formed, pre-registered, and
the candidate/protocol docs carry the required fields. Design-only
handout: these tests pin the analysis outputs (no engine behavior)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIAG = ROOT / "data/reports/gate_diagnosis.json"
PREREG = ROOT / "system_devpt_reports/sim_twn/H73_preregistration.md"
CARDS = ROOT / "system_devpt_reports/sim_twn/D8prime_protocol_and_candidates.md"
PREREG_SHA256 = "bb386b084bfc6b218a06dcd5549b89520e9aaa60298433a44e84d46c33fefcde"


def _load_diag_module():
    spec = importlib.util.spec_from_file_location(
        "gate_diagnosis", ROOT / "scripts/sim/engine/gate_diagnosis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_preregistration_hash_pinned():
    assert hashlib.sha256(PREREG.read_bytes()).hexdigest() == PREREG_SHA256


def test_diagnosis_structure_and_verdict():
    d = json.loads(DIAG.read_text())
    assert set(d["per_gate"]) == {"G1", "G2", "G3", "G5", "G8", "G10", "G11"}
    for gid, g in d["per_gate"].items():
        assert g["dominant_error_source"], gid
        assert g["artefacts"], gid
    assert d["preregistration"]["sha256"] == PREREG_SHA256
    sc = d["shared_cause"]
    assert sc["verdict"] == "SUPPORT"
    assert sc["P1_G5_growth_dominance"] is True
    assert sc["P2_G11_dynamics_dominance"] is True
    assert "INCONCLUSIVE" in sc["P3_component_correlation"]
    assert "INCONCLUSIVE" in sc["P4_G10_base_split"]
    # P1/P2 recomputed independently from the stored decomposition numbers.
    p1 = d["per_gate"]["G5"]["decomposition"]["p1"]
    assert p1["percap_over_gdp"] >= 0.8 and p1["pop_over_gdp"] <= 1 / 3
    p2 = d["per_gate"]["G11"]["decomposition"]["p2"]
    assert p2["dynamics_adds_little"] and p2["init_shares_worsened"]
    assert "MECHANISTIC_SCENARIO" in d["label"]


def test_diagnosis_deterministic():
    mod = _load_diag_module()
    again = mod.diagnose()
    on_disk = json.loads(DIAG.read_text())
    assert again == on_disk


def test_candidate_cards_complete():
    text = CARDS.read_text()
    cards = re.split(r"^### K\d", text, flags=re.M)[1:]
    # H87: K6 split into unranked study cards K6a/K6b appended after the
    # ranked five; 73-3's <=5 bound applies to the ranked set (K1-K5).
    headings = re.findall(r"^### (K\d\w*)", text, flags=re.M)
    ranked = [h for h in headings if re.fullmatch(r"K\d", h)]
    assert ranked == ["K1", "K3", "K5", "K4", "K2"], headings
    assert len(cards) == 7  # 5 ranked + K6a/K6b study cards (H87)
    for i, card in enumerate(cards[:5], 1):
        for stem in ("Falsifier", "egression watch", "verfit guard"):
            assert stem in card, (i, stem)
        assert "held-out" in card.lower(), i
    assert "Stop rule" in text and "MECHANISTIC_SCENARIO" in text
    assert "Pre-registration template" in text or "template" in text.lower()
