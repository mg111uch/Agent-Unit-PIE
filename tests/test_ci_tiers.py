"""H60 Imp 1: ci_local tiers select steps without running them (fakes)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import ci_local  # noqa: E402


def _fake(name, cmd, env, *a):
    return {"name": name, "cmd": "x", "rc": 0, "status": "pass",
            "duration_s": 0.0, "summary": "fake"}


def _names(monkeypatch, tier):
    monkeypatch.setattr(ci_local, "_run", _fake)
    monkeypatch.setattr(ci_local, "_step", _fake)
    monkeypatch.setattr(ci_local, "_kernel_step",
                        lambda env: {"name": "kernel smoke", "cmd": "x", "rc": 0,
                                     "status": "pass", "duration_s": 0.0, "summary": "fake"})
    monkeypatch.setattr(ci_local, "_path_check", lambda: (0, "ok"))
    monkeypatch.setattr(ci_local, "_prev_steps", lambda: ({}, None))
    monkeypatch.setattr(ci_local, "_commit", lambda: "test")
    rec = ci_local.run_all(tier)
    assert rec["tier"] == tier
    return [s["name"] for s in rec["steps"]]


def test_smoke_tier_excludes_slow_steps(monkeypatch):
    names = _names(monkeypatch, "smoke")
    assert not any("CCI" in n or "fast tier" in n or "full" in n for n in names)
    assert "store coverage guard (H60)" in names


def test_fast_tier_is_historical_default(monkeypatch):
    names = _names(monkeypatch, "fast")
    assert any("fast tier" in n for n in names) and not any("full" in n for n in names)


def test_full_tier_adds_not_slow_suite(monkeypatch):
    names = _names(monkeypatch, "full")
    assert "full not-slow suite" in names and any("fast tier" in n for n in names)
