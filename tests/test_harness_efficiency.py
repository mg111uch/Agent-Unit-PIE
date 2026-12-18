"""Batch A (session-efficiency recs): failure tokens, graph cache, recon_pack paths."""
import os
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow  # H80: restored to slow tier (weekly cadence, never only in legacy)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

from development.workflow_engine import WorkflowEngine  # noqa: E402


def _mini_engine():
    nodes = [
        {"id": "start", "success": ["entered"], "failure": ["error"],
         "next": ["baseline"], "outputs": []},
        {"id": "baseline", "success": ["baseline_recorded"], "failure": ["baseline_red"],
         "next": ["recon", "awaiting_human"], "outputs": ["ci_baseline"]},
        {"id": "recon", "success": ["recon_ready"], "failure": [], "next": [], "outputs": []},
        {"id": "awaiting_human", "success": ["approved"], "failure": [], "next": [], "outputs": []},
    ]
    return WorkflowEngine(nodes=nodes, simulator="efficiency-test", persist=False)


def test_failure_token_accepted_and_recorded():
    e = _mini_engine()
    e.advance("baseline", {}, "entered")
    r = e.advance("recon", {"ci_baseline": {"overall": "fail"}}, "baseline_red")
    assert r["outcome"] == "failure" and r["token"] == "baseline_red"
    assert e.outputs["last_outcome"] == "failure"
    assert e.outputs["last_token"] == "baseline_red"


def test_bogus_token_still_rejected():
    e = _mini_engine()
    e.advance("baseline", {}, "entered")
    with pytest.raises(ValueError, match="not in"):
        e.advance("recon", {"ci_baseline": {}}, "nonsense_token")


def test_success_token_outcome_success():
    e = _mini_engine()
    r = e.advance("baseline", {}, "entered")
    assert r["outcome"] == "success"


def test_build_graph_cache_identity_and_invalidation():
    import rules_registry as rr
    _m1, g1 = rr.build_graph()
    _m2, g2 = rr.build_graph()
    assert g1 is g2  # cached object returned
    probe = ROOT / "codebase/kernel/hypothesis/contradiction_gate.py"
    st = probe.stat()
    try:
        os.utime(probe, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))
        _m3, g3 = rr.build_graph()
        assert g3 is not g1  # fingerprint changed -> rebuilt
    finally:
        os.utime(probe, ns=(st.st_atime_ns, st.st_mtime_ns))
    _m4, g4 = rr.build_graph()
    assert g4 is g3 or g4 == g3


def test_recon_pack_resolves_bare_names():
    import json as _json
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.recon_pack(
        {"handout_path": "legacy_project_docs/Handouts/pie_batch8_handouts/"
                         "H79_first_mechanism_oracle_bound.md"})
    payload = _json.loads(out.data)
    paths = {r["path"]: r for r in payload.get("paths", [])}
    assert paths.get("PLAN_STATE.md", {}).get("exists") is True
    assert paths.get("model_gaps.json", {}).get("exists") is True
    assert "resolved" in paths["model_gaps.json"]


def _payload(out):
    import json as _json
    return _json.loads(out.data)


@pytest.mark.live_read  # reads real handout:H63 workflow state (read-only status) from live kernel.db via the swapped singleton
def test_handout_step_compact_status():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.handout_step({"handout": "H63", "action": "status"})
    assert out.ok is True
    payload = _payload(out)
    compact = payload["compact"]
    assert set(compact) == {"current", "allowed", "history", "produced_keys",
                            "last_token", "last_outcome"}
    assert compact["current"] == "stop"


def test_handout_step_advance_scratch_persist_false():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.handout_step(
        {"key": "handout:EFFTESTB", "action": "advance", "target": "intake",
         "produced": {"packet": {"x": 1}}, "success": "entered", "persist": False})
    assert out.ok is True
    payload = _payload(out)
    assert payload["to"] == "intake" and payload["compact"]["current"] == "intake"


def test_close_handout_draft_token_lifecycle():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    dry = harness_tools.close_handout({
        "handout_path": "legacy_project_docs/Handouts/pie_batch8_handouts/"
                        "H78_doc_freshness_kernel_hygiene.md",
        "section10": "### H78 — TEST — dry only\n", "edits": [], "dry_run": True})
    assert dry.ok is True
    payload = _payload(dry)
    token = payload["draft_token"]
    assert token in harness_tools._CLOSE_DRAFTS
    assert harness_tools._CLOSE_DRAFTS[token].get("dry_run") is not True
    bad = harness_tools.close_handout({"draft_token": "deadbeefdeadbeef"})
    assert bad.ok is False


