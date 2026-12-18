"""Chain tools (agent_core.tools.harness_tools): close_handout, recon_pack,
run_affected, session_delta — exercised on a tmp mini-workspace with stub
scripts so nothing touches the real repo state.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from agent_core.tools import harness_tools as ht  # noqa: E402


@pytest.fixture()
def mini_ws(tmp_path, monkeypatch):
    root = tmp_path
    (root / "scripts/dev").mkdir(parents=True)
    (root / "scripts/dev/record_iteration.py").write_text(
        "print('iteration recorded')\n")
    (root / "scripts/dev/state_brief.py").write_text("print('brief')\n")
    (root / "scripts/dev/doc_parity_gate.py").write_text(
        "print('Badge: PARITY 0/16 PASS | VERIFY 16 | FAIL 0 | anchors 8/8')\n")
    (root / "system_devpt_reports/sim_twn").mkdir(parents=True)
    (root / "system_devpt_reports/sim_twn/PLAN_STATE.md").write_text(
        "# PLAN_STATE\n\n| H01 | Base | complete | 2026-01-01 | x |\n")
    (root / "system_devpt_reports/03_loopholes_and_suggestions.md").write_text(
        "**INT-01 · S1 · P0 — loop.**\n> ✅ **DONE** — shipped.\n")
    (root / "system_devpt_reports/04_iteration_log.md").write_text(
        "## Iteration 41 — old\n\nold body\n\n## Iteration 42 — newest\n\n"
        "**Goal:** ship it\n")
    (root / "docs").mkdir()
    (root / "docs/H60.md").write_text("# H60 — Test handout\n\nCriteria:\n"
                                     "| P1 | thing |\n\nUses `docs/H60.md` and "
                                     "`codebase/modules/economy/fiscal.py:record_fiscal` "
                                     "and register INT-01.\n")
    (root / "README.md").write_text("# docs\n\n## Standing rules\n\nrules\n")
    monkeypatch.setattr(ht, "ROOT", root)
    return root


def _data(result):
    return json.loads(result.data) if result.ok else result


def test_close_handout_dry_run_validates(mini_ws):
    out = ht.close_handout({
        "handout_path": "docs/H60.md", "section10": "### H60 — PASS",
        "plan_state_row": "| H60 | Test | complete | 2026-12-10 | done |",
        "plan_state_after": "H01",
        "readme_section": {"path": "README.md", "text": "## Handout history > H60\n\ndone."},
        "dry_run": True})
    assert out.ok, out.message if hasattr(out, "message") else out
    d = _data(out)
    assert d["dry_run"] and len(d["writes"]) == 3
    # nothing applied
    assert "H60 — PASS" not in (mini_ws / "docs/H60.md").read_text()


def test_close_handout_applies_and_runs_steps(mini_ws):
    out = ht.close_handout({
        "handout_path": "docs/H60.md", "section10": "### H60 — PASS",
        "plan_state_row": "| H60 | Test | complete | 2026-12-10 | done |",
        "plan_state_after": "H01",
        "readme_section": {"path": "README.md", "text": "## Handout history > H60\n\ndone."},
        "iteration_spec": {"iteration": 99, "date": "2026-12-10",
                           "goal": "test", "outcome": "PASS"}})
    assert out.ok, out
    d = _data(out)
    assert d["parity_fail"] == 0
    assert "### H60 — PASS" in (mini_ws / "docs/H60.md").read_text()
    assert "| H60 | Test |" in (mini_ws / "system_devpt_reports/sim_twn/PLAN_STATE.md").read_text()
    assert "## Handout history > H60" in (mini_ws / "README.md").read_text()


def test_close_handout_bad_edit_applies_nothing(mini_ws):
    out = ht.close_handout({
        "handout_path": "docs/H60.md", "section10": "### H60 — PASS",
        "edits": [{"path": "README.md", "old_string": "NOT PRESENT", "new_string": "x"}]})
    assert not out.ok
    assert "### H60 — PASS" not in (mini_ws / "docs/H60.md").read_text()


def test_close_plan_preflights_iteration_spec(mini_ws):
    # M2: incomplete iteration_spec must fail validation BEFORE writes
    # (the H90 close applied writes, then record_iteration KeyError'd).
    bad = ht._close_plan({"iteration_spec": {"iteration": 999, "goal": "g"}})
    assert any("'date'" in e for e in bad["errors"])
    good = ht._close_plan({"iteration_spec": {"iteration": 999,
                                              "date": "2026-12-17"}})
    assert not any("iteration_spec" in e for e in good["errors"])


def test_recon_pack(mini_ws):
    out = ht.recon_pack({"handout_path": "docs/H60.md"})
    assert out.ok
    d = _data(out)
    assert d["criteria_ids"] == ["P1"]
    assert d["register"]["INT-01"]["done"] is True
    assert any(p["path"] == "docs/H60.md" and p["exists"] for p in d["paths"])
    sym = [s for s in d["symbols"] if s["symbol"] == "record_fiscal"]
    # fiscal.py exists in the real repo but not in the mini ws: reported, not crashed
    assert sym and sym[0]["exists"] is False


def test_session_delta(mini_ws):
    out = ht.session_delta({})
    assert out.ok
    d = _data(out)
    assert d["last_iteration"] == 42
    assert "ship it" in d["last_iteration_excerpt"]
    assert d["top_unverified_closures"] == ["INT-01"] or d["top_unverified_closures"] == []


def test_run_affected_mapping_without_run(mini_ws):
    tests = mini_ws / "tests"
    tests.mkdir()
    (tests / "test_fiscal_thing.py").write_text(
        "def test_ok():\n    assert True  # uses fiscal module\n")
    out = ht.run_affected({"paths": ["codebase/modules/economy/fiscal.py"], "run": False})
    assert out.ok
    d = _data(out)
    assert d["tests"] == ["tests/test_fiscal_thing.py"]
    assert d["ran"] is False


def test_run_affected_executes_and_summarizes(mini_ws):
    tests = mini_ws / "tests"
    tests.mkdir()
    (tests / "test_fiscal_thing.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2  # fiscal\n")
    out = ht.run_affected({"paths": ["codebase/modules/economy/fiscal.py"]})
    assert out.ok
    d = _data(out)
    assert d["rc"] == 0 and "1 passed" in d["summary"]
