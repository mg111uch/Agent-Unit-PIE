"""harness_tools8: db_query_digest, edit_verify, grep_block, json_hash_stamp, prereg_new."""

import json
import sqlite3

from agent_core.tools.harness_tools8 import (
    db_query_digest, edit_verify, grep_block, json_hash_stamp, prereg_new,
)


def _data(result):
    return json.loads(result.data) if isinstance(result.data, str) else {}


def test_db_query_digest(tmp_path):
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t(a INTEGER, b TEXT)")
    con.executemany("INSERT INTO t VALUES(?,?)", [(i, f"row{i}") for i in range(30)])
    con.commit()
    con.close()
    r = _data(db_query_digest({"db": str(db), "sql": "SELECT * FROM t ORDER BY a", "limit": 5}))
    assert r["row_count"] == 30 and len(r["rows"]) == 5 and r["truncated"]
    assert not db_query_digest({"db": str(db), "sql": "DELETE FROM t"}).ok
    sch = _data(db_query_digest({"db": str(db), "schema": True}))
    assert sch["tables"] == 1 and sch["columns"]["t"] == ["a", "b"]


def test_edit_verify_applies_and_rejects(tmp_path):
    f = tmp_path / "m.py"
    f.write_text("x = 1\ny = 2\n")
    r = edit_verify({"path": str(f),
                     "edits": [{"old_string": "x = 1", "new_string": "x = 10"}]})
    assert r.ok and "x = 10" in f.read_text()
    before = f.read_text()
    bad = edit_verify({"path": str(f),
                       "edits": [{"old_string": "y = 2", "new_string": "y = (2"}]})
    assert not bad.ok and f.read_text() == before
    dup = edit_verify({"path": str(f),
                       "edits": [{"old_string": "=", "new_string": "=="}]})
    assert not dup.ok and "occurs" in dup.message


def test_grep_block(tmp_path):
    f = tmp_path / "m.py"
    f.write_text("def outer():\n    x = 1\n    def inner():\n        return x\n"
                 "    return inner()\n")
    r = _data(grep_block({"pattern": "return x", "path": str(f)}))
    block = r["matches"][0]["block"]
    assert any("def inner" in ln for ln in block)
    assert any("return x" in ln for ln in block)
    md = tmp_path / "d.md"
    md.write_text("# A\ntext\n## B\ntarget\n### C\nx\n")
    r2 = _data(grep_block({"pattern": "target", "path": str(md)}))
    assert r2["matches"][0]["block"][0] == "## B"


def test_json_hash_stamp(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"params": {"a": 1}, "params_sha": ""}))
    r = _data(json_hash_stamp({"path": str(f), "subtree": "params", "write": True}))
    assert len(r["digest"]) == 64
    assert json.loads(f.read_text())["params_sha"] == r["digest"]
    assert _data(json_hash_stamp({"path": str(f), "subtree": "params"}))["digest"] == r["digest"]


def test_prereg_new(tmp_path):
    out = tmp_path / "prereg.json"
    assert not prereg_new({"path": str(out), "spec": {"id": "x"}}).ok
    assert not out.exists()
    spec = {"id": "demo-v1", "hypothesis": "h", "population": "p", "pass_rule": "r",
            "min_n": 30, "stop": "s", "falsifier": "f", "params": {"b": 2, "a": 1}}
    r = _data(prereg_new({"path": str(out), "spec": spec}))
    doc = json.loads(out.read_text())
    assert doc["id"] == "demo-v1" and doc["params_sha"] == r["params_sha"]
    assert not prereg_new({"path": str(out), "spec": spec}).ok