def test_structured_read_projects_fields():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.structured_read(
        {"path": "data/reports/gates.json",
         "select": "stamp.gates_passed,stamp.failed_gates[0]"})
    assert out.ok is True
    sel = _payload(out)["selected"]
    assert sel["stamp.gates_passed"] == "3/11"
    assert sel["stamp.failed_gates[0]"] == "G1"
    bad = harness_tools.structured_read(
        {"path": "data/reports/gates.json", "select": "nope.deeper"})
    assert bad.ok is False


def test_md_outline_headings():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.md_outline(
        {"path": "system_devpt_reports/agent_core/README.md"})
    assert out.ok is True
    payload = _payload(out)
    titles = [h["title"] for h in payload["headings"]]
    assert "Tools" in titles and payload["total_lines"] > 200
    tools_h = [h for h in payload["headings"] if h["title"] == "Tools"][0]
    assert tools_h["words"] > 0
    assert max(h["lines"] for h in payload["headings"]) > 20


def test_env_probe_compact_ok():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.env_probe({})
    assert out.ok is True
    payload = _payload(out)
    assert all(payload["imports"].values())
    assert payload["handout_validate"]["valid"] is True


class _FakeDB:
    def __init__(self):
        self.rows, self.seq = {}, 0

    def save_generic_memory(self, mid, mtype, data):
        self.seq += 1
        self.rows[mid] = (mtype, dict(data), self.seq)

    def load_generic_memory(self, mid):
        r = self.rows.get(mid)
        return None if not r else {"memory_type": r[0], "data": dict(r[1])}

    def list_generic_memory_ids(self, mtype):
        return [mid for mid, (t, _d, _s) in sorted(self.rows.items(), key=lambda kv: kv[1][2])
                if t == mtype]


def test_session_log_roundtrip_and_handoff():
    from kernel import session_log as sl
    db = _FakeDB()
    assert sl.build_handoff(db) == ""
    sl.record_session(db, session_id="s1",
                      files_changed=[{"path": "a.py", "summary": "edited"}],
                      pending=["run tests"], blockers=["D1 open"])
    sl.record_fact(db, file="a.py", fact="a.py registers X at line 10", session_id="s1")
    sl.record_fact(db, file="a.py", fact="a.py registers X at line 10", session_id="s1")
    handoff = sl.build_handoff(db, paths=["a.py"])
    assert "a.py" in handoff and "pending" in handoff and "registers X" in handoff
    assert handoff.count("registers X") == 1  # dedupe
    assert sl.facts_for(db, ["a.py"])["a.py"]


def test_write_worklog_from_state_shape():
    from types import SimpleNamespace
    from kernel import session_log as sl
    db = _FakeDB()
    st = SimpleNamespace(files_touched=["x.py"], edits_log=["x.py", "y.py"],
                         todo_plan=["finish Z"], accumulated_tokens=42)
    data = sl.write_worklog_from_state(db, st, session_id="sx")
    assert data["session_id"] == "sx" and data["token_estimate"] == 42
    assert {f["path"] for f in data["files_changed"]} == {"x.py", "y.py"}


def test_session_summary_tool_with_stub_db(monkeypatch):
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    db = _FakeDB()
    monkeypatch.setattr(harness_tools, "_session_db", lambda: db)
    rec = harness_tools.session_summary(
        {"action": "record", "session_id": "st1",
         "files_changed": [{"path": "b.py", "summary": "made"}], "pending": ["p1"]})
    assert rec.ok is True
    summ = harness_tools.session_summary({"action": "summary", "paths": ["b.py"]})
    assert summ.ok is True
    payload = _payload(summ)
    assert payload["sessions"][0]["session_id"] == "st1"
    assert "b.py" in payload["handoff"]


def test_context_budget_and_compact_history_with_stub_store(monkeypatch):
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    msgs = [{"role": "user", "content": "fix codebase/kernel/foo.py please"},
            {"role": "assistant", "content": "editing codebase/kernel/foo.py now " * 40},
            {"role": "assistant", "content": "still editing codebase/kernel/foo.py " * 40},
            {"role": "user", "content": "and check data/reports/gates.json"}]
    monkeypatch.setattr(harness_tools, "_message_store",
                        lambda: type("S", (), {"get_messages": lambda self, sid, limit=200: msgs})())
    out = harness_tools.context_budget({"session_id": "sess-test"})
    assert out.ok is True
    payload = _payload(out)
    assert payload["messages"] == 4 and payload["budget"]
    comp = harness_tools.compact_history({"session_id": "sess-test"})
    assert comp.ok is True
    cp = _payload(comp)
    assert "foo.py" in cp["compact"] and cp["tokens_after"] <= cp["tokens_before"]


