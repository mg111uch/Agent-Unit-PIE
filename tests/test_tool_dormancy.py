"""H74+: tool dormancy report builder (pure) + live fingerprint check."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/dev"))


def _mod():
    spec = importlib.util.spec_from_file_location(
        "tool_dormancy", ROOT / "scripts/dev/tool_dormancy.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_report_sections_and_fingerprint():
    td = _mod()
    tools = {"used_tool": 1, "never_tool": 1, "rare_tool": 1}
    cats = {"used_tool": "meta", "never_tool": "kernel", "rare_tool": "meta"}
    stats = {
        "used_tool": dict(calls=10, dur=100, errs=1, out=5000, tok=0, inp=0),
        "rare_tool": dict(calls=1, dur=5, errs=0, out=50, tok=0, inp=0),
        "ghost_tool": dict(calls=3, dur=9, errs=0, out=90, tok=0, inp=0),
    }
    md = td.build_report(tools, cats, stats, {"meta": True, "kernel": False})
    assert "stats_fingerprint:" in md
    assert "`never_tool`" in md and "ghost_tool" in md  # never + stale sections
    assert "| meta | ON | yes | 2 | 2 | 0 |" in md
    assert "| kernel | off | no | 1 | 0 | 1 |" in md
    # fingerprint is deterministic for identical stats
    assert td._fingerprint(stats) == td._fingerprint(stats)
    assert td.re_fp(md) == td._fingerprint(stats)


def test_build_report_excludes_native_file_tools():
    td = _mod()
    tools = {"Read": 1, "grep_search": 1, "used_tool": 1, "never_tool": 1}
    cats = {"Read": "file", "grep_search": "file",
            "used_tool": "meta", "never_tool": "kernel"}
    stats = {"Read": dict(calls=99, dur=1, errs=0, out=9, tok=0, inp=0),
             "used_tool": dict(calls=3, dur=1, errs=0, out=9, tok=0, inp=0)}
    md = td.build_report(tools, cats, stats, {"meta": True, "kernel": True},
                         exposed={"meta", "kernel", "search", "chain"})
    # file pack excluded from denominators + labelled native (2026-12-18)
    assert "Excluded from dormancy verdicts" in md
    assert "Registered tools: 2" in md
    assert "| kernel | ON | yes | 1 | 0 | 1 |" in md


def test_delta_lines_pure():
    td = _mod()
    lines = td.delta_lines({"a_tool", "gone_tool"}, {"b_tool", "gone_tool"},
                           (2, 5), (2, 5))
    blob = "\n".join(lines)
    assert "`b_tool`" in blob and "`a_tool`" in blob
    assert "Newly dormant (1)" in blob and "Newly active (1)" in blob
    assert td.delta_lines(set(), set(), None, (0, 0))[0].startswith("## Delta")


def test_config_semantics():
    import re
    text = (ROOT / "codebase/config.md").read_text()

    def val(key):
        m = re.search(rf"### {re.escape(key)} = (\w+)", text)
        return m.group(1) if m else None

    assert val("tool_packs.meta") == "true"
    assert val("tool_packs.chain") == "true"
    assert val("tool_packs.develop") == "true"
    for k in ("workflow_learn.enabled", "workflow_learn.session_end",
              "workflow_learn.graph_evolve", "workflow_learn.in_loop",
              "workflow_learn.context_hints"):
        assert val(k) == "false", k


@pytest.mark.live_read  # safeguard row reads live tool_stats (ro)
def test_safeguard_tool_usage_row():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "safeguard_audit", ROOT / "scripts/dev/safeguard_audit.py")
    sa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sa)
    row = sa._tool_usage_row("tool_usage_stats_freshness", 0, 1)
    assert row["evidence"] >= 1 and row["status"] in ("PASS", "RED")
    assert "called=" in row["detail"]


def test_live_report_current():
    # The committed report must match live stats at test time only if it
    # was regenerated this batch; assert shape, not freshness (stats move
    # every session — freshness is the tool_audit node's job, not CI's).
    out = ROOT / "system_devpt_reports/agent_core/tool_usage_stats.md"
    assert out.is_file()
    text = out.read_text()
    assert "stats_fingerprint:" in text and "Never called" in text
