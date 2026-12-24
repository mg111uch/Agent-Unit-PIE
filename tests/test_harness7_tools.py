"""harness_tools7: ui_round wrapper, js_probe, timeline_query, kernel_node_check,
log_digest, prereg_verify, receipt_sample."""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "codebase"))

from agent_core.tools.harness_tools7 import (  # noqa: E402
    js_probe_tool, kernel_node_check, log_digest, prereg_verify,
    receipt_sample, timeline_query, ui_round,
)


def _data(result):
    return json.loads(result.data) if isinstance(result.data, str) else {}


def test_ui_round_missing_params():
    assert not ui_round({}).ok
    assert not ui_round({"file": "x.js"}).ok


def test_ui_round_applies_edit_and_digests(tmp_path):
    f = tmp_path / "a.js"
    f.write_text("const x = 1;\n")
    digest = tmp_path / "digest.jsonl"
    r = ui_round({"file": str(f), "edits": [{"old": "const x = 1;", "new": "const x = 2;"}],
                  "digest_path": str(digest), "threads": "test"})
    assert r.ok, r.message
    assert "const x = 2;" in f.read_text()
    assert digest.is_file()


def test_js_probe_minimal(tmp_path):
    f = tmp_path / "m.js"
    f.write_text("function add(a, b) { return a + b; }\n")
    r = js_probe_tool({"files": [str(f)], "calls": [{"expr": "add(2, 3)", "label": "sum"}]})
    assert r.ok, r.message
    assert _data(r)["results"]["sum"] == 5


def test_kernel_node_check_shape():
    r = kernel_node_check({
        "topic": "sim_stock", "name": "zzz probe node for shape test 2026",
        "premise": "A completely unrelated short probe statement about nothing in particular."})
    assert r.ok, r.message
    d = _data(r)
    assert "would_block" in d and isinstance(d["conflicts"], list)
    for c in d["conflicts"]:
        assert "shared_tokens" in c and "suggestion" in c


def test_log_digest_counts_and_duplicates(tmp_path):
    f = tmp_path / "dump.md"
    row = ("| 2026-12-21T00:00:00+00:00 | 2020-07-06 | AAA | P2 | REJECT | "
           "N1_LOCK;A4_VOLUME_LIQUIDITY | 100.0 | 95.0 | 110.0 | BHEL/2020-07-06 |")
    row_pass = ("| 2026-12-21T00:01:00+00:00 | 2020-07-06 | BBB | P4 | PASS | "
                "| 50.0 | 48.0 | 60.0 | BHEL/2020-07-06 |")
    f.write_text("# dump\n\n| recorded_at | cursor | symbol | pattern | verdict | reasons | entry | inv | target | replaces |\n"
                 "|---|---|---|---|---|---|---|---|---|---|\n" + row + "\n" + row + "\n" + row_pass + "\n")
    r = log_digest({"path": str(f.relative_to(f.cwd())) if False else str(f)})
    assert r.ok, r.message
    d = _data(r)
    assert d["rows"] == 3
    assert d["by_verdict"] == {"REJECT": 2, "PASS": 1}
    assert d["top_reasons"][0]["code"] == "N1_LOCK"
    assert d["duplicates"]["keys_gt1"] == 1 and d["duplicates"]["max_repeat"] == 2


def test_prereg_verify_live_files():
    for rel in ("codebase/modules/stock_analyser/research/filter_trial_prereg.json",
                "codebase/modules/stock_analyser/research/filter_gaprisk_prereg.json"):
        if not os.path.exists(rel):
            continue
        r = prereg_verify({"prereg_path": rel})
        assert r.ok, r.message
        d = _data(r)
        assert d["ok"] is True and d["errors"] == [], (rel, d)


def test_receipt_sample_hash_and_rerun(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hello")
    r = receipt_sample({"files": [str(f)], "cmd": [sys.executable, "-c", "print('ok')"]})
    assert r.ok, r.message
    d = _data(r)
    assert d["verdict"] == "SAMPLED-OK" and d["rerun"]["match"] is True
    r2 = receipt_sample({"files": [str(tmp_path / "missing.txt")]})
    assert _data(r2)["verdict"] == "SAMPLED-FAIL"


def test_timeline_query_counts_only_real_data(tmp_path, monkeypatch):
    # H65 guard forbids opening live stores from tests: point the chunk DB at
    # tmp (compute-on-demand there) — bhav read stays via env override too.
    monkeypatch.setenv("PIE_TIMELINE_CHUNKS_DB", str(tmp_path / "chunks.db"))
    r = timeline_query({"date": "2020-07-06", "counts_only": True})
    assert r.ok, r.message
    d = _data(r)
    assert d["visible"] > 0 and d["source_used"]
