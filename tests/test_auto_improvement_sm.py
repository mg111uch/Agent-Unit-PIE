"""Auto-improvement SM: graph validity, engine paths, generalized driver."""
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

from development.contracts import validate_workflow  # noqa: E402
from development.workflow_engine import WorkflowEngine  # noqa: E402

GRAPH = ROOT / "data/workflows/auto_improvement.json"
DRIVER = ROOT / "scripts/dev/handout_sm.py"
EXPECTED = {"start", "observe", "detect", "draft", "awaiting_human",
            "implement", "verify", "record", "stop"}


def test_graph_validates():
    data = json.loads(GRAPH.read_text())
    ok, errs = validate_workflow(data)
    assert ok, errs
    assert {n["id"] for n in data["nodes"]} == EXPECTED


def _engine():
    eng = WorkflowEngine(simulator="auto_improvement:TEST", persist=False)
    eng.load_json(GRAPH)
    return eng


def _to_draft(eng):
    eng.advance("observe", {}, "entered")
    eng.advance("detect", {"signals": [{"kind": "chain", "count": 4}]}, "signals_collected")
    eng.advance("draft", {"patterns": [{"seq": "a>b>c", "count": 4}]}, "patterns_found")
    eng.advance("awaiting_human", {"proposal": {"change": "chain abc"}}, "proposal_drafted")


def test_engine_approved_path():
    eng = _engine()
    _to_draft(eng)
    eng.advance("implement", {"human_decision": {"decision": "approved"}}, "approved")
    eng.advance("verify", {"changed_files": ["x.py"]}, "implemented")
    eng.advance("record", {"verify_report": {"eval": "6/6"}}, "verified")
    step = eng.advance("stop", {"record_report": {"node": "n1"}}, "recorded")
    assert step["to"] == "stop" and eng.allowed() == []


def test_engine_rejected_path_records_dismissal():
    eng = _engine()
    _to_draft(eng)
    eng.advance("record", {"human_decision": {"decision": "rejected"}}, "rejected")
    step = eng.advance("stop", {"record_report": {"node": "n2"}}, "recorded")
    assert step["to"] == "stop"


def test_engine_no_signals_stops():
    eng = _engine()
    eng.advance("observe", {}, "entered")
    # failure edges advance with no success token (engine house style:
    # failure lists document the route, success lists gate happy paths)
    step = eng.advance("stop", {"signals": []})
    assert step["to"] == "stop"


def test_engine_rejects_unapproved_implement():
    eng = _engine()
    _to_draft(eng)
    with pytest.raises(ValueError):
        eng.advance("implement", {"human_decision": {"decision": "approved"}},
                    "proposal_drafted")  # token belongs to draft node, not awaiting_human


def _cli(tmp_path, *args, expect=0):
    env = dict(os.environ, PIE_DATA_ROOT=str(tmp_path))
    r = subprocess.run([sys.executable, str(DRIVER), *args], cwd=str(ROOT),
                       capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == expect, (args, r.stdout, r.stderr)
    return r.stdout


def test_driver_generalized_graph_and_key(tmp_path):
    out = _cli(tmp_path, "--graph", "auto_improvement.json", "validate")
    assert '"valid": true' in out
    out = _cli(tmp_path, "--graph", "auto_improvement.json",
               "--key", "auto_improvement:TESTX", "status")
    assert '"current": "start"' in out
    # handout compatibility still intact
    out = _cli(tmp_path, "--handout", "TESTX", "status")
    assert '"current": "start"' in out
    _cli(tmp_path, "--graph", "auto_improvement.json", "--key", "auto_improvement:TESTX",
         "advance", "observe", "--produced", '{}', "--success", "entered")
    _cli(tmp_path, "--graph", "auto_improvement.json", "--key", "auto_improvement:TESTX",
         "advance", "stop", "--produced", '{"signals": []}', expect=0)
    out = _cli(tmp_path, "--graph", "auto_improvement.json",
               "--key", "auto_improvement:TESTX", "status")
    assert '"current": "stop"' in out
