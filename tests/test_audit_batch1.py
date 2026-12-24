"""Batch-1 audit tooling: verify_bundle, round_digest, js_probe, split_preflight,
prereg_supersede, backtest_stats, delegation_prompt and the screener cache hook."""

import json
import os
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "codebase" / "modules" / "stock_analyser"))

import backtest_stats  # noqa: E402
import delegation_prompt  # noqa: E402
import js_probe  # noqa: E402
import prereg_supersede  # noqa: E402
import round_digest  # noqa: E402
import split_preflight  # noqa: E402
import verify_bundle  # noqa: E402
from research import manual_screen  # noqa: E402


# --- verify_bundle ----------------------------------------------------
def test_verify_bundle_pass_and_fail(tmp_path):
    js = tmp_path / "ok.js"
    js.write_text("const a = 1;\n")
    data = tmp_path / "data.txt"
    data.write_text("foo\nfoo\nbar\n")
    spec = {"node_check": [str(js)],
            "grep_counts": [{"pattern": "^foo$", "path": str(data), "expect": 2}]}
    receipt = verify_bundle.build_receipt(spec)
    assert receipt["ok"] is True
    assert [c["status"] for c in receipt["checks"]] == ["pass", "pass"]
    assert len(receipt["sha256_of_spec"]) == 64

    bad = verify_bundle.build_receipt(
        {"grep_counts": [{"pattern": "^foo$", "path": str(data), "expect": 3}]})
    assert bad["ok"] is False
    assert bad["checks"][0]["detail"] == "count=2 expect=3"


# --- round_digest -----------------------------------------------------
def test_round_digest_append_and_tail(tmp_path, capsys):
    path = tmp_path / "digest.jsonl"
    target = tmp_path / "changed.js"
    target.write_text("x")
    entry = round_digest.append_entry(path, [str(target)], tests="3 passed", threads="next: y")
    assert entry["files"][0]["sha16"] and len(entry["files"][0]["sha16"]) == 16
    tail = round_digest.tail_entries(path, 5)
    assert tail[0]["tests"] == "3 passed" and tail[0]["threads"] == "next: y"

    assert round_digest.main(["tail", "--path", str(tmp_path / "absent.jsonl")]) == 0
    assert "no round digest yet" in capsys.readouterr().out


# --- js_probe ---------------------------------------------------------
def test_js_probe_paper_chart_helpers():
    pan = ROOT / "codebase/frontend/stock_paper/paper_pan.js"
    spec = {
        "files": [str(pan)],
        "stubs": "var num = (v, d = 0) => (v == null ? '—' : Number(v).toFixed(d));",
        "calls": [
            {"label": "ohlc", "expr": "barInfoLines({date:'2020-01-07',open:37.15,high:38.70,"
                                      "low:37.15,close:37.80,qty:1316479,deliv_per:36.6,"
                                      "turnover_lacs:498.7}, 37.05).ohlc"},
            {"label": "slice", "expr": "sliceView(Array.from({length:20},(_,i)=>i), {start:5, count:12}).rows"},
        ],
    }
    out = js_probe.probe(spec)
    assert out["ok"] is True, out
    assert "+2.02%" in out["results"]["ohlc"]
    assert out["results"]["slice"] == list(range(5, 17))


# --- split_preflight --------------------------------------------------
def test_split_preflight_pass_and_missing(tmp_path):
    original = tmp_path / "orig.js"
    original.write_text("A\nB\nC\nD\n")
    p1, p2 = tmp_path / "p1.js", tmp_path / "p2.js"
    p1.write_text("A\nB\n")
    p2.write_text("C\nD\n")
    assert split_preflight.preflight(original, [p1, p2])["ok"] is True

    p2.write_text("C\n")
    verdict = split_preflight.preflight(original, [p1, p2])
    assert verdict["ok"] is False
    assert verdict["missing"] == 1


def test_split_preflight_duplicate_names(tmp_path):
    original = tmp_path / "orig.js"
    original.write_text("function f() {}\nfunction g() {}\n")
    p1, p2 = tmp_path / "p1.js", tmp_path / "p2.js"
    p1.write_text("function f() {}\n")
    p2.write_text("function f() {}\nfunction g() {}\n")
    assert split_preflight.preflight(original, [p1, p2])["dup_names"] == ["f"]


