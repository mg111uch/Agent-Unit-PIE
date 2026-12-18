"""Smoke tests for the batch_authoring workflow contract."""
from __future__ import annotations

import json
from pathlib import Path

from development.contracts import validate_workflow
from development.workflow_engine import WorkflowEngine

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data/workflows/batch_authoring.json"


def _engine() -> WorkflowEngine:
    eng = WorkflowEngine(simulator="batch_authoring:test", persist=False)
    eng.load_json(GRAPH)
    return eng


def test_graph_is_valid_and_has_human_gates():
    data = json.loads(GRAPH.read_text())
    ok, errs = validate_workflow(data)
    assert ok, errs
    nodes = {n["id"]: n for n in data["nodes"]}
    assert len(nodes) == 14
    assert "author_assignment" in nodes["author_fallback"]["outputs"]
    assert "author_fallback" in nodes["claude_authoring"]["next"]
    assert "record_author_output_budget" in nodes["scope"]["actions"]
    for gate in ("draft_gate", "plan_gate", "final_gate"):
        assert set(nodes[gate]["success"]) == {"approved", "rejected"}
    assert "review_round" in nodes["council_rotation"]["outputs"]
    assert "consolidate" in nodes["council_rotation"]["next"]


def test_happy_path_reaches_done_with_five_council_turns():
    eng = _engine()
    eng.advance("scope", None, "entered")
    eng.advance("context", {"scope": {"batch_id": "batch11"}}, "scoped")
    eng.advance("claude_authoring", {"context": {"pack_id": "PIE-CTX-B10-X"}},
                "context_ready")
    eng.advance("draft_gate", {"draft": {"path": "pack.md"}}, "draft_ready")
    eng.advance("chatgpt_review",
                {"human_decision": {"decision": "approved"}}, "approved")
    eng.advance("plan_gate", {"review_plan": {"turns": 5}}, "plan_ready")
    eng.advance("council_rotation",
                {"human_decision": {"decision": "approved"}}, "approved")
    for turn in range(1, 5):
        eng.advance("council_rotation", {"review_round": {"turn": turn}},
                    "more_turns")
    eng.advance("consolidate", {"review_round": {"turn": 5}},
                "all_turns_done")
    eng.advance("final_gate", {"final_batch": {"handouts": 5}},
                "consolidated")
    eng.advance("execution", {"human_decision": {"decision": "approved"}},
                "approved")
    eng.advance("close", {"execution_state": {"done": 5}}, "executed")
    eng.advance("done", {"batch_report": {"status": "closed"}}, "closed")

    assert eng.current == "done"
    assert eng.allowed() == []
    assert eng.outputs["batch_report"]["status"] == "closed"


def test_author_limit_falls_back_to_standby():
    # Free-tier Claude hits its output limit mid-pack: the run must route to a
    # standby author (ChatGPT/Gemini/Grok) instead of stalling for a reset.
    eng = _engine()
    eng.advance("scope", None, "entered")
    eng.advance("context", {"scope": {"batch_id": "batch11"}}, "scoped")
    eng.advance("claude_authoring", {"context": {"pack_id": "PIE-CTX-B10-X"}},
                "context_ready")
    eng.advance("author_fallback",
                {"draft": {"status": "none — output_limit before any response"},
                 "draft_failure": {"reason": "output_limit",
                                   "partial": "missing H93,H94"}},
                "output_limit")
    eng.advance("draft_gate",
                {"draft": {"path": "pack.md"},
                 "author_assignment": {"author": "ChatGPT (standby)",
                                       "scope": "missing H93,H94 only"}},
                "fallback_ready")
    assert eng.current == "draft_gate"
    assert eng.outputs["author_assignment"]["author"].startswith("ChatGPT")


def test_prompt_templates_exist():
    base = ROOT / "system_devpt_reports/sim_twn/batch_authoring"
    for name in ("CLAUDE_PROMPT.md", "CHATGPT_PROMPT.md", "INPUT_FILES.md"):
        assert (base / name).is_file(), name
