"""Council cycle SM: contract validity, blind-before-reveal, happy path."""
from __future__ import annotations

import json
from pathlib import Path

from development.contracts import validate_workflow
from development.workflow_engine import WorkflowEngine

# Collection-time import (repo pattern, cf. test_council_pack): importing the
# server at module level avoids the H65 guard tripping on first import inside
# a test body when this file runs standalone.
from agent_core.server.council_routes import next_transition, skip_transition  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data/workflows/council_cycle.json"


def _engine() -> WorkflowEngine:
    eng = WorkflowEngine(simulator="council_cycle:test", persist=False)
    eng.load_json(GRAPH)
    return eng


def test_graph_valid_and_blind_before_reveal():
    data = json.loads(GRAPH.read_text())
    ok, errs = validate_workflow(data)
    assert ok, errs
    nodes = {n["id"]: n for n in data["nodes"]}
    assert len(nodes) == 16
    # X can only reconcile after its frozen blind assessment exists.
    assert "blind_assessment" in nodes["x_reconcile"]["inputs"]
    assert "blind_assessment" in nodes["x_blind_review"]["outputs"]
    # Verification is separate from implementation.
    assert set(nodes["implement_correct"]["outputs"]) == {
        "implementation_report", "verification"}
    # Human gate is the only approval edge into implementation.
    assert nodes["handout_select"]["shape"] == "diamond"


def test_edges_carry_mcp_annotations_and_skip_tokens():
    data = json.loads(GRAPH.read_text())
    ann = " ".join(str(e[3]) for e in data["edges"] if len(e) > 3)
    for needle in ("tool:pie.handout_step", "tool:pie.ci_run",
                   "tool:pie.close_handout", "council_turn_init.py"):
        assert needle in ann, needle
    nodes = {n["id"]: n for n in data["nodes"]}
    assert "no_review_needed" in nodes["blind_reviews"]["success"]
    assert "no_change" in nodes["implement"]["success"]
    assert "check_blindness_inputs_contain_no_peer_artifacts" in \
        nodes["blind_reviews"]["actions"]


def test_happy_path_reaches_done():
    eng = _engine()
    eng.advance("context", None, "entered")
    eng.advance("pre_turn_check", {"context": {"pack_id": "PIE-CTX-X"}}, "context_ready")
    eng.advance("blind_reviews", {"turn_ledger_row": {}, "eligible_at": None}, "turn_eligible")
    eng.advance("blind_reviews", {"review_round": {"member": "M"}}, "more_blind")
    eng.advance("handout_select", {"review_round": {"member": "G"}}, "all_blind_done")
    eng.advance("implement", {"selected_work": {"items": ["AC-G02"]}}, "approved")
    eng.advance("x_blind_review", {"implementation_report": {"path": "r.md"}}, "implemented")
    eng.advance("x_reconcile", {"blind_assessment": {"path": "x-blind.md"}}, "blind_done")
    eng.advance("implement_correct", {"x_handout": {"items": ["AC-X01"]}}, "reconciled")
    eng.advance("consolidate",
                {"implementation_report": {"path": "r2.md"},
                 "verification": {"by": "X", "result": "pass"}}, "verified")
    eng.advance("c_synth", {"consolidated_review": {"path": "c.md"}}, "consolidated")
    eng.advance("h_author", {"synthesis": {"path": "s.md"}}, "synth_done")
    eng.advance("execute", {"draft": {"path": "pack.md"}}, "draft_ready")
    eng.advance("close", {"execution_state": {"done": 5}}, "executed")
    eng.advance("done", {"cycle_report": {"status": "closed"}}, "closed")
    assert eng.current == "done" and eng.allowed() == []


def test_skip_tokens_and_edges_in_graph():
    data = json.loads(GRAPH.read_text())
    nodes = {n["id"]: n for n in data["nodes"]}
    for node, tok in (("blind_reviews", "member_unavailable"),
                      ("x_blind_review", "blind_unavailable"),
                      ("x_reconcile", "reconcile_unavailable"),
                      ("consolidate", "consolidate_unavailable"),
                      ("c_synth", "synth_unavailable")):
        assert tok in nodes[node]["success"], (node, tok)
    edge_tokens = {(e[0], e[1], e[2]) for e in data["edges"]}
    assert ("h_author", "author_fallback", "output_limit") in edge_tokens
    assert ("blind_reviews", "blind_reviews", "member_unavailable") in edge_tokens