# --- prereg_supersede -------------------------------------------------
def test_prereg_supersede_and_refuse(tmp_path):
    path = tmp_path / "prereg.json"
    path.write_text('{"a": 1}')
    out = prereg_supersede.supersede(path, "test", today=date(2026, 12, 20))
    assert not path.exists()
    assert Path(out["copied_to"]).name == "prereg_superseded_20261220.json"
    assert json.loads(Path(out["copied_to"]).read_text()) == {"a": 1}
    with pytest.raises(SystemExit):
        prereg_supersede.supersede(path, "again", today=date(2026, 12, 20))


def test_prereg_diff(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text('{"x": 1, "y": 2}')
    b.write_text('{"x": 1, "y": 3}')
    assert prereg_supersede.diff_preregs(a, b) == {"y": {"a": 2, "b": 3}}


# --- backtest_stats ---------------------------------------------------
def test_backtest_stats_classifies_and_filters(tmp_path):
    trials = tmp_path / "trials.jsonl"
    lines = [
        {"ts": "t1", "params_sha": "aaa", "patterns": {"P1": {"n": 1, "exp_net46": 2, "placebo_p": 0.5}}},
        {"ts": "t2", "params_sha": "bbb", "patterns": ["P1"], "results": {"P1": {"n": 3, "exp_net46": 4, "placebo_p": 0.1}}},
        {"ts": "t3", "trial_type": "trial2", "params_sha": "ccc", "results": {"P5": {"n": 5, "exp_net46": -1, "pass": False}}},
    ]
    trials.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    assert [backtest_stats.classify(x) for x in lines] == ["base", "base", "trial2"]
    assert len(backtest_stats.load(trials, sha="bb")) == 1
    assert len(backtest_stats.load(trials, kind="trial2")) == 1
    text = backtest_stats.render(backtest_stats.load(trials))
    assert "P5 n=5" in text and "P1 n=1" in text


# --- delegation_prompt ------------------------------------------------
def test_delegation_prompt_renders_and_validates(tmp_path):
    spec = {"title": "Do X", "context_files": ["a.py"], "owned_files": ["b.py"],
            "constraints": ["read-only"], "verify_cmds": ["pytest -q"],
            "end_marker": "TURN COMPLETE X"}
    text = delegation_prompt.render(spec)
    for needle in ("# Task: Do X", "## Context (read first)", "## Owned files (ONLY",
                   "## Verify (exact commands)", "TURN COMPLETE X"):
        assert needle in text
    assert delegation_prompt.validate({"title": "x"}) == "missing required field(s): owned_files, end_marker"
    path = tmp_path / "spec.json"
    path.write_text(json.dumps({"title": "x"}))
    assert delegation_prompt.main(["--spec", str(path)]) == 2


# --- manual_screen cache hook ----------------------------------------
def test_screen_cache_hit_and_mtime_invalidation(tmp_path, monkeypatch):
    db = tmp_path / "b.db"
    db.write_text("x")
    calls = []

    def fake_load(_db):
        calls.append(1)
        return pd.DataFrame({
            "symbol": ["AAA"] * 25,
            "date": pd.bdate_range("2026-01-01", periods=25),
            "open": [100.0] * 25, "high": [101.0] * 25,
            "low": [99.0] * 25, "close": [100.0] * 25,
            "qty": [1000.0] * 25, "turnover_lacs": [1000.0] * 25,
        })

    monkeypatch.setattr(manual_screen, "load_bhav", fake_load)
    cache = tmp_path / "cache"
    first = manual_screen.screen(str(db), asof="2026-02-01", universe="all", cache_dir=str(cache))
    second = manual_screen.screen(str(db), asof="2026-02-01", universe="all", cache_dir=str(cache))
    assert first == second and len(calls) == 1
    assert list(cache.glob("*.json"))
    os.utime(db, (1, 1))  # mtime change invalidates
    manual_screen.screen(str(db), asof="2026-02-01", universe="all", cache_dir=str(cache))
    assert len(calls) == 2
