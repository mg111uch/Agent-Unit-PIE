"""H60 Imp 3: ci_local step fingerprints + cache reuse (negative controls)."""
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import ci_local  # noqa: E402


def _fake_run(name, cmd, env):
    return {"name": name, "cmd": " ".join(cmd[:2]), "rc": 0, "status": "pass",
            "duration_s": 0.1, "summary": "ran"}


def _setup(tmp_path, monkeypatch):
    (tmp_path / "in").mkdir(parents=True)
    (tmp_path / "in" / "a.txt").write_text("one\n")
    monkeypatch.setattr(ci_local, "_run", _fake_run)
    return tmp_path


def test_fingerprint_changes_with_content(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("one\n")
    fp1 = ci_local._fingerprint([p], tmp_path)
    p.write_text("two\n")
    assert ci_local._fingerprint([p], tmp_path) != fp1


def test_cached_step_reused_when_inputs_unchanged(tmp_path, monkeypatch):
    ws = _setup(tmp_path, monkeypatch)
    fp = ci_local._fingerprint(ci_local._input_paths(("in",), ws), ws)
    now = datetime.now(timezone.utc).isoformat()
    prev = {"stepX": {"status": "pass", "fingerprint": fp}}
    called = []
    monkeypatch.setattr(ci_local, "_run", lambda *a: called.append(a) or _fake_run(*a))
    r = ci_local._step("stepX", ["x"], {}, ("in",), prev, now, root=ws)
    assert r["cached"] is True and r["status"] == "pass" and not called


def test_cache_miss_after_input_change(tmp_path, monkeypatch):
    ws = _setup(tmp_path, monkeypatch)
    fp = ci_local._fingerprint(ci_local._input_paths(("in",), ws), ws)
    now = datetime.now(timezone.utc).isoformat()
    prev = {"stepX": {"status": "pass", "fingerprint": fp}}
    (ws / "in" / "a.txt").write_text("changed\n")
    r = ci_local._step("stepX", ["x"], {}, ("in",), prev, now, root=ws)
    assert not r.get("cached") and r["status"] == "pass"


def test_failed_prev_never_cached(tmp_path, monkeypatch):
    ws = _setup(tmp_path, monkeypatch)
    fp = ci_local._fingerprint(ci_local._input_paths(("in",), ws), ws)
    now = datetime.now(timezone.utc).isoformat()
    prev = {"stepX": {"status": "fail", "fingerprint": fp}}
    r = ci_local._step("stepX", ["x"], {}, ("in",), prev, now, root=ws)
    assert not r.get("cached")


def _fresh_record(ws, age_h=0):
    import json as _json
    from datetime import timedelta
    (ws / "scripts" / "sim" / "earth").mkdir(parents=True, exist_ok=True)
    (ws / "scripts" / "sim" / "earth" / "x.py").write_text("x=1\n")
    cci = ci_local._fingerprint(ci_local._input_paths(ci_local.CCI_INPUTS, ws), ws)
    fast = ci_local._fingerprint(ci_local._input_paths(ci_local.FAST_INPUTS, ws), ws)
    at = (datetime.now(timezone.utc) - timedelta(hours=age_h)).isoformat()
    full = ci_local._fingerprint(ci_local._input_paths(ci_local.FULL_INPUTS, ws), ws)
    steps = [{"name": n, "status": "pass", "fingerprint": f} for n, f in (
        ("CCI report + licence validation (H49 J2/J8)", cci),
        ("CCI v1.1 method + byte check (H53)", cci),
        ("fast tier (core sim guard suite)", fast),
        ("full not-slow suite", full))]
    rec = ws / "ci.json"
    rec.write_text(_json.dumps({"generated_at": at, "overall": "pass",
                                 "failed": [], "steps": steps}))
    return rec


def test_check_fresh_reusable_then_stale_on_change(tmp_path):
    ws = tmp_path
    rec = _fresh_record(ws)
    assert ci_local.check_fresh(24.0, root=ws, out=rec)["reusable_as_baseline"]
    (ws / "scripts" / "sim" / "earth" / "x.py").write_text("x=2\n")
    assert not ci_local.check_fresh(24.0, root=ws, out=rec)["reusable_as_baseline"]


def test_check_fresh_rejects_old_record(tmp_path):
    rec = _fresh_record(tmp_path, age_h=48)
    r = ci_local.check_fresh(24.0, root=tmp_path, out=rec)
    assert not r["reusable_as_baseline"] and any("age" in x for x in r["reasons"])


def test_no_cache_env_forces_run(tmp_path, monkeypatch):
    ws = _setup(tmp_path, monkeypatch)
    monkeypatch.setenv("PIE_CI_NO_CACHE", "1")
    fp = ci_local._fingerprint(ci_local._input_paths(("in",), ws), ws)
    now = datetime.now(timezone.utc).isoformat()
    prev = {"stepX": {"status": "pass", "fingerprint": fp}}
    r = ci_local._step("stepX", ["x"], {}, ("in",), prev, now, root=ws)
    assert not r.get("cached")
