"""H62: as-built generator determinism + cycle ratchet (negative controls)."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import architecture_asbuilt as aa  # noqa: E402
import rules_registry as rr  # noqa: E402


def test_find_cycles_parity_three_sccs_after_h62_fix():
    sccs = rr.find_cycles()
    assert len(sccs) == 3  # hypothesis pair fixed in H62 (shrink recorded)
    assert aa.summary()["sccs"] == sccs
    assert not any("hypothesis" in m for c in sccs for m in c)


def test_hypothesis_cycle_cut_behavioral():
    sys.path.insert(0, str(ROOT / "codebase"))
    from types import SimpleNamespace
    gate_text = (ROOT / "codebase/kernel/hypothesis/contradiction_gate.py").read_text()
    assert "hypothesis_engine import" not in gate_text
    from kernel.hypothesis.contradiction_gate import check_hypothesis_contradiction
    assert check_hypothesis_contradiction("t", "d", "general", [], hypotheses=[]) == (False, [])
    fake = SimpleNamespace(category="general", title="treatment improves survival",
                           description="the treatment improves patient survival rates",
                           status="supported", hypothesis_id="h1")
    blocked, conflicts = check_hypothesis_contradiction(
        "treatment improves survival",
        "the treatment does not improve patient survival rates",
        "general", [], hypotheses={"h1": fake})
    assert blocked is True and conflicts[0]["hypothesis_id"] == "h1"


def test_asbuilt_doc_deterministic_and_current():
    text = aa.render(aa.summary())
    assert text == aa.render(aa.summary())
    assert aa.OUT.read_text(encoding="utf-8") == text


def test_ratchet_clean_with_seeded_baseline():
    r = rr.architecture_ratchet(rr.load_registry())
    assert r["problems"] == []
    assert len(r["sccs"]) == 3 and len(r["intra_edges"]) == 36


def test_ratchet_fails_with_empty_baseline():
    r = rr.architecture_ratchet({})
    assert r["problems"] and any("ratchet" in p for p in r["problems"])


def test_ratchet_allows_shrink():
    data = copy.deepcopy(rr.load_registry())
    data["architecture_baseline"]["intra_edges"] = (
        list(data["architecture_baseline"]["intra_edges"]) + ["old.edge->gone.edge"])
    r = rr.architecture_ratchet(data)
    assert r["problems"] == []
    assert "old.edge->gone.edge" in r["shrunk_edges"]
