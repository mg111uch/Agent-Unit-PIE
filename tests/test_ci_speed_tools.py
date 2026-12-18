"""CI-speed tools (2026-12-12): json_delta, kickoff/gate_loop chains,
check_before_edit freeze flag, context_budget stored fallback, per-tier outs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

from agent_core.tools.harness_tools import context_budget, json_delta, run_affected  # noqa: E402
from agent_core.tools.meta_ops import check_before_edit  # noqa: E402


def _data(result):
    return json.loads(result.data) if isinstance(result.data, str) else result.data


def test_json_delta_paths_only(tmp_path):
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    a.write_text(json.dumps({"x": 1, "nested": {"keep": 1, "change": 2}, "lst": [1, 2]}))
    b.write_text(json.dumps({"x": 1, "nested": {"keep": 1, "change": 3}, "lst": [1, 9, 4]}))
    out = _data(json_delta({"a": str(a), "b": str(b)}))
    paths = {c["path"] for c in out["changes"]}
    assert paths == {"nested.change", "lst[1]", "lst[2]"}
    assert out["changed"] == 3 and out["truncated"] is False


def test_json_delta_cap_and_inline():
    out = _data(json_delta({"a": {"k": 1}, "b": {"k": 2}, "max_changes": 1}))
    assert out["truncated"] is True and len(out["changes"]) == 1


def test_run_affected_nodeids_skip_mapping():
    out = _data(run_affected({"nodeids": ["tests/test_ci_tiers.py::test_smoke_tier_excludes_slow_steps"],
                        "run": False}))
    assert out.get("tests_run") or out.get("tests") == \
        ["tests/test_ci_tiers.py::test_smoke_tier_excludes_slow_steps"]
    assert out["ran"] is False


def test_check_before_edit_flags_frozen_path():
    r = check_before_edit({"edits": [{
        "path": "codebase/modules/simulators/popula_dyn/module.json",
        "old_string": "native_sim"}]})
    assert "FROZEN" in r.data


@pytest.mark.live_read  # fallback reads live agent_sessions.db (ro)
def test_context_budget_stored_fallback():
    out = _data(context_budget({}))
    # No live SessionState in this process: falls back to largest stored session.
    assert out.get("available") is True
    assert out.get("source") == "stored-session-fallback"
    assert out["budget"]["total_tokens"] > 0


def test_chain_tools_registered():
    from agent_core.tools import registry
    names = set(registry.get_tools())
    assert {"handout_kickoff", "gate_loop", "safe_edit",
            "json_delta", "run_affected"} <= names


def test_per_tier_out_selection():
    import ci_local
    assert ci_local._out_path("full", None) == ci_local.OUT
    assert ci_local._out_path("delta", None).name == "ci_local_run.delta.json"
    assert ci_local._out_path("delta", "/tmp/x.json") == Path("/tmp/x.json")
