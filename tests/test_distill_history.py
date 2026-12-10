"""Deterministic distillation guards (no DB writes).

Run: conda run -n myenv python -m pytest tests/test_distill_history.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

from distill_history import (classify, distill, evidence_confidence,  # noqa: E402
                             infer_module, paragraphs, subject_key)


def test_paragraphs_are_bullet_aware():
    body = ("Intro line that wraps\nonto the next line.\n"
            "- First bullet with enough words to keep it.\n"
            "  continued text here.\n"
            "- Second bullet with enough words to keep it.\n")
    out = paragraphs(body)
    assert len(out) == 3
    assert out[1].startswith("First bullet")
    assert "continued text here" in out[1]


def test_module_and_kind_classification():
    assert infer_module("City twin rebuild", "CityState truth tiers",
                        "handout_log") == "digital_twins"
    assert infer_module("H33 final", "popula_dyn/ext/h33 gate G5",
                        "handout_log") == "popula_dyn"
    assert infer_module("INT-02", "FireFlow backend agent key",
                        "iteration_log") == "fireflow_app"
    assert classify("G5 passes with stamp 4/11 after the fix") == "gate_result"
    assert classify("Kanpur road_km remains missing and blocked") == "gap"
    assert classify("Engine MAPE 17.93% on held-out years") == "metric"
    assert classify("Added `ext/h33/city.py` for calibration") == "artifact"


def test_distill_is_deterministic_and_evidence_linked():
    row = {
        "node_id": "argu_project_history_Handout_H33",
        "title": "Handout H33 — final",
        "source_refs": ["system_devpt_reports/sim_twn/PLAN_STATE.md#h33"],
        "metadata": {"kind": "handout_log", "date": "2026-11-26",
                     "body": ("Build order: gates first.\n"
                              "- G5 passes with stamp 4/11 after the fix.\n"
                              "- Kanpur road_km remains missing and blocked.\n"
                              "- Added `ext/h33/city.py` for calibration.\n")},
    }
    facts, edges = distill([row], per_source=3)
    again, _ = distill([row], per_source=3)
    assert len(facts) == len(edges) == 3
    assert [f["name"] for f in facts] == [f["name"] for f in again]
    assert all(f["metadata"]["fact_kind"] in
               {"gate_result", "gap", "metric", "artifact", "decision", "mechanism"}
               for f in facts)
    assert all(row["title"] in f["metadata"]["evidence"] for f in facts)
    assert all(e["relation"] == "supports" and e["source"] == row["title"]
               for e in edges)


def test_confidence_is_evidence_derived_and_bounded():
    weak = evidence_confidence("Something changed", "mechanism", "iteration_log", 1)
    strong = evidence_confidence(
        "G5 passes stamp 4/11 with `ext/h33/city.py` and MAPE 17.93%",
        "gate_result", "handout_log", 2)
    assert 0.30 <= weak < strong <= 0.90
    assert evidence_confidence("short", "gap", "iteration_log", 9) <= 0.90


def test_existing_fact_dedupe_and_supersede():
    row = {
        "node_id": "argu_project_history_Handout_H34", "title": "Handout H34",
        "source_refs": ["system_devpt_reports/sim_twn/PLAN_STATE.md#h34"],
        "metadata": {"kind": "handout_log", "date": "2026-11-27",
                     "body": "- G5 passes with stamp 4/11 after the fix.\n"},
    }
    statement = "G5 passes with stamp 4/11 after the fix."
    old = {"title": "Fact popula_dyn gate_result old1",
           "metadata": {"module": "popula_dyn", "fact_kind": "gate_result",
                        "statement": "G5 fails with stamp 3/11 before the fix."}}
    facts, edges = distill([row], per_source=1, existing_facts=[old])
    assert len(facts) == 1
    assert facts[0]["metadata"]["claim_strength"] == "HYPOTHESIS"
    assert facts[0]["metadata"]["evidence"] == ["Handout H34"]
    assert any(e["relation"] == "supersedes" and e["target"] == old["title"]
               for e in edges)

    same = {"title": "Fact popula_dyn gate_result same",
            "metadata": {"module": "popula_dyn", "fact_kind": "gate_result",
                         "statement": statement}}
    assert distill([row], per_source=1, existing_facts=[same])[0] == []


def test_subject_key_is_stable():
    a = subject_key("popula_dyn", "gate_result", "G5 passes with stamp 4/11")
    b = subject_key("popula_dyn", "gate_result", "G5 fails with stamp 3/11")
    assert a == b
