#!/usr/bin/env python3
"""Generate the measured state brief (H46). Read-only; deterministic apart from timestamps.

    conda run -n myenv python scripts/dev/state_brief.py
    conda run -n myenv python scripts/dev/state_brief.py --json

Writes `generated_reports/state_brief.{json,md}`. Every value carries
`measured_at` + `source`. A probe that cannot run renders `unknown` with a
reason — never zero, never OK. Measurement must never mutate live state.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "codebase", ROOT / "codebase" / "modules",
           ROOT / "scripts" / "dev"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

DECISIONS = ROOT / "system_devpt_reports" / "sim_twn" / "decisions.json"
CI_RECORD = ROOT / "system_devpt_reports" / "sim_twn" / "ci_local_run.json"
FF_AUDIT = ROOT / "system_devpt_reports" / "sim_twn" / "ff_audit_summary.json"
FF_RISKS = ROOT / "system_devpt_reports" / "sim_twn" / "fireflow_accepted_risks.json"
CI_SLOW = ROOT / "system_devpt_reports" / "sim_twn" / "ci_slow_run.json"
FF_SUITES = ROOT / "system_devpt_reports" / "sim_twn" / "ff_suite_result.json"
PLAN = ROOT / "system_devpt_reports" / "sim_twn" / "PLAN_STATE.md"
REHEARSAL_MAP = ROOT / "system_devpt_reports" / "sim_twn" / "boundary_map.json"
CROSS_PROCESS = ROOT / "system_devpt_reports" / "sim_twn" / "cross_process_result.json"
SILENT = ROOT / "system_devpt_reports" / "silent_fallbacks.md"
CCI_JSON = ROOT / "data" / "reports" / "capability_index.json"
OUT_JSON = ROOT / "generated_reports" / "state_brief.json"
OUT_MD = ROOT / "generated_reports" / "state_brief.md"


# --- measurement helpers -----------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _m(value, source: str) -> dict:
    return {"value": value, "source": source, "measured_at": _now()}


def _unknown(source: str, reason: str) -> dict:
    return {"value": None, "status": "unknown", "reason": reason,
            "source": source, "measured_at": _now()}


def _probe(source: str, fn):
    try:
        return _m(fn(), source)
    except Exception as e:  # a failed probe is unknown, never a fake zero
        return _unknown(source, f"{type(e).__name__}: {e}")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ci_step(fragment: str) -> dict:
    rec = _read_json(CI_RECORD)
    for step in rec.get("steps", []):
        if fragment in step.get("name", ""):
            return {"status": step["status"], "rc": step["rc"],
                    "duration_s": step.get("duration_s"),
                    "summary": step.get("summary"), "recorded_at": rec.get("generated_at")}
    raise KeyError(f"no CI step matching {fragment!r}")


def _ci_summary() -> dict:
    rec = _read_json(CI_RECORD)
    return {"overall": rec.get("overall"), "commit": rec.get("commit"),
            "recorded_at": rec.get("generated_at"),
            "steps": len(rec.get("steps", [])), "failed": rec.get("failed"),
            "skipped": rec.get("skipped")}


# --- section probes ----------------------------------------------------------

def _econ_rows(table: str) -> list:
    """Read-only economy rows; a missing table means zero rows, not a write."""
    data = Path(os.environ.get("PIE_DATA_ROOT", str(ROOT / "data")))
    path = data / "economy.db"
    if not path.exists():
        raise FileNotFoundError(f"no economy.db at {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        names = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if table not in names:
            return []
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(f"SELECT * FROM {table}").fetchall()]
    finally:
        con.close()


def _approval_counts() -> dict:
    rows = _econ_rows("approvals")
    pending = ("pending", "proposed", "open")
    return {"total": len(rows),
            "pending": sum(1 for r in rows
                           if str(r.get("status", "")).lower() in pending)}


def _provenance_mix() -> dict:
    rows = _econ_rows("prospects")
    mix: dict = {}
    for r in rows:
        src = r.get("source") or r.get("source_type") or "unknown"
        mix[str(src)] = mix.get(str(src), 0) + 1
    return {"total": len(rows), "by_source": mix}


def _fireflow_db() -> Path | None:
    # H66: single resolver (paths.fireflow_db covers FIREFLOW_DB override,
    # FIREFLOW_DIR/FIREFLOW_ROOT aliases and the sibling-repo default).
    from paths import fireflow_db
    return fireflow_db()


def _revenue_preflight(db_path: Path | None = None) -> dict:
    """Read the stored H42 preflight result; statuses only, never evidence text."""
    db_path = db_path or _fireflow_db()
    if db_path is None:
        from paths import fireflow_status
        raise RuntimeError(
            f"FireFlow unresolved: {fireflow_status()['reason']}")
    if not Path(db_path).exists():
        raise FileNotFoundError(f"preflight DB missing: {db_path}")
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
    try:
        row = con.execute(
            "SELECT last_preflight_at, last_preflight_ok, last_preflight_hash, "
            "last_preflight_snapshot FROM outreach_policy WHERE id = 1").fetchone()
    finally:
        con.close()
    if not row:
        raise RuntimeError("outreach_policy row missing")
    at, ok, digest, snapshot = row
    if not snapshot:
        raise RuntimeError("no stored preflight snapshot (run GET /api/outreach/preflight)")
    report = json.loads(snapshot)
    checks = report.get("checks") or {}
    items = {name: (c or {}).get("status", "unknown") for name, c in checks.items()}
    if not items:
        raise RuntimeError("stored preflight has no checks")
    return {"checked_at": at, "ok": bool(ok), "hash": digest, "items": items,
            "failures": report.get("failures"), "unknowns": report.get("unknowns")}


_DOC_CODE_ROOTS = {
    "agent_core": ["codebase/agent_core"],
    "codebase_atlas": ["codebase/modules/codebase_atlas"],
    "debate_argu": ["codebase/modules/argu_god"],
    "digital_twins": ["codebase/modules/digital_twins"],
    "economy": ["codebase/modules/economy"],
    "frontend": ["codebase/frontend"],
    "kernel": ["codebase/kernel", "codebase/development"],
    "populaDyn_simu": ["codebase/modules/simulators/popula_dyn"],
    "stock_analyser": ["codebase/modules/stock_analyser"],
}
_CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx"}


def _newest_code(root: Path) -> float:
    newest = 0.0
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in _CODE_SUFFIXES:
            continue
        if "__pycache__" in path.parts or "node_modules" in path.parts:
            continue
        newest = max(newest, path.stat().st_mtime)
    return newest


def _doc_freshness(reports_dir: Path | None = None,
                   roots: dict | None = None) -> dict:
    """Classify status docs (generated/hybrid/narrative) and list those whose
    effective freshness stamp predates their code root's newest file.

    H78: a generated block is fresh only when its generator ran after the last
    input change. `render_status.py` writes `<!-- generated-status: DATE -->`;
    the human `_Last verified_` stamp is kept separately.
    """
    reports_dir = reports_dir or (ROOT / "system_devpt_reports")
    roots = roots or _DOC_CODE_ROOTS
    docs = sorted(reports_dir.glob("*/status.md"))
    if not docs:
        raise RuntimeError(f"no status docs under {reports_dir}")
    stale, current, unmapped, classes = [], 0, [], {"generated": 0,
                                                    "hybrid": 0, "narrative": 0}
    for doc in docs:
        rel = str(doc.relative_to(reports_dir.parent))
        text = doc.read_text(encoding="utf-8", errors="replace")
        stamp = re.search(r"_Last verified:\s*(\d{4}-\d{2}-\d{2})_", text)
        gen = re.search(r"<!-- generated-status:\s*(\d{4}-\d{2}-\d{2}) -->", text)
        key = doc.parent.name
        if not stamp and not gen:
            unmapped.append({"doc": rel, "reason": "no _Last verified_ stamp"})
            continue
        if key not in roots:
            unmapped.append({"doc": rel, "reason": "no code-root mapping"})
            continue
        generated = [datetime.strptime(g, "%Y-%m-%d").date()
                     for g in ((stamp.group(1) if stamp else None),
                               (gen.group(1) if gen else None)) if g]
        verified = max(generated)
        cls = ("generated" if gen and not stamp else
               "hybrid" if gen else "narrative")
        classes[cls] += 1
        newest = max((_newest_code(ROOT / r) for r in roots[key]), default=0.0)
        if not newest:
            unmapped.append({"doc": rel, "reason": "code root missing/empty"})
            continue
        changed = datetime.fromtimestamp(newest, timezone.utc).date()
        if changed > verified:
            stale.append({"doc": rel, "class": cls,
                          "last_verified": str(verified),
                          "generated_at": gen.group(1) if gen else None,
                          "code_changed": str(changed)})
        else:
            current += 1
    return {"stale": stale, "current": current, "unmapped": unmapped,
            "classes": classes}


def sec_revenue() -> dict:
    from modules.economy import pilot_funnel
    rep = pilot_funnel.build()
    src = "economy.db:funnel_report.build"
    return {
        "funnel_stages": _m({k: v["value"] for k, v in rep["stages"].items()}, src),
        "funnel_origin": _m({k: (v.get("origins") or {})
                             for k, v in rep["stages"].items()}, src),
        "time_to_first_revenue": _m(rep["time_to_first_revenue"], src),
        "missing_stages": _m(rep["missing"], src),
        "fireflow_connected": _m(rep["fireflow_connected"], src),
        "provenance_mix": _probe("economy.db:prospects", _provenance_mix),
        "approvals": _probe("economy.db:approvals", _approval_counts),
        "outreach_mode": _m(os.environ.get("OUTREACH_MODE", "sink"),
                            "env OUTREACH_MODE (default sink)"),
        "preflight": _probe("fireflow.db:outreach_policy.last_preflight_snapshot",
                            _revenue_preflight),
    }


def _eval_harness() -> dict:
    from development.eval_harness import run_all
    out = run_all()
    return {"passed": out["passed"], "total": out["total"],
            "failed": [r["name"] for r in out["results"] if not r["pass"]]}


def sec_kernel() -> dict:
    out: dict = {}
    try:
        from argu_god.engine import topic_store
        from kernel import doctor
        d = doctor.build_report(topic_store)
        reason = None
    except Exception as e:
        d, reason = None, f"{type(e).__name__}: {e}"
    if d is None:
        for key in ("registry_counts", "doctor_warnings", "db_integrity",
                    "embedding", "fallback_counters"):
            out[key] = _unknown("kernel.doctor.build_report", reason)
    else:
        dur = d.get("durability") or {}
        out["registry_counts"] = _m((d.get("capability_registry") or {}).get("counts"),
                                    "kernel.doctor.build_report")
        out["doctor_warnings"] = _m(d.get("issues") or [], "kernel.doctor.build_report")
        out["db_integrity"] = _m(d.get("db_integrity"), "kernel.doctor.build_report")
        out["embedding"] = _m(dur.get("embedding"), "kernel.doctor.build_report")
        out["fallback_counters"] = _m(dur.get("fallbacks"), "kernel.doctor.build_report")
    out["eval_harness"] = _probe("development.eval_harness.run_all", _eval_harness)
    out["smoke"] = _probe("ci_local_run.json:kernel smoke",
                          lambda: _ci_step("kernel smoke"))
    return out


def _freeze() -> dict:
    from scripts.ops import freeze_manifest as fm
    diff = fm.check()
    status = "drift" if (diff["changed"] or diff["missing"]) else "ok"
    return {"status": status, **diff}


def _audit_chain() -> dict:
    """H77: per-store hash-chain status for human-decision records."""
    from modules.economy import integrity
    report = integrity.verify()
    return {store: {k: v[k] for k in ("status", "rows", "linked",
                                      "legacy_unlinked", "broken", "missing")}
            for store, v in report.items()}


def _healthcheck() -> dict:
    cmd = [sys.executable, str(ROOT / "scripts" / "ops" / "healthcheck.py"), "--json"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"{type(e).__name__}: {e}")
    data = json.loads(p.stdout) if p.stdout.strip().startswith("{") else None
    if data is None:
        raise RuntimeError(f"no JSON (rc={p.returncode}): {(p.stderr or '').strip()[-200:]}")
    return {"rc": p.returncode, **data}


def _store_coverage() -> dict:
    cmd = [sys.executable, str(ROOT / "scripts" / "ops" / "store_coverage.py"),
           "--check", "--json"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    data = json.loads(p.stdout) if p.stdout.strip().startswith("{") else None
    if data is None:
        raise RuntimeError(f"no JSON (rc={p.returncode}): {(p.stderr or '').strip()[-200:]}")
    snaps = sorted((ROOT / "data" / "backups").glob("*-workspace-manifest.json"))
    snap = {}
    if snaps:
        m = json.loads(snaps[-1].read_text(encoding="utf-8"))
        import time as _time
        snap = {"manifest": snaps[-1].name, "changed_files": m.get("changed_files"),
                "age_hours": round((_time.time() - snaps[-1].stat().st_mtime) / 3600.0, 1)}
    return {"ok": data["ok"], "coverage_pct": data["coverage_pct_authoritative_in_latest_backup"],
            "gaps": data["gaps"], "latest_manifest": data["latest_backup_manifest"],
            "workspace_snapshot": snap}


def sec_ops() -> dict:
    from kernel.durability import report as durability_report
    dur = durability_report()
    src = "kernel.durability.report"
    return {
        "store_coverage": _probe("scripts/ops/store_coverage.py --check", _store_coverage),
        "backup": _m(dur.get("backup"), src),
        "integrity": _m({k: v.get("ok") for k, v in (dur.get("stores") or {}).items()}, src),
        "missing_stores": _m(dur.get("missing"), src),
        "durability_issues": _m(dur.get("issues"), src),
        "ci": _probe("ci_local_run.json", _ci_summary),
        "freeze_guard": _probe("scripts/ops/freeze_manifest.py:check", _freeze),
        "audit_chain": _probe("economy.db:integrity_chain (H77)", _audit_chain),
        "healthcheck": _probe("scripts/ops/healthcheck.py --json", _healthcheck),
    }


def _ff_accepted_risks() -> dict:
    # H76/SEC-01: register coverage summary (guard is check_ff_accepted_risks.py).
    reg = _read_json(FF_RISKS) or {}
    entries = reg.get("entries") or []
    if not entries:
        raise FileNotFoundError("fireflow_accepted_risks.json has no entries")
    by_sev: dict = {}
    for e in entries:
        by_sev[e.get("severity", "?")] = by_sev.get(e.get("severity", "?"), 0) + 1
    return {"measured_at": reg.get("measured_at"), "entries": len(entries),
            "by_severity": by_sev,
            "prod_critical": [f"{e['project']}:{e['package']}" for e in entries
                              if e.get("severity") == "critical" and e.get("prod")],
            "oldest_expiry": min(str(e.get("expiry")) for e in entries
                                  if e.get("expiry"))}


def _accepted_risks() -> list:
    dec = _read_json(DECISIONS)
    d1 = dec["decisions"]["D1"]
    ha1 = dec["human_actions"]["HA1"]
    return [{"risk": "off-machine backup unsatisfied", "state": d1["state"],
             "owner": d1["owner"], "date": d1["decided_at"]},
            {"risk": "public git remote (history retained)", "state": ha1["state"],
             "owner": "human", "date": ha1["at"]}]


def _auth_mode() -> str:
    raw = os.environ.get("AGENT_SKIP_AUTH", "").strip().lower()
    return "dev_bypass" if raw in ("1", "true", "yes") else "jwt"


def sec_security() -> dict:
    return {
        "secret_scan": _probe("ci_local_run.json:secret scan",
                              lambda: _ci_step("secret scan")),
        "containment_guard": _probe("ci_local_run.json:containment",
                                    lambda: _ci_step("containment")),
        "path_check": _probe("ci_local_run.json:path check",
                             lambda: _ci_step("path check")),
        "auth_mode": _m(_auth_mode(), "process env AGENT_SKIP_AUTH"),
        "dependency_audit": _probe("ff_audit_summary.json",
                                   lambda: _read_json(FF_AUDIT)),
        "ff_accepted_risks": _probe("fireflow_accepted_risks.json (SEC-01)",
                                    _ff_accepted_risks),
        "accepted_risks": _probe("decisions.json", _accepted_risks),
    }


PYTEST_SUITES = ("durability self-test", "fast tier", "full not-slow suite")
_STALE_DAYS = 7


def _suite_counts(summary: str) -> dict:
    out = {}
    for key, pat in (("passed", r"(\d+) passed"), ("failed", r"(\d+) failed"),
                     ("skipped", r"(\d+) skipped"),
                     ("errors", r"(\d+) errors?")):
        m = re.search(pat, summary or "")
        if m:
            out[key] = int(m.group(1))
    return out


def _slow_tier_status(record=None, now=None, max_age_days: float = 14.0) -> dict:
    # H80: slow-tier liveness (weekly cadence; RED-stale beyond 14d, RED-never-run
    # when no record exists). Mirrors check_test_tiers.slow_status thresholds.
    rec = record if record is not None else (_read_json(CI_SLOW) or {})
    gen_raw = rec.get("generated_at") if isinstance(rec, dict) else None
    if not gen_raw:
        return {"status": "RED-never-run", "last_run": None, "age_days": None,
                "counts": None, "overall": None}
    try:
        gen = datetime.fromisoformat(str(gen_raw))
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return {"status": "RED-never-run", "last_run": str(gen_raw),
                "age_days": None, "counts": rec.get("counts"),
                "overall": rec.get("overall")}
    now = now or datetime.now(timezone.utc)
    age_days = round((now - gen).total_seconds() / 86400, 1)
    return {"status": "RED-stale" if age_days > max_age_days else "ok",
            "last_run": str(gen_raw), "age_days": age_days,
            "counts": rec.get("counts"), "overall": rec.get("overall")}


def sec_tests() -> dict:
    # H65: match by prefix — step names gained suffixes ("fast tier (core
    # sim guard suite)") and the old exact-match list silently produced
    # empty suites. Show counts + tier freshness; warn when stale.
    rec = _read_json(CI_RECORD)
    src = "ci_local_run.json"
    suites = {}
    for s in rec.get("steps", []):
        if any(s["name"].startswith(p) for p in PYTEST_SUITES):
            suites[s["name"]] = {"status": s["status"], "rc": s["rc"],
                                 "counts": _suite_counts(s.get("summary") or ""),
                                 "summary": s.get("summary")}
    not_run = [n for n in PYTEST_SUITES
               if not any(k.startswith(n) for k in suites)]
    age_days = None
    try:
        gen = datetime.fromisoformat(str(rec.get("generated_at")))
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=timezone.utc)
        age_days = round((datetime.now(timezone.utc) - gen).total_seconds()
                         / 86400, 1)
    except (TypeError, ValueError):
        age_days = None
    stale = age_days is not None and age_days > _STALE_DAYS
    return {"suites": _m(suites, src),
            "not_run_this_cycle": _m(not_run, src),
            "tier": _m(rec.get("tier"), src),
            "full_tier_present": _m(
                any(k.startswith("full not-slow suite") for k in suites), src),
            "record_age_days": _m(age_days, src),
            "stale_warning": _m(
                f"STALE: CI record is {age_days}d old (> {_STALE_DAYS}d); "
                "rerun ci_local" if stale else None, src),
            "slow_tier": _m(_slow_tier_status(), "ci_slow_run.json (H80)"),
            "fireflow_ci": _m(
                next(({"status": s["status"], "rc": s["rc"],
                       "counts": _suite_counts(s.get("summary") or ""),
                       "summary": s.get("summary")}
                      for s in rec.get("steps", [])
                      if s["name"].startswith("fireflow")), None), src),
            "fireflow_legacy_suites": _probe("ff_suite_result.json",
                                             lambda: _read_json(FF_SUITES)),
            "recorded_at": _m(rec.get("generated_at"), src)}


def _open_sf() -> list:
    rows = []
    for line in SILENT.read_text(encoding="utf-8").splitlines():
        if line.startswith("| SF-") and re.search(r"\|\s*OPEN\b", line):
            cells = [c.strip() for c in line.split("|")]
            rows.append({"id": cells[1], "location": cells[2]})
    return rows


def _must_be_true_summary() -> dict:
    # H83: ledger rows by status/tier + largest gap factors (read-only probe).
    doc = _read_json(ROOT / "data/reports/must_be_true_ledger.json")
    rows = doc.get("rows") or []
    by_status: dict = {}
    by_tier: dict = {}
    gaps = []
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        by_tier[r["evidence_tier"]] = by_tier.get(r["evidence_tier"], 0) + 1
        g = r["gap_factor"]["1000x"] or r["gap_factor"]["100x"]
        if g:
            gaps.append({"id": r["id"], "variable": r["requirement_variable"],
                         "gap_factor": g})
    gaps.sort(key=lambda x: -x["gap_factor"])
    # H88: sensitivity/source-status tallies + reconciliation verdict.
    by_sens: dict = {}
    by_source: dict = {}
    for r in rows:
        s = str(r.get("sensitivity") or "unknown").split(" (")[0]
        by_sens[s] = by_sens.get(s, 0) + 1
        ss = str(r.get("source_status") or "none").split(" (")[0].split(";")[0]
        by_source[ss] = by_source.get(ss, 0) + 1
    rec = doc.get("reconciliation") or {}
    return {"rows": len(rows), "by_status": by_status, "by_tier": by_tier,
            "by_sensitivity": by_sens, "by_source_status": by_source,
            "reconciliation_verdict": rec.get("verdict"),
            "largest_gaps": gaps[:5]}


def _deliverable_audit_summary() -> dict:
    # H85: deliverable references examined, outcomes, open MISSING (allow-listed).
    path = ROOT / "data/reports/deliverable_audit.json"
    doc = _read_json(path)
    resolutions = _read_json(
        ROOT / "system_devpt_reports/sim_twn/deliverable_resolutions.json")
    listed = {e["ref"] for e in resolutions.get("entries", [])}
    missing = doc.get("missing") or []
    return {"examined": doc.get("examined"),
            "by_outcome": doc.get("by_outcome"),
            "by_type": doc.get("by_type"),
            "missing_open": [{"ref": m["ref"], "handout": m["handout"],
                              "severity": m["severity"],
                              "allow_listed": m["ref"] in listed}
                             for m in missing],
            "last_run": datetime.fromtimestamp(
                path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")}


def sec_docs() -> dict:
    import doc_parity_gate
    d = doc_parity_gate.collect()
    src = "scripts/dev/doc_parity_gate.py:collect"
    return {
        "doc_parity": _m({k: d[k] for k in
                          ("cards", "pass", "verify", "fail", "anchors", "resolved")}, src),
        "failing_modules": _m([m["module"] for m in d["modules"]
                               if m["verdict"] == "FAIL"], src),
        "stale_doc_scan": _probe("filesystem:status stamps vs code mtime",
                                 _doc_freshness),
        "open_silent_fallbacks": _probe("silent_fallbacks.md", _open_sf),
        "must_be_true_ledger": _probe("data/reports/must_be_true_ledger.json",
                                      _must_be_true_summary),
        "privacy": _probe("modules.economy.privacy:brief_summary",
                          lambda: __import__("modules.economy.privacy",
                                             fromlist=["brief_summary"]
                                             ).brief_summary()),
        "deliverable_audit": _probe("data/reports/deliverable_audit.json",
                                    _deliverable_audit_summary),
    }


def sec_index() -> dict:
    d = _read_json(CCI_JSON)
    src = "data/reports/capability_index.json"
    return {
        "version": _m(d.get("version"), src),
        "coverage": _m(d.get("coverage_rule"), src),
        "scale_composite_ind": _m((d.get("ind") or {}).get("composite"), src),
        "scale_composite_wld": _m((d.get("wld") or {}).get("composite"), src),
        "v1_reference_ind": _m((d.get("ind") or {}).get("v1_composite"), src),
        "pace": _m((d.get("ind") or {}).get("pace"), src),
        "versions": _m((d.get("versions") or {}).get("rows"), src),
        "classes": _m(len(d.get("classes") or []), src),
        "guardrails": _m((d.get("ind") or {}).get("guardrails"), src),
        "registry_validation": _m(d.get("registry_validation"), src),
        "last_regenerated": _m(
            datetime.fromtimestamp(CCI_JSON.stat().st_mtime, timezone.utc)
            .isoformat(timespec="seconds"), f"{src}:mtime"),
    }


def _llm_spend() -> dict:
    path = ROOT / "data" / "logs" / "llm_cost.db"
    if not path.exists():
        raise FileNotFoundError(f"no cost log at {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT task_id, COUNT(*), COALESCE(SUM(input_tokens),0)"
            "+COALESCE(SUM(output_tokens),0), COALESCE(SUM(inr),0)"
            " FROM llm_cost GROUP BY task_id ORDER BY SUM(inr) DESC").fetchall()
    finally:
        con.close()
    tasks = [{"task_id": r[0], "calls": r[1], "tokens": r[2], "inr": round(r[3], 4)}
             for r in rows]
    return {"tasks": tasks, "total_inr": round(sum(t["inr"] for t in tasks), 4)}


def sec_cost() -> dict:
    return {"llm_spend": _probe("data/logs/llm_cost.db (ro)", _llm_spend)}


def _readiness_summary() -> dict:
    from modules.economy import readiness
    return readiness.summary()


def _scratch_preflight() -> dict:
    # H70-7: report FireFlow's own preflight checks run against a scratch
    # copy. Labelled scratch everywhere: it never flips the live item.
    data = _read_json(ROOT / "generated_reports" / "scratch_preflight.json")
    if not data:
        raise FileNotFoundError("scratch_preflight.json not recorded "
                                "(run scripts/dev/scratch_preflight.py)")
    return {"label": data.get("label"), "ok": data.get("ok"),
            "failures": data.get("failures"), "unknowns": data.get("unknowns"),
            "live_unchanged": data.get("live_unchanged"),
            "checked_at": data.get("checked_at"),
            "checks": {k: v.get("status") for k, v in
                       sorted((data.get("checks") or {}).items())}}


def sec_readiness() -> dict:
    return {
        "g1": _probe("modules.economy.readiness.compute", _readiness_summary),
        "scratch_preflight": _probe("generated_reports/scratch_preflight.json",
                                    _scratch_preflight),
        "report": _probe("system_devpt_reports/sim_twn/rehearsal_result.json",
                         lambda: {
                             "ok": _read_json(ROOT / "system_devpt_reports" /
                                              "sim_twn" / "rehearsal_result.json")
                             .get("ok"),
                             "runtime_s": _read_json(
                                 ROOT / "system_devpt_reports" / "sim_twn" /
                                 "rehearsal_result.json").get("runtime_s"),
                         }),
    }


def _handout_rows() -> dict:
    rows = {}
    for line in PLAN.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\|\s*H\d+\s*\|", line):
            cells = [c.strip() for c in line.split("|")]
            if len(cells) > 3:
                rows[cells[1]] = cells[3]
    return rows


def _rehearsal_map():
    if REHEARSAL_MAP.is_file():
        return _read_json(REHEARSAL_MAP)
    from modules.economy import rehearsal_map
    return rehearsal_map.map()


def _cross_process():
    if not CROSS_PROCESS.is_file():
        raise FileNotFoundError("cross_process_result.json not recorded")
    data = _read_json(CROSS_PROCESS)
    failed = [c.get("name") for c in data.get("checks", []) if not c.get("ok")]
    age_days = None
    try:  # H70-8: freshness age next to the result (rule: <=7d, readiness)
        fin = datetime.fromisoformat(str(data.get("finished_at")))
        if fin.tzinfo is None:
            fin = fin.replace(tzinfo=timezone.utc)
        age_days = round((datetime.now(timezone.utc) - fin).total_seconds()
                         / 86400, 1)
    except (TypeError, ValueError):
        pass
    return {"ok": data.get("ok"), "finished_at": data.get("finished_at"),
            "age_days": age_days,
            "runtime_s": data.get("runtime_s"),
            "checks": data.get("summary", {}).get("checks"),
            "passed": data.get("summary", {}).get("passed"),
            "failed": failed}


def sec_rehearsal() -> dict:
    data = _probe("rehearsal_map.py", _rehearsal_map)
    summary = (data.get("value") or {}).get("summary") or {}
    stubs = []
    for variant, rows in ((data.get("value") or {}).get("variants") or {}).items():
        stubs += [{"variant": variant, "step": s["step"], "stub": s["stub"],
                   "does_not_prove": s["does_not_prove"]}
                  for s in rows if s.get("stub")]
    return {
        "fidelity": _m(summary, "rehearsal_map.py"),
        "cross_process": _probe("cross_process_result.json", _cross_process),
        "stubs": _m(stubs, "rehearsal_map.py"),
    }


def sec_work() -> dict:
    dec = _read_json(DECISIONS)
    return {
        "decisions": _m({k: {"state": v["state"], "decided_at": v.get("decided_at")}
                         for k, v in dec["decisions"].items()}, "decisions.json"),
        "human_actions": _m({k: v["state"] for k, v in dec["human_actions"].items()},
                            "decisions.json"),
        "handouts": _probe("PLAN_STATE.md", _handout_rows),
    }


def _h56_deep_last():
    path = ROOT / "data/reports/h56_deep_result.json"
    if not path.exists():
        return "not run"
    try:
        d = _read_json(path)
        return {"date": d.get("date"), "result": d.get("result"),
                "duration_s": d.get("duration_s")}
    except Exception as e:
        return f"unreadable: {e}"


def _arch_summary(data, summ) -> dict:
    import rules_registry as rr
    r = rr.architecture_ratchet(data)
    return {"cycles": len(r["sccs"]), "intra_edges": len(r["intra_edges"]),
            "admission": summ.get("admission_violations") or "clean",
            "ratchet": r["problems"] or "clean"}


def sec_rules() -> dict:
    import rules_registry as rr
    data = rr.load_registry()
    summ = rr.summarize(data, with_probes=True, with_cycles=False)
    src = "scripts/dev/rules_registry.py:summarize"
    return {
        "summary": _m({"rules": summ["rules_total"], "by_status": summ["rules_by_status"],
                       "by_enforcement": summ["rules_by_enforcement"]}, src),
        "closures": _m({"checked": summ["closures_checked"],
                        "s1_s2_total": summ["closures_s1_s2_total"],
                        "unverified": len(summ["closures_unverified"])}, src),
        "burndown": _m({
            "verified": sum(1 for c in summ["closures"] if c.get("probe_status") == "VERIFIED"),
            "partial": sum(1 for c in summ["closures"] if c.get("probe_status") == "PARTIAL"),
            # H71: real tri-state counts (was hardcoded 0/0); runner failure
            # and unavailable probes count as failed, never as neutral.
            "manual_attested": sum(1 for c in summ["closures"]
                                   if c.get("probe_status") == "MANUAL-ATTESTED"),
            "failed": sum(1 for c in summ["closures"]
                          if c.get("probe_status") in ("FAILED", "RUNNER_FAILED", "unavailable")),
            "unverified": len(summ["closures_unverified"]),
            "total": summ["closures_s1_s2_total"]}, src),
        "unverified_closures": _m(summ["closures_unverified"], src),
        "guards": _m({"descriptor": summ["guard_descriptor_violations"],
                      "unit_new": summ["guard_unit_new"],
                      "unit_flagged_baseline": summ["guard_unit_flagged"]}, src),
        "invariants": _m({"machines": len(summ.get("invariants") or []),
                          "deep_last": _h56_deep_last()}, src),
        "stamps": _probe("modules.economy.stamp_probe.completeness_probe",
                         lambda: __import__("modules.economy.stamp_probe",
                                            fromlist=["completeness_probe"]
                                            ).completeness_probe()),
        "units": _probe("ext.units_layer.audit:coverage",
                        lambda: __import__(
                            "modules.simulators.popula_dyn.ext.units_layer.audit",
                            fromlist=["coverage"]).coverage()),
        "jobs": _probe("orchestrator.store:accounting", _jobs_summary),
        "architecture": _probe("rules_registry.architecture_ratchet",
                               lambda: _arch_summary(data, summ)),
    }


def sec_safeguards() -> dict:
    # H71/SD-043: every safeguard with its evidence count; RED = examined
    # nothing or target missing, AMBER = skipped with reason (visible).
    def _audit() -> dict:
        import safeguard_audit as sa
        return sa.run_all()
    return {"inventory": _probe("scripts/dev/safeguard_audit.py:run_all", _audit)}


def sec_mission() -> dict:
    # H69: descriptor coverage, mission coverage, open decisions.
    def _cov() -> dict:
        import mission_coverage as mc
        cov = mc.mission_coverage()
        return {
            "descriptors": f"{cov['descriptors_present']}/{cov['modules_total']}",
            "grandfather_gap_modules": len(cov["descriptor_gaps"]),
            "grandfather_gaps_total": sum(len(v) for v in cov["descriptor_gaps"].values()),
            "pillars_no_active": cov["pillars_no_active"],
            # H72: nine-pillar readiness summary (owner-group view secondary).
            "readiness": {pid: {"confidence": m["confidence"],
                                "available": m["available"],
                                "gaps": m["gaps"]}
                          for pid, m in cov["readiness_matrix"].items()},
            "pillars_blind": [pid for pid, m in cov["readiness_matrix"].items()
                              if m["confidence"] == "BLIND"],
            "owner_groups_no_active": cov["owner_groups_no_active"],
            "pillar_violations": cov["pillar_violations"],
            # H84: cross-cutting vs pillar-specific vs UNK-with-reason counts.
            "cross_cutting_capabilities": len(cov.get("cross_cutting_capabilities") or []),
            "unk_capabilities_with_reason": len(cov.get("unk_capabilities") or []),
            "dormant_no_consumer": len(cov["dormant_no_consumer"]),
            "low_confidence": len(cov["low_confidence_capabilities"]),
            "open_decisions": len(cov["open_decisions"]),
            "open_decision_ids": [d["id"] for d in cov["open_decisions"]],
        }
    return {"coverage": _probe("scripts/dev/mission_coverage.py:mission_coverage", _cov)}


def _jobs_summary() -> dict:
    from modules.orchestrator import store
    if not Path(store.db_path()).exists():
        return {"queue_db": "absent (never submitted; probe does not create it)"}
    return store.accounting()


SECTIONS = (
    ("revenue", sec_revenue), ("kernel", sec_kernel), ("ops", sec_ops),
    ("security", sec_security), ("tests", sec_tests), ("docs", sec_docs),
    ("index", sec_index), ("cost", sec_cost), ("readiness", sec_readiness),
    ("rehearsal", sec_rehearsal), ("rules", sec_rules), ("mission", sec_mission),
    ("safeguards", sec_safeguards),
    ("work", sec_work),
)


# --- assembly ----------------------------------------------------------------

def _unknowns(sections: dict) -> list:
    out = []
    for sec, vals in sections.items():
        for key, m in vals.items():
            if isinstance(m, dict) and m.get("status") == "unknown":
                out.append({"section": sec, "key": key,
                            "source": m.get("source"), "reason": m.get("reason")})
    return out


def _batch_facts(sections: dict) -> str:
    def val(path):
        node = sections
        for part in path:
            node = node.get(part, {})
        return node.get("value") if isinstance(node, dict) else None
    ci = val(["ops", "ci"]) or {}
    freeze = val(["ops", "freeze_guard"]) or {}
    dur_issues = val(["kernel", "doctor_warnings"]) or []
    docs = val(["docs", "doc_parity"]) or {}
    sf = val(["docs", "open_silent_fallbacks"]) or []
    rules = val(["rules", "summary"]) or {}
    closures = val(["rules", "closures"]) or {}
    inv = val(["rules", "invariants"]) or {}
    return "\n".join([
        f"- Rules (H55): {rules.get('by_status') or 'unknown'} · closures "
        f"{closures.get('checked', '?')}/{closures.get('s1_s2_total', '?')} checked · "
        f"unverified={closures.get('unverified', '?')} · H56 invariants={inv.get('machines', '?')} "
        f"deep_last={inv.get('deep_last', '?')}",
        f"- CI (local): {ci.get('overall', 'unknown')} · "
        f"{ci.get('steps', '?')} steps · failed={ci.get('failed') or 'none'} · "
        f"skipped={len(ci.get('skipped') or [])}",
        f"- Freeze guard: {freeze.get('status', 'unknown')} "
        f"(changed={freeze.get('changed') or []})",
        f"- Doctor warnings: {len(dur_issues)}",
        f"- Doc parity: {docs.get('pass', '?')}/{docs.get('cards', '?')} PASS · "
        f"FAIL {docs.get('fail', '?')}",
        f"- Open silent fallbacks: {len(sf)}",
        "- Decisions: " + ", ".join(
            f"{k}={v.get('state') if isinstance(v, dict) else v}"
            for k, v in (val(["work", "decisions"]) or {}).items()),
    ])


def build_brief() -> dict:
    sections = {}
    for name, fn in SECTIONS:
        try:
            sections[name] = fn()
        except Exception as e:
            sections[name] = {"probe": _unknown(name, f"{type(e).__name__}: {e}")}
    subjects = {}
    try:
        from kernel.git_version import current_commit, current_branch
        subjects = {"commit": current_commit(), "branch": current_branch()}
    except Exception as e:
        subjects = {"commit": None, "branch": None, "error": str(e)}
    return {"schema": "state_brief/1", "generated_at": _now(), **subjects,
            "sections": sections, "unknowns": _unknowns(sections),
            "batch_facts": _batch_facts(sections)}


# --- rendering ---------------------------------------------------------------

def _fmt(value, limit: int = 320) -> str:
    if isinstance(value, str):
        text = value
    else:
        text = json.dumps(value, ensure_ascii=False, default=str)
    text = text.replace("|", "\\|")
    return text if len(text) <= limit else text[:limit] + "…"


def render_md(brief: dict) -> str:
    lines = [
        "# Measured State Brief", "",
        "> Generated by `scripts/dev/state_brief.py` — do not hand-edit.",
        f"> Generated `{brief['generated_at']}` · commit `{brief.get('commit')}` · "
        f"branch `{brief.get('branch')}`", "",
        "## Unknowns (unmeasured — never zero/OK)", "",
    ]
    if brief["unknowns"]:
        lines += ["| Section | Key | Reason | Source |", "|---|---|---|---|"]
        for u in brief["unknowns"]:
            lines.append(f"| {u['section']} | {u['key']} | {_fmt(u['reason'])} | "
                         f"{_fmt(u['source'], 80)} |")
    else:
        lines.append("_none — every probe ran_")
    for name, vals in brief["sections"].items():
        lines += ["", f"## {name.title()}", "",
                  "| Key | Value | Source | Measured |", "|---|---|---|---|"]
        for key, m in vals.items():
            value = ("**unknown**: " + str(m.get("reason"))) if m.get("status") == "unknown" \
                else _fmt(m.get("value"))
            lines.append(f"| {key} | {value} | {_fmt(m.get('source'), 80)} | "
                         f"{m.get('measured_at')} |")
    lines += ["", "## Batch facts (paste into the next completion report)", "",
              "```", brief["batch_facts"], "```", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="print JSON instead of a summary")
    ap.add_argument("--out-json", default=str(OUT_JSON))
    ap.add_argument("--out-md", default=str(OUT_MD))
    a = ap.parse_args(argv)
    brief = build_brief()
    jp, mp = Path(a.out_json), Path(a.out_md)
    jp.parent.mkdir(parents=True, exist_ok=True)
    mp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(brief, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    mp.write_text(render_md(brief), encoding="utf-8")
    if a.json:
        print(json.dumps(brief, indent=1))
    else:
        print(f"brief -> {mp} ({len(brief['unknowns'])} unknowns); json -> {jp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
