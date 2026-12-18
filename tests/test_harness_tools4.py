"""Batch 10 session-opt tools: job_once plan, ci_run plan, symbol_body,
db_logical_hash, graph_validate, handout_close_prep assembly."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _data(result):
    return json.loads(result.data)


def test_close_prep_schema_declares_row_fields():
    # AC-G03 root cause: MCP schema stripped title/iteration_spec etc. live,
    # producing empty plan_state_row at H88/H89 closes. Declared or it did not happen.
    src = (ROOT / "codebase/agent_core/tools/__init__.py").read_text()
    block = src[src.index('"handout_close_prep"'):]
    block = block[:block.index("derived_regen")]
    for field in ("title", "status_line", "plan_state_after", "iteration_spec", "detail"):
        assert f'"{field}"' in block, field


def test_tools_registered_in_catalog():
    from agent_core.tools import tool_anatomy  # noqa: F401  (import surface)
    from agent_core.tools.harness_tools4 import (
        ci_run, db_logical_hash, graph_validate, handout_close_prep,
        job_once, symbol_body,
    )
    for fn in (job_once, ci_run, symbol_body, db_logical_hash,
               graph_validate, handout_close_prep):
        assert callable(fn)


def test_job_once_dry_run_plan_flag_only():
    from agent_core.tools.harness_tools4 import job_once
    r = job_once({"entrypoint": "scripts/sim/engine/run_regimes.py",
                  "args": ["--n", "512", "--json"], "dry_run": True})
    assert r.ok
    plan = _data(r)["plan"]
    assert "--entrypoint" in plan and any("run_regimes.py" in x for x in plan)
    assert "--arg=--n" in plan and "--arg=--json" in plan  # harness-owned argv
    assert "--type" not in plan  # no template override trap


def test_ci_run_dry_run_plan():
    from agent_core.tools.harness_tools4 import ci_run
    r = ci_run({"tier": "delta", "changed": ["x.py"], "dry_run": True})
    assert r.ok
    assert _data(r)["plan"][-2:] == ["--changed", "x.py"]


def test_symbol_body_top_level_and_method(tmp_path):
    from agent_core.tools.harness_tools4 import symbol_body
    f = tmp_path / "mod.py"
    f.write_text("def top():\n    return 1\n\n\nclass C:\n"
                 "    def meth(self):\n        return 2\n")
    rel = str(f.relative_to(ROOT)) if str(f).startswith(str(ROOT)) else str(f)
    r = symbol_body({"path": rel, "symbol": "top"})
    assert r.ok and "return 1" in _data(r)["source"]
    r2 = symbol_body({"path": rel, "symbol": "C.meth"})
    assert r2.ok and _data(r2)["start_line"] == 6
    r3 = symbol_body({"path": rel, "symbol": "nope"})
    assert not r3.ok


def test_db_logical_hash_stable_and_sensitive(tmp_path):
    from agent_core.tools.harness_tools4 import db_logical_hash
    db = tmp_path / "t.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES(1)")
    con.commit()
    con.close()
    rel = str(db)
    h1 = _data(db_logical_hash({"path": rel}))["sha256"]
    assert _data(db_logical_hash({"path": rel}))["sha256"] == h1
    con = sqlite3.connect(str(db))
    con.execute("INSERT INTO t VALUES(2)")
    con.commit()
    con.close()
    assert _data(db_logical_hash({"path": rel}))["sha256"] != h1


def test_graph_validate_good_and_bad(tmp_path):
    from agent_core.tools.harness_tools4 import graph_validate
    good = tmp_path / "g.json"
    good.write_text(json.dumps({"nodes": [{
        "id": "a", "goal": "A", "inputs": [], "preconditions": [],
        "actions": [], "outputs": [], "success": ["done"], "failure": [],
        "next": ["b"], "x": 0, "y": 0, "w": 10, "h": 10,
        "color": "#fff", "shape": "rect", "mdRef": "g.md#a"}], "edges": [
        ["a", "b", "done", []]], "nodes2": []}))
    # b node missing -> invalid (edge target unknown) is also acceptable proof
    r = graph_validate({"path": str(good)})
    assert r.ok  # tool ran; ok flag inside data reports validity
    assert _data(r)["ok"] is False  # dangling edge target b
    real = graph_validate({"path": "data/workflows/evidence_sweep.json"})
    assert _data(real)["ok"] is True


def test_pattern_census_counts_shell_families():
    from kernel.session_log import pattern_census
    texts = [
        "conda run -n myenv python scripts/dev/handout_sm.py --handout H1 advance implement",
        "conda run -n myenv python -c \"import json; print(json.dumps(x))\"",
        "sed -n '40,80p' codebase/modules/economy/privacy.py",
        "python scripts/ops/orchestrator.py submit --entrypoint x.py",
    ]
    counts = pattern_census(texts)
    assert counts["handout_sm_shell_advances"] == 1
    assert counts["python_c_json_dumps"] == 1
    assert counts["sed_range_reads"] == 1
    assert counts["orchestrator_shell_cycles"] == 1
    assert counts["conda_run_prefixes"] == 2


def test_handout_close_prep_assembly():
    from agent_core.tools.harness_tools4 import handout_close_prep
    r = handout_close_prep({
        "handout": "H88", "title": "Ledger completion", "verdict": "PASS",
        "date": "2026-12-16", "status_line": "complete (88-1–88-9 MET; full PASS)",
        "detail": "detail text", "plan_state_after": "H87",
        "criteria": [{"id": "88-1", "verdict": "MET", "evidence": "hash pinned"},
                     {"id": "88-2", "verdict": "PARTIAL", "evidence": "2 of 3 rows"}],
        "sections": [{"heading": "Findings", "body": "Body text."}],
        "open_items": ["human decision x"],
        "iteration_spec": {"iteration": 118, "goal": "g", "outcome": "o"},
    })
    assert r.ok
    payload = _data(r)["payload"]
    assert payload["section10"].startswith("### H88 — PASS — 2026-12-16")
    assert "88-1 MET (hash pinned)" in payload["section10"]
    assert "Findings" in payload["section10"]
    assert payload["plan_state_row"].startswith("| H88 | Ledger completion | **complete")
    assert payload["dry_run"] is True
    # M1: iteration_spec.date skeleton-filled from the close date (the H90
    # mid-transaction KeyError came from this key being neither filled nor
    # warned about).
    assert payload["iteration_spec"]["date"] == "2026-12-16"
