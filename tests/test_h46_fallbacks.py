"""H46 G8: silent fallbacks are counted and visible, not swallowed."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from kernel.utils import fallbacks  # noqa: E402
from kernel.durability import fallback_stats  # noqa: E402

INSTRUMENTED = (
    "kernel/persistence/db.py",
    "kernel/kernel_bus.py",
    "kernel/memory/memory_engine.py",
    "kernel/hypothesis/hypothesis_engine.py",
)


def test_bump_counts_and_keeps_last_reason():
    fallbacks.reset()
    fallbacks.bump("site.a", "first time")
    fallbacks.bump("site.a", "second time")
    snap = fallbacks.snapshot()
    assert snap["counts"]["site.a"] == 2
    assert snap["reasons"]["site.a"] == "second time"
    fallbacks.reset()


def test_durability_fallback_stats_surfaces_counts():
    fallbacks.reset()
    fallbacks.bump("t.site", "boom")
    stats = fallback_stats()
    assert stats["counts"]["t.site"] == 1
    assert stats["total"] >= 1
    fallbacks.reset()


def test_durability_report_surfaces_fallback_issue(monkeypatch):
    import kernel.durability as dur
    fallbacks.reset()
    fallbacks.bump("t.report", "kaboom")
    monkeypatch.setattr(dur, "store_paths", lambda: [])
    monkeypatch.setattr(dur, "backup_status", lambda outdir=None: {
        "stale": False, "drill_stale": False, "off_machine": "SATISFIED test"})
    monkeypatch.setattr(dur, "embedding_status", lambda: {"status": "available"})
    rep = dur.report()
    assert any("silent fallback t.report x1" in i for i in rep["issues"])
    assert rep["fallbacks"]["counts"]["t.report"] == 1
    fallbacks.reset()


def test_top_sites_are_instrumented():
    for rel in INSTRUMENTED:
        text = (ROOT / "codebase" / rel).read_text(encoding="utf-8")
        assert "fallbacks import bump" in text, f"{rel} still swallows a fallback"


def test_sf_register_no_longer_lists_instrumented_sites_as_open():
    register = (ROOT / "system_devpt_reports" / "silent_fallbacks.md").read_text()
    for sf in ("SF-06", "SF-07", "SF-08", "SF-09"):
        line = next(ln for ln in register.splitlines() if ln.startswith(f"| {sf} |"))
        assert "OPEN" not in line, f"{sf} should be triaged"
