"""2026-12-19 optimization tools: handout_finish chain, dev_scratch, anchor_read."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest


def _data(result):
    return json.loads(result.data)


def _fake(ok=True, data=None, message=""):
    return SimpleNamespace(ok=ok, data=json.dumps(data or {}), message=message)


def test_handout_finish_chains_phases(monkeypatch):
    import agent_core.tools.harness_tools6 as ht6
    calls = []
    monkeypatch.setattr(ht6, "handout_drive",
                        lambda p: calls.append("drive") or _fake(data={"current": "close"}))
    monkeypatch.setattr(ht6, "handout_close_prep",
                        lambda p: calls.append("prep") or _fake(
                            data={"payload": {"section10": "x"}, "warnings": []}))

    def close(params):
        calls.append("close_token" if params.get("draft_token") else "close_dry")
        if params.get("draft_token"):
            return _fake(data={"writes": ["section10-append"]})
        return _fake(data={"draft_token": "tok123"})
    monkeypatch.setattr(ht6, "close_handout", close)
    monkeypatch.setattr(ht6, "handout_step",
                        lambda p: calls.append("stop") or _fake(
                            data={"compact": {"current": "stop"}}))
    r = ht6.handout_finish({"handout": "D_099", "steps": [{"target": "intake"}],
                            "title": "t"})
    assert r.ok
    assert calls == ["drive", "prep", "close_dry", "close_token", "stop"]
    assert _data(r)["stop"]["current"] == "stop"


def test_handout_finish_stops_on_drive_failure(monkeypatch):
    import agent_core.tools.harness_tools6 as ht6
    called = []
    monkeypatch.setattr(ht6, "handout_drive",
                        lambda p: _fake(ok=False, data={"error": "boom"}))
    monkeypatch.setattr(ht6, "handout_close_prep",
                        lambda p: called.append("prep") or _fake())
    r = ht6.handout_finish({"handout": "D_099", "steps": [{"target": "intake"}]})
    assert not r.ok and "drive" in (r.message or r.data or "")
    assert called == []


def test_dev_scratchRoundtrip(tmp_path, monkeypatch):
    import agent_core.tools.harness_tools6 as ht6
    monkeypatch.setattr(ht6, "SCRATCH_DIR", tmp_path / "scratch")
    w = ht6.dev_scratch({"action": "write", "name": "probe1.py",
                         "content": "import sys\nprint('hi', sys.argv[1])\n"})
    assert w.ok
    listed = ht6.dev_scratch({"action": "list"})
    assert [s["name"] for s in _data(listed)["scripts"]] == ["probe1.py"]
    run = ht6.dev_scratch({"action": "run", "name": "probe1.py", "args": ["x"]})
    assert run.ok and _data(run)["rc"] == 0 and "hi x" in _data(run)["output_tail"]
    assert not ht6.dev_scratch({"action": "write", "name": "../evil.py",
                                "content": "x"}).ok


def test_anchor_read_index_then_slice_then_stale(tmp_path, monkeypatch):
    import agent_core.tools.harness_tools6 as ht6
    monkeypatch.setattr(ht6, "ROOT", tmp_path)
    md = tmp_path / "doc.md"
    md.write_text("# Top\n\nintro\n\n## Alpha\n\nalpha body\n\n## Beta\n\nbeta body\n")
    r1 = ht6.anchor_read({"path": str(md)})
    assert r1.ok
    d1 = _data(r1)
    assert not d1["from_cache"] and d1["total_lines"] == 11
    assert [s["title"] for s in d1["sections"]] == ["Top", "Alpha", "Beta"]
    assert "content" not in d1  # index mode stays cheap
    r2 = ht6.anchor_read({"path": str(md), "section": "Beta"})
    d2 = _data(r2)
    assert d2["from_cache"] and "beta body" in d2["content"]
    md.write_text("# Top\n\nintro\n\n## Alpha\n\nalpha body\n\n## Beta\n\nCHANGED\n")
    r3 = ht6.anchor_read({"path": str(md), "section": "Beta"})
    d3 = _data(r3)
    assert not d3["from_cache"] and "CHANGED" in d3["content"]


def test_anchor_read_python_symbol(tmp_path, monkeypatch):
    import agent_core.tools.harness_tools6 as ht6
    monkeypatch.setattr(ht6, "ROOT", tmp_path)
    py = tmp_path / "mod.py"
    py.write_text("def foo():\n    return 1\n\n\nclass Bar:\n"
                  "    def baz(self):\n        return 2\n")
    r = ht6.anchor_read({"path": str(py), "symbol": "Bar.baz"})
    assert r.ok and "return 2" in _data(r)["content"]
    assert not ht6.anchor_read({"path": str(py), "symbol": "nope"}).ok
