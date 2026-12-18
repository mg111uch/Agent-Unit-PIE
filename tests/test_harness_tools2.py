"""H74 session-optimization tools: handout_drive, gate_triage,
artifact_digest, json_patch_lines, derived_regen (plan), fetch_once,
harvest_facts, run_affected dry-run preview, expectation pins."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

from agent_core.tools.harness_tools2 import (  # noqa: E402
    artifact_digest,
    derived_regen,
    fetch_once,
    gate_triage,
    handout_drive,
    json_patch_lines,
)
from kernel.session_log import harvest_facts_from_messages  # noqa: E402


def _data(result) -> dict:
    return json.loads(result.data)


# --- artifact_digest ---------------------------------------------------------

def test_artifact_digest_caps_big_artifact():
    r = artifact_digest({"path": "data/reports/gates.json"})
    assert r.ok
    d = _data(r)
    assert len(d["sha256"]) == 64 and d["bytes"] > 1000
    blob = json.dumps(d)
    # digest must be far smaller than the artifact itself
    assert len(blob) < d["bytes"]


def test_artifact_digest_missing_file_errors():
    assert not artifact_digest({"path": "data/reports/nope_missing.json"}).ok


# --- json_patch_lines --------------------------------------------------------

def _registry_file(tmp_path: Path) -> Path:
    p = tmp_path / "reg.json"
    p.write_text(
        '{\n  "rules": [\n'
        '    {"id": "A-1", "v": 1},\n'
        '    {"id": "A-2", "v": 2}\n'
        '  ],\n  "closures": {\n'
        '    "X-1": {"check_id": "closure:X-1", "probe": "p1"}\n'
        '  }\n}\n')
    return p


def test_json_patch_lines_set_and_append(tmp_path):
    p = _registry_file(tmp_path)
    r = json_patch_lines({"path": str(p.relative_to(ROOT)) if str(p).startswith(str(ROOT)) else str(p),
                          "ops": [
                              {"op": "set_fields", "id": "A-2", "fields": {"v": 99}},
                              {"op": "append_entry", "list_key": "rules",
                               "entry": {"id": "A-3", "v": 3}},
                              {"op": "append_entry", "list_key": "closures",
                               "entry": {"check_id": "closure:X-2", "probe": "p2"}},
                          ]})
    assert r.ok, r.message
    doc = json.loads(p.read_text())  # trailing-comma trap would show here
    rules = {x["id"]: x["v"] for x in doc["rules"]}
    assert rules == {"A-1": 1, "A-2": 99, "A-3": 3}
    assert doc["closures"]["X-2"]["probe"] == "p2"


def test_json_patch_lines_expanded_nested_ops(tmp_path):
    # Expanded-format JSON (indent=2, multi-line objects): nested dict entry
    # addressed by dotted path (no id field), nested append, indent preserved.
    p = tmp_path / "params.json"
    p.write_text(json.dumps({"parameters": {
        "alpha": {"default": 0.5, "status": "active"},
    }}, indent=2) + "\n")
    r = json_patch_lines({"path": str(p), "ops": [
        {"op": "set_fields_at", "path": "parameters.alpha",
         "fields": {"default": 1.0, "status": "frozen"}},
        {"op": "append_object_entry", "path": "parameters", "key": "beta",
         "entry": {"default": 2.0}},
    ]})
    assert r.ok, r.message
    doc = json.loads(p.read_text())
    assert doc["parameters"]["alpha"] == {"default": 1.0, "status": "frozen"}
    assert doc["parameters"]["beta"] == {"default": 2.0}
    assert p.read_text().splitlines()[1].startswith("  ")  # indent 2 kept


def test_json_patch_lines_line_mode_header_disambiguation(tmp_path):
    # Compact line-mode file whose entries contain nested "rules": [...]
    # lines must not shadow the top-level "rules" header (H79 8-hits bug).
    p = tmp_path / "reg2.json"
    p.write_text(
        '{\n  "rules": [\n'
        '    {"id": "A-1", "rules": ["x"]},\n'
        '    {"id": "A-2", "rules": ["y"]}\n'
        '  ]\n}\n')
    r = json_patch_lines({"path": str(p), "ops": [
        {"op": "append_entry", "list_key": "rules", "entry": {"id": "A-3"}}]})
    assert r.ok, r.message
    doc = json.loads(p.read_text())
    assert [x["id"] for x in doc["rules"]] == ["A-1", "A-2", "A-3"]


def test_json_patch_lines_dry_run_and_errors(tmp_path):
    p = _registry_file(tmp_path)
    before = p.read_text()
    r = json_patch_lines({"path": str(p), "dry_run": True,
                          "ops": [{"op": "set_fields", "id": "ZZ", "fields": {"v": 1}}]})
    assert not r.ok  # unknown id refused
    r2 = json_patch_lines({"path": str(p), "dry_run": True,
                           "ops": [{"op": "set_fields", "id": "A-1", "fields": {"v": 7}}]})
    assert r2.ok and p.read_text() == before  # dry-run wrote nothing


# --- gate_triage -------------------------------------------------------------

def test_gate_triage_classifies(tmp_path):
    rec = tmp_path / "ci.json"
    rec.write_text(json.dumps({"tier": "full", "overall": "fail",
                               "generated_at": "2026-12-13T00:00:00+00:00", "steps": [
        {"name": "secret scan (OPS-03)", "status": "fail",
         "summary": "codebase/.env:2 openai_key | 1 hit(s)"},
        {"name": "containment guard (H45)", "status": "fail",
         "summary": "BLOCK data/topics/project_history/graph.json: 264902 B > 262144 B"},
        {"name": "full not-slow suite", "status": "fail",
         "summary": "FAILED tests/test_x.py::test_y - AssertionError"},
    ]}))
    r = gate_triage({"record": str(rec)})
    assert r.ok
    d = _data(r)
    by_step = {f["step"]: f["class"] for f in d["failures"]}
    assert by_step["secret scan (OPS-03)"] == "environmental_local_config"
    assert by_step["containment guard (H45)"] == "generated_file_growth"
    assert by_step["full not-slow suite"] == "test_failures"
    assert d["rerun_nodeids"] == ["tests/test_x.py::test_y"]


# --- fetch_once --------------------------------------------------------------

def test_fetch_once_caches(tmp_path, monkeypatch):
    src = tmp_path / "src.txt"
    src.write_text("hello cache world\n" * 5)
    monkeypatch.setenv("PIE_FETCH_CACHE", str(tmp_path / "cache"))
    r1 = fetch_once({"url": f"file://{src}", "name": "src.txt"})
    assert r1.ok, r1.message
    d1 = _data(r1)
    assert d1["sha256"] == hashlib.sha256(src.read_bytes()).hexdigest()
    assert not d1["from_cache"]
    r2 = fetch_once({"url": f"file://{src}", "name": "src.txt"})
    assert _data(r2)["from_cache"] is True


# --- handout_drive (scratch kernel via conftest swap) ------------------------

def test_handout_drive_multi_advance():
    r = handout_drive({
        "handout": "TESTDRIVE74",
        "steps": [
            {"target": "intake", "success": "entered", "produced": {}},
            {"target": "awaiting_human", "success": "packet_ready",
             "produced": {"packet": {"mode": "test"}}},
            {"target": "baseline", "success": "approved",
             "produced": {"human_decision": {"decision": "approved"}}},
        ]})
    assert r.ok, r.message
    d = _data(r)
    assert d["ok"] is True and d["current"] == "baseline"
    assert [s["target"] for s in d["steps"]] == ["intake", "awaiting_human", "baseline"]


def test_handout_drive_stops_on_failure():
    r = handout_drive({
        "handout": "TESTDRIVE74B",
        "steps": [
            {"target": "intake", "success": "entered", "produced": {}},
            {"target": "close", "success": "closed", "produced": {}},
        ]})
    assert r.ok  # tool itself succeeds; drive reports the stop
    d = _data(r)
    assert d["ok"] is False and d["stopped_at"] == 1


# --- derived_regen plan -------------------------------------------------------

def test_derived_regen_dry_run_plan():
    r = derived_regen({"dry_run": True})
    assert r.ok
    names = [s["step"] for s in _data(r)["plan"]]
    assert names[0] == "capability_graph_write" and "state_brief" in names
    assert "readiness_packet" in names  # H81 packet regen step (2026-12-14)


# --- harvest_facts ------------------------------------------------------------

class _FakeDB:
    def __init__(self):
        self.store: dict = {}

    def load_generic_memory(self, mid):
        row = self.store.get(mid)
        return {"data": row} if row is not None else None

    def save_generic_memory(self, mid, typ, data):
        self.store[mid] = data


def test_harvest_facts_extracts_numbers_only():
    fake = _FakeDB()
    sha = "a" * 64
    msgs = [{"content": f"wrote codebase/kernel/x.py sha {sha} 214 passed 39/43 checked"},
            {"content": "some prose with no numbers at all"}]
    out = harvest_facts_from_messages(fake, msgs, session_id="s1")
    assert out["facts_stored"], out
    facts = " ".join(f["fact"] for f in out["facts_stored"])
    assert sha in facts and "214 passed" in facts
    assert "prose" not in facts


# --- expectation pins ----------------------------------------------------------

@pytest.mark.live_read  # pin check runs closure probes that read live stores (ro)
def test_expectation_pins_current():
    import expectation_pins as ep
    rows = ep.check()
    assert len(rows) >= 5
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]


def test_run_affected_dry_run_preview():
    from agent_core.tools.harness_tools import run_affected
    r = run_affected({"paths": ["scripts/dev/state_brief.py"], "run": False})
    assert r.ok
    d = _data(r)
    assert d["ran"] is False and d["count"] >= 1 and "broad_warning" in d
