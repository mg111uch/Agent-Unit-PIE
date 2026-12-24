"""H60 Imp 1: ci_local tiers select steps without running them (fakes)."""
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow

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


def test_delta_tier_runs_affected_not_tiers(monkeypatch):
    monkeypatch.setattr(ci_local, "_run", _fake)
    monkeypatch.setattr(ci_local, "_step", _fake)
    monkeypatch.setattr(ci_local, "_kernel_step",
                        lambda env: {"name": "kernel smoke", "cmd": "x", "rc": 0,
                                     "status": "pass", "duration_s": 0.0, "summary": "fake"})
    monkeypatch.setattr(ci_local, "_path_check", lambda: (0, "ok"))
    monkeypatch.setattr(ci_local, "_prev_steps", lambda: ({}, None))
    monkeypatch.setattr(ci_local, "_commit", lambda: "test")
    monkeypatch.setattr(ci_local, "_fireflow_step", lambda env: None)
    rec = ci_local.run_all("delta", changed=["codebase/paths.py"])
    names = [s["name"] for s in rec["steps"]]
    assert "delta affected tests" in names
    assert "architecture as-built check" in names
    assert not any("fast tier" in n or "full not-slow" in n for n in names)


def test_affected_tests_mapping(tmp_path):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_alpha.py").write_text("from wombat import thing\n\ndef test_wombat():\n    pass\n")
    (tests / "test_beta.py").write_text("def test_other():\n    pass\n")
    hits = ci_local._affected_tests(["codebase/wombat.py"], root=tmp_path)
    assert hits == ["tests/test_alpha.py"]
    assert ci_local._affected_tests(["tests/test_beta.py"], root=tmp_path) == \
        ["tests/test_beta.py"]
    assert ci_local._affected_tests([], root=tmp_path) == []
