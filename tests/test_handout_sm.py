"""Handout state machine: graph validity, engine enforcement, driver CLI."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

from development.contracts import validate_workflow  # noqa: E402
from development.workflow_engine import WorkflowEngine  # noqa: E402

GRAPH = ROOT / "data/workflows/handout_implementation.json"
DRIVER = ROOT / "scripts/dev/handout_sm.py"

EXPECTED = {"start", "intake", "awaiting_human", "baseline", "recon",
            "prereg", "implement", "verify", "full_gate", "close", "stop",
            "iterative_round", "frontend_static", "agent_tooling"}


def test_graph_validates_and_covers_lifecycle():
    data = json.loads(GRAPH.read_text())
    ok, errs = validate_workflow(data)
    assert ok, errs
    assert {n["id"] for n in data["nodes"]} == EXPECTED


def _engine():
    eng = WorkflowEngine(simulator="handout:TESTUNIT", persist=False)
    eng.load_json(GRAPH)
    return eng


def test_engine_rejects_skip_and_missing_output():
    eng = _engine()
    with pytest.raises(ValueError):
        eng.advance("close", {"x": 1}, "entered")  # not an allowed edge
    eng.advance("intake", {}, "entered")
    with pytest.raises(ValueError):
        eng.advance("awaiting_human", {"wrong": 1}, "packet_ready")  # packet required


def test_engine_happy_path_and_deferred_path():
    eng = _engine()
    eng.advance("intake", {}, "entered")
    eng.advance("awaiting_human", {"packet": {"mode": "single"}}, "packet_ready")
    eng.advance("baseline", {"human_decision": {"decision": "approved"}}, "approved")
    eng.advance("recon", {"ci_baseline": {"overall": "pass"}}, "baseline_recorded")
    # W1 (Batch 10): conditional prereg node between recon and implement.
    eng.advance("prereg", {"recon_report": {"q1": "done"}}, "recon_ready")
    eng.advance("implement", {"prereg_report": {"skipped": "mechanical handout"}},
                "prereg_skipped")
    eng.advance("frontend_static", {"changed_files": ["a.py"]}, "implementation_done")
    eng.advance("verify", {"frontend_static_report": {"skipped": "non-UI"}},
                "static_skipped")
    eng.advance("full_gate", {"verify_report": {"criteria": "MET"}}, "criteria_met")
    eng.advance("close", {"gate_report": {"ci": "13/13"}}, "gates_green")
    step = eng.advance("stop", {"close_report": {"parity_fail": 0}}, "closed")
    assert step["to"] == "stop" and eng.allowed() == []

    eng2 = _engine()
    eng2.advance("intake", {}, "entered")
    eng2.advance("awaiting_human", {"packet": {}}, "packet_ready")
    eng2.advance("stop", {"human_decision": {"decision": "deferred"}}, "deferred")
    assert eng2.current == "stop"

    eng3 = _engine()
    eng3.advance("intake", {}, "entered")
    eng3.advance("awaiting_human", {"packet": {}}, "packet_ready")
    eng3.advance("baseline", {"human_decision": {"decision": "approved"}}, "approved")
    eng3.advance("recon", {"ci_baseline": {"overall": "pass"}}, "baseline_recorded")
    eng3.advance("prereg", {"recon_report": {"q1": "done"}}, "recon_ready")
    eng3.advance("implement", {"prereg_report": {"skipped": "mechanical"}},
                 "prereg_skipped")
    eng3.advance("agent_tooling", {"changed_files": ["a.py"]}, "implementation_done")
    eng3.advance("verify", {"agent_tooling_report": {"skipped": "non-tooling"}},
                 "tooling_skipped")
    assert eng3.current == "verify"


def _cli(tmp_path, *args, expect=0):
    env = dict(os.environ, PIE_DATA_ROOT=str(tmp_path))
    r = subprocess.run([sys.executable, str(DRIVER), *args], cwd=str(ROOT),
                       capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == expect, (args, r.stdout, r.stderr)
    return r.stdout


def test_driver_cli_persists_and_enforces(tmp_path):
    out = _cli(tmp_path, "validate")
    assert '"valid": true' in out
    out = _cli(tmp_path, "--handout", "TESTX", "status")
    assert '"current": "start"' in out
    # skip-state attempt refused
    _cli(tmp_path, "--handout", "TESTX", "advance", "close",
         "--produced", '{"x": 1}', "--success", "entered", expect=1)
    # missing required output refused by driver strictness
    _cli(tmp_path, "--handout", "TESTX", "advance", "intake",
         "--produced", '{}', "--success", "entered", expect=0)
    _cli(tmp_path, "--handout", "TESTX", "advance", "awaiting_human",
         "--produced", '{}', "--success", "packet_ready", expect=1)
    out = _cli(tmp_path, "--handout", "TESTX", "advance", "awaiting_human",
               "--produced", '{"packet": {"ok": true}}', "--success", "packet_ready")
    assert '"current": "awaiting_human"' in out
    out = _cli(tmp_path, "--handout", "TESTX", "advance", "stop",
               "--produced", '{"human_decision": {"decision": "deferred"}}',
               "--success", "deferred")
    assert '"current": "stop"' in out
