"""Harness tools batch 3 (2026-12-14, Batch 8 session-optimization pass).

Novel tools from the Batch 8 suggestions doc (agent_core README cross-check:
none duplicates an existing name):
- test_profile: per-file collected counts + durations (from the ci_local
  durations artifact) + FAST membership — replaces bespoke collect/durations
  parsing scripts.
- tree_hash: sorted-file sha256 manifest hash of a tree (engine-tree /
  frozen provenance), which artifact_digest (single-file) cannot express.
- gates_run: orchestrator gates job chain (submit -> worker --once ->
  status -> structured gates summary) with dedupe semantics made explicit.
- external_patch: exact-once edit under a registered external root
  (FireFlow/control-works) — the sanctioned replacement for shell patches
  against absolute paths the workspace tools reject.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent_core.tools.harness_tools import ROOT, _err, _ok


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------- test_profile

def _collect_counts(extra: List[str], timeout: int = 240) -> Dict[str, int]:
    p = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *extra],
        cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
    counts: Dict[str, int] = {}
    for ln in (p.stdout or "").splitlines():
        m = re.match(r"(tests/\S+\.py): (\d+)", ln)
        if m:
            counts[m.group(1)] = int(m.group(2))
    return counts


def _parse_durations(path: Path) -> Dict[str, float]:
    per: Dict[str, float] = {}
    rx = re.compile(r"\s*([\d.]+)s (?:call|setup|teardown)\s+(tests/(test_\S+\.py))::")
    for ln in path.read_text(errors="ignore").splitlines():
        m = rx.match(ln)
        if m:
            per[m.group(2)] = per.get(m.group(2), 0.0) + float(m.group(1))
    return per


def _fast_files() -> set:
    try:
        sys.path.insert(0, str(ROOT / "scripts" / "ops"))
        import ci_local  # noqa: WPS433 (module-level constant only)
        return set(ci_local.FAST_TESTS)
    except Exception:
        return set()


def test_profile(input_data=None):
    """Per-file test counts + durations + FAST-tier membership in one call.

    Durations come from the ci_local durations artifact
    (system_devpt_reports/sim_twn/ci_durations.txt, written by full/fast
    runs); without it, seconds are null and the hint says how to produce one.
    Use for suite-trim decisions instead of bespoke collect/parse scripts.
    """
    p = _params(input_data)
    top_n = int(p.get("top_n") or 20)
    try:
        counts = _collect_counts([])
    except Exception as e:
        return _err(f"collect failed: {e}")
    if not counts:
        return _err("collect returned no counts (pytest unavailable?)")
    try:
        slow_counts = _collect_counts(["-m", "slow"], timeout=120)
    except Exception:
        slow_counts = {}
    fast = _fast_files()
    art = ROOT / "system_devpt_reports/sim_twn/ci_durations.txt"
    seconds: Dict[str, float] = {}
    art_info = None
    if art.is_file():
        seconds = _parse_durations(art)
        try:
            age_h = round((time.time() - art.stat().st_mtime) / 3600, 1)
        except OSError:
            age_h = None
        art_info = {"path": _rel(art), "age_hours": age_h,
                    "files_with_durations": len(seconds)}
    rows = [{
        "file": f, "tests": c, "seconds": (round(seconds[f], 1) if f in seconds else None),
        "fast": f in fast, "slow_tests": slow_counts.get(f, 0),
    } for f, c in counts.items()]
    rows.sort(key=lambda r: (-(r["seconds"] or 0), -r["tests"]))
    return _ok({
        "total_tests": sum(counts.values()), "files": len(counts),
        "fast": {"files": len(fast & set(counts)),
                 "tests": sum(c for f, c in counts.items() if f in fast)},
        "slow": {"tests": sum(slow_counts.values()), "files": len(slow_counts)},
        "durations_artifact": art_info,
        "hint": (None if art_info else
                 "run ci_local --tier full once (it writes ci_durations.txt) "
                 "or: pytest -q -o addopts= -n 4 --dist loadfile -m 'not slow' "
                 "--durations=0 > system_devpt_reports/sim_twn/ci_durations.txt"),
        "top_files": rows[:top_n],
    })


# ---------------------------------------------------------------- test ledger status

def _age_hours(ts, now: datetime):
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return round((now - dt).total_seconds() / 3600.0, 2)
    except (TypeError, ValueError):
        return None


def _ledger_status_payload(max_age_days: float = 7.0) -> Dict[str, Any]:
    """Compact, bounded test_ledger + latest ci_local skipped_tests summary."""
    now = datetime.now(timezone.utc)
    sim = ROOT / "system_devpt_reports" / "sim_twn"
    ledger_path = sim / "test_ledger.json"
    try:
        ops = ROOT / "scripts" / "ops"
        if str(ops) not in sys.path:
            sys.path.insert(0, str(ops))
        import test_ledger
        led = test_ledger.load(ledger_path)
    except Exception:
        led = {"schema": None, "updated_at": None, "tests": {}, "ci": {}}
    tests = led.get("tests") or {}
    outcomes = {"passed": 0, "failed": 0, "skipped": 0}
    fresh = stale = 0
    for rec in tests.values():
        out = str((rec or {}).get("outcome") or "unknown")
        outcomes[out] = outcomes.get(out, 0) + 1
        age = _age_hours((rec or {}).get("last_run_at"), now)
        if age is not None and age <= max_age_days * 24.0:
            fresh += 1
        else:
            stale += 1
    ci_tiers = {}
    for tier, rec in list((led.get("ci") or {}).items())[:12]:
        rec = rec or {}
        skip_steps = {}
        for sname, step in (rec.get("steps") or {}).items():
            sk = (step or {}).get("skipped_tests") or []
            if sk:
                skip_steps[sname] = len(sk)
        ci_tiers[tier] = {
            "last_run_at": rec.get("last_run_at"),
            "age_hours": _age_hours(rec.get("last_run_at"), now),
            "overall": rec.get("overall"),
            "skipped_tests": sum(skip_steps.values()),
            "step_skips": skip_steps,
        }
    latest_items: List[Dict[str, Any]] = []
    latest_meta: Dict[str, Any] = {"record": None}
    records = sorted(sim.glob("ci_local_run*.json"),
                     key=lambda p: p.stat().st_mtime, reverse=True) \
        if sim.is_dir() else []
    for rp in records[:8]:
        try:
            rec = json.loads(rp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        items = []
        for step in rec.get("steps") or []:
            for sk in (step or {}).get("skipped_tests") or []:
                items.append({"test": str(sk.get("test")),
                              "reason": str(sk.get("reason"))})
        latest_meta = {"record": _rel(rp),
                       "generated_at": rec.get("generated_at"),
                       "tier": rec.get("tier"),
                       "count": len(items)}
        latest_items = items[:25]
        break
    return {
        "ledger": {
            "path": _rel(ledger_path),
            "exists": ledger_path.is_file(),
            "schema": led.get("schema"),
            "updated_at": led.get("updated_at"),
            "age_hours": _age_hours(led.get("updated_at"), now),
        },
        "max_age_days": max_age_days,
        "total_tests": len(tests),
        "outcomes": outcomes,
        "fresh": fresh,
        "stale": stale,
        "ci_tiers": ci_tiers,
        "latest_ci_record": latest_meta,
        "latest_skipped_tests": latest_items,
    }


def test_ledger_status(input_data=None):
    """Compact freshness status of test_ledger.json + latest skipped tests.

    Preflight before rerunning suites: per-test outcome/age counts, CI tier
    history, and the latest ci_local skipped_tests list (bounded). Tolerant of
    a missing or corrupt ledger.
    """
    p = _params(input_data)
    try:
        max_age = float(p.get("max_age_days", 7))
    except (TypeError, ValueError):
        max_age = 7.0
    return _ok(_ledger_status_payload(max_age))


# ---------------------------------------------------------------- tree_hash

def tree_hash(input_data=None):
    """Sorted-file sha256 manifest hash of a tree (e.g. engine ext/ provenance).

    Hashes relpath + per-file sha256 in sorted order — the recipe used for
    frozen/engine-tree attestations. artifact_digest is single-file only.
    """
    p = _params(input_data)
    if not p.get("path"):
        return _err("tree_hash needs path", "pass a workspace-relative directory")
    root = ROOT / str(p["path"])
    if not root.is_dir():
        return _err(f"not a directory: {root}")
    pattern = str(p.get("glob") or "*.py")
    h = hashlib.sha256()
    n = 0
    for f in sorted(root.rglob(pattern)):
        if "__pycache__" in f.parts or n >= 5000:
            continue
        h.update(str(f.relative_to(root)).encode() + b"\0"
                 + hashlib.sha256(f.read_bytes()).hexdigest().encode() + b"\n")
        n += 1
    return _ok({"path": _rel(root), "glob": pattern, "files": n,
                "sha256": h.hexdigest()})


# ---------------------------------------------------------------- gates_run

def _gates_summary() -> Dict[str, Any]:
    path = ROOT / "data/reports/gates.json"
    if not path.is_file():
        return {"error": "gates.json absent"}
    try:
        doc = json.loads(path.read_text())
    except ValueError:
        return {"error": "gates.json unreadable"}
    rows = doc.get("gates") or doc.get("rows") or doc
    if isinstance(rows, dict):
        rows = list(rows.values())
    out = []
    for g in rows:
        if isinstance(g, dict):
            out.append({"gate": g.get("name"), "status": g.get("status"),
                        "detail": str(g.get("detail") or "")[:160]})
    return {"stamp": doc.get("stamp"), "gates": out}


def _loads_json(text: str) -> Any:
    """Parse orchestrator JSON output (pretty multi-line or log-prefixed)."""
    text = (text or "").strip()
    try:
        return json.loads(text)
    except ValueError:
        i = text.find("{")
        if i < 0:
            raise
        obj, _ = json.JSONDecoder().raw_decode(text[i:])
        return obj


def gates_run(input_data=None):
    """Orchestrator gates job chain: submit -> worker --once -> status ->
    structured gates summary, in one call.

    Identical specs dedupe to the existing succeeded job (reported honestly
    as deduped, no rerun); pass force=true only for a mandated re-run (e.g.
    the ablation control). One heavy job at a time on this host.
    """
    p = _params(input_data)
    note = ("simulation model gates execute via orchestrator, not pytest; "
            "test_gate never skips them")
    if p.get("dry_run"):
        return _ok({"plan": ["submit gates job (dedupe unless force)",
                             "worker --once", "status", "summarize gates.json"],
                    "force": bool(p.get("force")),
                    "model_gates_note": note,
                    "test_ledger": _ledger_status_payload()})
    orch = [sys.executable, "scripts/ops/orchestrator.py"]
    submit = orch + ["submit", "--type", "gates", "--entrypoint",
                     "scripts/sim/engine/run_gates.py", "--arg", "@PY@",
                     "--arg", "scripts/sim/engine/run_gates.py"]
    if p.get("force"):
        submit.append("--force")
    _loads = _loads_json
    try:
        s = subprocess.run(submit, cwd=str(ROOT), capture_output=True,
                           text=True, timeout=120)
        info = _loads(s.stdout or "")
    except Exception as e:
        return _err(f"orchestrator submit failed: {e}")
    job_id = info.get("job_id")
    ran = False
    if info.get("state") != "succeeded":
        w = subprocess.run(orch + ["worker", "--once"], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=900)
        ran = True
        try:
            winfo = _loads(w.stdout or "")
        except Exception:
            winfo = {"state": "unknown", "raw": (w.stdout or "")[-200:]}
    else:
        winfo = {"state": "succeeded", "deduped": True}
    return _ok({"job_id": job_id, "deduped": bool(info.get("deduped")),
                "worker_ran": ran, "worker": winfo,
                "gates": _gates_summary(),
                "model_gates_note": note,
                "test_ledger": _ledger_status_payload()})


# ---------------------------------------------------------------- external_patch

_DENY_BASENAMES = {"ToDo.md", "name_ideas.md"}


def _external_roots() -> List[Path]:
    roots: List[Path] = []
    try:
        sys.path.insert(0, str(ROOT / "codebase"))
        from paths import fireflow  # noqa: WPS433
        ff = fireflow()
        if ff is not None:
            roots.append(Path(ff))
    except Exception:
        pass
    for cand in (ROOT.parent / "reddit-clone", ROOT.parent / "control-works"):
        if cand.is_dir() and cand not in roots:
            roots.append(cand)
    return roots


def external_patch(input_data=None):
    """Exact-once edit under a registered external root (FireFlow /
    control-works). Workspace read/edit tools reject outside-root paths;
    this is the sanctioned replacement for shell patches. Path-checked
    against the resolver roots; personal files (ToDo.md, name_ideas.md)
    are denied. dry_run validates only."""
    p = _params(input_data)
    raw = str(p.get("path") or "")
    old, new = str(p.get("old_string") or ""), str(p.get("new_string") or "")
    if not raw or not old or new == old:
        return _err("external_patch needs path + old_string != new_string")
    target = Path(raw).expanduser().resolve()
    if target.name in _DENY_BASENAMES:
        return _err(f"denied personal file: {target.name}")
    roots = _external_roots()
    root = next((r for r in roots if str(target).startswith(str(r.resolve()) + "/")), None)
    if root is None:
        return _err(f"path outside registered external roots: {target}",
                    f"roots: {[str(r) for r in roots]}")
    if not target.is_file():
        return _err(f"not found: {target}")
    text = target.read_text(encoding="utf-8")
    n = text.count(old)
    if n != 1:
        return _err(f"old_string occurs {n} times (need exactly 1) in {target.name}")
    dry = bool(p.get("dry_run"))
    if not dry:
        target.write_text(text.replace(old, new, 1), encoding="utf-8")
    return _ok({"path": str(target), "root": str(root), "written": not dry,
                "replacements": 1})