def test_skip_transition_blind_members(tmp_data_root):
    from agent_core.server.council_routes import next_transition, skip_transition
    sk = skip_transition("blind_reviews", {}, set())
    assert sk["ready"] and sk["member"] == "M" and sk["token"] == "member_unavailable"
    assert sk["produced"]["skipped_turns"][0]["key"] == "M:blind_arch"
    outputs = {"skipped_turns": sk["produced"]["skipped_turns"]}
    nxt = next_transition("blind_reviews", outputs, set())
    assert nxt["ready"] and "G (" in nxt["hint"]  # M skipped -> next is G
    sk2 = skip_transition("blind_reviews", outputs, set())
    assert sk2["member"] == "G"
    outputs["skipped_turns"] = sk2["produced"]["skipped_turns"]
    outputs["skipped_turns"].append(
        {"key": "X:blind_arch", "member": "X", "stage": "blind_reviews",
         "reason": "unavailable", "via": "console skip"})
    nxt = next_transition("blind_reviews", outputs, set())
    assert nxt["token"] == "all_blind_done" and nxt["target"] == "handout_select"


def test_skip_transition_h_author_and_disabled_states(tmp_data_root):
    from agent_core.server.council_routes import skip_transition
    sk = skip_transition("h_author", {}, set())
    assert sk["ready"] and sk["target"] == "author_fallback"
    assert sk["token"] == "output_limit" and sk["member"] == "H (Claude)"
    assert sk["produced"]["draft_failure"]["reason"] == "author_unavailable"
    # Filled artifact -> Advance, not Skip.
    sk2 = skip_transition("c_synth", {}, {"C_SYNTHESIS.md"})
    assert not sk2["ready"] and "Advance" in sk2["hint"]
    # Non-agent stages have nothing to skip.
    assert not skip_transition("implement", {}, set())["ready"]


def test_skip_transition_standby_author_picker(tmp_data_root):
    from agent_core.server.council_routes import skip_transition
    sk = skip_transition("h_author", {}, set(), standby_author="D (DeepSeek)")
    assert sk["produced"]["author_assignment"]["author"].startswith("D (DeepSeek)")
    assert sk["produced"]["draft"]["expected_path"] == "DEEPSEEK_OUTPUT.md"
    sk2 = skip_transition("h_author", {}, set(), standby_author="C (ChatGPT)")
    assert sk2["produced"]["draft"]["expected_path"] == "CLAUDE_OUTPUT.md"


def test_skip_engine_path_blind_and_h_author():
    eng = _engine()
    eng.advance("context", None, "entered")
    eng.advance("pre_turn_check", {"context": {}}, "context_ready")
    eng.advance("blind_reviews", {"turn_ledger_row": {}, "eligible_at": None}, "turn_eligible")
    eng.advance("blind_reviews",
                {"review_round": {"member": "M", "skipped": True},
                 "skipped_turns": [{"key": "M:blind_arch", "member": "M",
                                    "stage": "blind_reviews",
                                    "reason": "unavailable"}]},
                "member_unavailable")
    eng.advance("handout_select", {"review_round": {"member": "X"}}, "all_blind_done")
    eng.advance("implement", {"selected_work": {}}, "approved")
    eng.advance("x_blind_review", {"implementation_report": {}}, "implemented")
    eng.advance("x_reconcile", {"blind_assessment": {}}, "blind_done")
    eng.advance("implement_correct", {"x_handout": {}}, "reconciled")
    eng.advance("consolidate",
                {"implementation_report": {}, "verification": {}}, "verified")
    eng.advance("c_synth", {"consolidated_review": {}}, "consolidated")
    eng.advance("h_author", {"synthesis": {}}, "synth_done")
    eng.advance("author_fallback",
                {"draft": {"author": "standby"},
                 "draft_failure": {"reason": "author_unavailable"},
                 "author_assignment": {"author": "standby (console)"}},
                "output_limit")
    assert eng.current == "author_fallback"
    assert eng.outputs["skipped_turns"][0]["key"] == "M:blind_arch"


def test_author_output_limit_routes_to_fallback():
    eng = _engine()
    eng.advance("context", None, "entered")
    eng.advance("pre_turn_check", {"context": {}}, "context_ready")
    eng.advance("blind_reviews", {"turn_ledger_row": {}, "eligible_at": None}, "turn_eligible")
    eng.advance("handout_select", {"review_round": {"member": "G"}}, "all_blind_done")
    eng.advance("implement", {"selected_work": {}}, "approved")
    eng.advance("x_blind_review", {"implementation_report": {}}, "implemented")
    eng.advance("x_reconcile", {"blind_assessment": {}}, "blind_done")
    eng.advance("implement_correct", {"x_handout": {"item": "NO_CHANGE_REQUIRED"}},
                "reconciled")
    eng.advance("consolidate",
                {"implementation_report": {}, "verification": {}}, "verified")
    eng.advance("c_synth", {"consolidated_review": {}}, "consolidated")
    eng.advance("h_author", {"synthesis": {}}, "synth_done")
    eng.advance("author_fallback",
                {"draft": {"status": "none — output_limit"},
                 "draft_failure": {"reason": "output_limit"}}, "output_limit")
    eng.advance("execute",
                {"draft": {"path": "pack.md"},
                 "author_assignment": {"author": "ChatGPT (standby)"}},
                "fallback_ready")
    assert eng.current == "execute"
