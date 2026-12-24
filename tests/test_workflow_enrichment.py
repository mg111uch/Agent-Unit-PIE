"""Workflow formalization (2026-12-15): handout_implementation enrichment +
evidence_sweep graph validate; MCP tool actions present; pitfalls recorded."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from development.contracts import validate_workflow  # noqa: E402


def _load(name):
    return json.loads((ROOT / "data/workflows" / name).read_text())


def test_handout_implementation_validates_with_session_tools():
    data = _load("handout_implementation.json")
    ok, errs = validate_workflow(data)
    assert ok, errs
    actions = " ".join(a for n in data["nodes"] for a in n.get("actions", []))
    for tool in ("pie.handout_kickoff", "pie.tree_hash", "pie.gates_run",
                 "pie.derived_regen", "pie.close_handout", "pie.json_patch_lines",
                 "pie.external_patch", "pie.gate_triage", "pie.test_profile"):
        assert tool in actions, tool
    for needle in ("preregistration", "NEW-MODULE TAX", "mode=ro",
                   "self-reference", "OMIT --type"):
        assert needle.lower() in actions.lower(), needle
    # W1: conditional prereg node + edge tool annotations (Batch 10).
    assert {"prereg", "frontend_static", "agent_tooling"} <= {
        n["id"] for n in data["nodes"]}
    assert "pie.ui_map" in actions and "pie.ui_check" in actions
    assert "pie.tool_anatomy" in actions and "pie.find_tool" in actions
    edge_tools = " ".join(str(e[3]) for e in data["edges"] if len(e) > 3)
    assert "tool:pie.handout_drive" in edge_tools
    assert "tool:pie.close_handout" in edge_tools
    assert "tool:pie.ui_check" in edge_tools
    assert "tool:pie.tool_anatomy" in edge_tools
    # MCP tool hints are attached near nodes (not only in prose).
    mcp_nodes = {n["id"]: n.get("mcp", []) for n in data["nodes"]}
    assert "pie.ui_map" in mcp_nodes["implement"]
    assert "pie.ui_check" in mcp_nodes["frontend_static"]
    assert "pie.tool_anatomy" in mcp_nodes["agent_tooling"]
    md = (ROOT / "data/workflows/handout_implementation.md").read_text()
    for needle in ("## Agent tooling", "## Session pitfalls",
                   "no heredoc under", "Stale drift"):
        assert needle in md, needle


def test_evidence_sweep_validates_and_covers_pattern():
    data = _load("evidence_sweep.json")
    ok, errs = validate_workflow(data)
    assert ok, errs
    assert {n["id"] for n in data["nodes"]} == {
        "start", "enumerate", "classify", "review", "apply", "verify",
        "guard", "stop"}
    actions = " ".join(a for n in data["nodes"] for a in n.get("actions", []))
    assert "0 examined" in actions and "RED" in actions
    assert "negative control" in actions.lower()


def test_pitfalls_and_pointers_recorded():
    batch_md = (ROOT / "data/workflows/batch_execution.md").read_text()
    assert "Pitfalls encountered H83" in batch_md
    for needle in ("Units trap", "template override", "New-module tax",
                   "self-reference", "Pre-registration"):
        assert needle in batch_md, needle
    sweep_md = (ROOT / "data/workflows/evidence_sweep.md").read_text()
    assert "Flexibility rule" in sweep_md
    handover = (ROOT / "HANDOVER.md").read_text()
    assert "evidence_sweep" in handover