def test_module_profile_stdlib_and_delta():
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    out = harness_tools.module_profile({"module": "json", "top_n": 5, "baseline": "re"})
    assert out.ok is True
    payload = _payload(out)
    assert payload["total_modules"] > 0 and payload["top_cumulative"]
    assert payload["baseline"] == "re" and payload["delta_top"]


def test_descriptor_post_edit_hooks_run_warn_only(tmp_path):
    sys.path.insert(0, str(ROOT / "codebase"))
    from development.develop_tools import _run_hooks_from_descriptor
    desc = {"hooks": {"post_edit": [["@PY@", "-c", "print('hook-ok')"],
                                    ["@PY@", "-c", "raise SystemExit(3)"]]}}
    results = _run_hooks_from_descriptor(desc, tmp_path / "x.py")
    assert results[0]["rc"] == 0 and "hook-ok" in " ".join(results[0]["tail"])
    assert results[1]["rc"] == 3  # reported, not raised


def test_record_tool_call_input_chars_and_migration(tmp_path):
    import sqlite3
    dbp = tmp_path / "k.db"
    con = sqlite3.connect(str(dbp))
    con.execute("CREATE TABLE tool_stats (tool_name TEXT PRIMARY KEY, "
                "call_count INTEGER DEFAULT 1, last_called_at REAL NOT NULL, "
                "total_duration_ms REAL DEFAULT 0, error_count INTEGER DEFAULT 0, "
                "output_chars INTEGER DEFAULT 0, token_estimate INTEGER DEFAULT 0)")
    con.commit(); con.close()
    from kernel.persistence.db import KernelDB
    db = KernelDB(dbp)
    db.record_tool_call("demo_tool", 10.0, False, 400, input_chars=120)
    db.record_tool_call("demo_tool", 20.0, False, 400, input_chars=120)
    rows = db.get_tool_stats()
    row = [r for r in rows if r["tool_name"] == "demo_tool"][0]
    assert row["call_count"] == 2 and row["input_chars"] == 240
    assert row["output_chars"] == 800 and row["token_estimate"] == (520 // 4) * 2


def test_mcp_result_bounding_and_cache_key(monkeypatch):
    import agent_core.mcp_server as ms
    captured = {}

    class _Stub:
        def save_generic_memory(self, memory_id, memory_type, data):
            captured[memory_id] = data
        def load_generic_memory(self, memory_id):
            d = captured.get(memory_id)
            return None if d is None else {"data": d}

    import kernel.persistence.db as _kdb
    monkeypatch.setattr(_kdb, "kernel_db", _Stub())
    monkeypatch.setattr(ms, "_RESULT_MAX_CHARS", 100)
    text = "x" * 500
    bounded = ms._bound_result_text(text, "demo_tool")
    assert len(bounded) < 500 and "tool_result_fetch" in bounded
    digest_id = [k for k in captured if k.startswith("tool_result:")][0]
    assert captured[digest_id]["text"] == text
    assert ms._result_cache_key("session_delta", {"b": 1, "a": 2}) == \
        ms._result_cache_key("session_delta", {"a": 2, "b": 1})
    assert ms._result_cache_key("handout_step", {}) is None  # mutating: never cached
    # retrieval slice via harness tool (stub db)
    sys.path.insert(0, str(ROOT / "codebase" / "agent_core" / "tools"))
    import harness_tools
    monkeypatch.setattr(harness_tools, "_session_db", lambda: _StubInstance(captured))
    out = harness_tools.tool_result_fetch(
        {"digest_id": digest_id, "offset": 490, "limit": 100})
    assert out.ok is True
    payload = _payload(out)
    assert payload["slice"] == "x" * 10 and payload["next_offset"] is None


class _StubInstance:
    def __init__(self, captured):
        self._c = captured
    def load_generic_memory(self, mid):
        d = self._c.get(mid)
        return None if d is None else {"data": d}


def test_handout_sm_cli_compact():
    import subprocess
    r = subprocess.run([sys.executable, "scripts/dev/handout_sm.py",
                        "--handout", "H63", "compact"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    import json as _json
    out = _json.loads(r.stdout)
    assert out["current"] == "stop" and "goal" not in out
