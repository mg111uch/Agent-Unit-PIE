"""2026-12-17 session-optimization tools: sm_overview, rename_refactor,
dev_artifacts filled detection (shared helper)."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _data(result):
    return json.loads(result.data)


def test_sm_overview_lists_states(tmp_path):
    from agent_core.tools.harness_tools5 import sm_overview
    db = tmp_path / "k.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE workflow_states (simulator TEXT PRIMARY KEY, "
                "current TEXT, history_json TEXT, outputs_json TEXT, updated_at REAL)")
    con.execute("INSERT INTO workflow_states VALUES(?,?,?,?,?)",
                ("council_cycle:batch11", "h_author", '["start"]',
                 '{"last_token":"synth_done"}', 0.0))
    con.execute("INSERT INTO workflow_states VALUES(?,?,?,?,?)",
                ("handout:H99", "stop", '["start"]', '{}', 0.0))
    con.execute("INSERT INTO workflow_states VALUES(?,?,?,?,?)",
                ("unrelated:x", "start", '[]', '{}', 0.0))
    con.commit()
    con.close()
    r = sm_overview({"db_path": str(db)})
    assert r.ok
    rows = {s["key"]: s for s in _data(r)["states"]}
    assert rows["council_cycle:batch11"]["current"] == "h_author"
    assert rows["council_cycle:batch11"]["allowed"]  # graph loaded
    assert "handout:H99" in rows
    assert "unrelated:x" not in rows


def test_rename_refactor_dry_and_apply(tmp_path):
    from agent_core.tools.harness_tools5 import _rename_in_tree, rename_refactor
    (tmp_path / "a.py").write_text("x = OldName + OldName\n")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.md").write_text("# OldName\n")
    (sub / "c.bin").write_bytes(b"OldName")
    plan = _rename_in_tree(tmp_path, "OldName", "NewName", dry_run=True)
    assert sum(plan.values()) == 3 and len(plan) == 2  # .bin skipped
    assert "OldName" in (tmp_path / "a.py").read_text()
    applied = _rename_in_tree(tmp_path, "OldName", "NewName", dry_run=False)
    assert sum(applied.values()) == 3
    assert "NewName" in (tmp_path / "a.py").read_text()
    assert sum(_rename_in_tree(tmp_path, "OldName", "NewName", True).values()) == 0
    # tool wrapper guards
    assert not rename_refactor({"old": "ab", "new": "xy"}).ok
    assert not rename_refactor({"old": "OldName", "new": "OldName"}).ok
    # M3: short-token mode requires explicit paths, then works scoped.
    assert not rename_refactor({"old": "New", "new": "Old",
                                "allow_short": True}).ok
    r3 = rename_refactor({"old": "New", "new": "Old", "allow_short": True,
                          "paths": [str(tmp_path / "a.py")], "dry_run": True})
    assert r3.ok and _data(r3)["total_replacements"] == 2


def test_dev_artifacts_filled_rules(tmp_path):
    from kernel.dev_artifacts import is_blank, is_filled
    blank = tmp_path / "b.md"
    blank.write_text("# T\n\n<!-- TEMPLATE:BLANK -->\n\npaste below\n")
    assert is_blank(blank) and not is_filled(blank)
    pasted_fenced = tmp_path / "f.md"
    pasted_fenced.write_text("# T\n\n<!-- TEMPLATE:BLANK -->\n\n```\nreply\nTURN COMPLETE X\n```\n")
    assert is_filled(pasted_fenced) and not is_blank(pasted_fenced)
    plain = tmp_path / "p.md"
    plain.write_text("# real content, no sentinel\n")
    assert is_filled(plain)
    assert not is_filled(tmp_path / "missing.md")


def test_tools_registered():
    from agent_core.tools.harness_tools5 import rename_refactor, sm_overview
    assert callable(sm_overview) and callable(rename_refactor)
    src = (ROOT / "codebase/agent_core/tools/__init__.py").read_text()
    assert '"sm_overview", sm_overview' in src
    assert '"rename_refactor", rename_refactor' in src
