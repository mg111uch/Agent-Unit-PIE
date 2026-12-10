"""H40 durability probes: one dict, no printing (doctor/healthcheck/CI reuse it).

Covers: per-store integrity, backup freshness, restore-drill age, off-machine
status and silent-degradation counters. Never claims green for something it did
not verify: an unreadable store or a missing manifest is a failure, not "ok".
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List

BACKUP_MAX_AGE_H = float(os.environ.get("PIE_BACKUP_MAX_AGE_H", "26"))
DRILL_MAX_AGE_D = float(os.environ.get("PIE_DRILL_MAX_AGE_D", "30"))


def data_root() -> Path:
    from kernel.config.kernel_config import DATA_ROOT
    return Path(DATA_ROOT)


def pie_root() -> Path:
    return data_root().parent


def store_paths() -> List[Path]:
    """Every SQLite store worth restoring. Missing files are reported, not skipped."""
    root, out = data_root(), []
    for pattern in ("*.db", "logs/*.db"):
        out.extend(sorted(root.glob(pattern)))
    out.append(pie_root() / "atlas_output" / "code_rag.db")
    return out


def _connect_ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)


def quick_check(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"exists": False, "ok": False, "detail": "missing"}
    try:
        con = _connect_ro(path)
        try:
            verdict = con.execute("PRAGMA quick_check").fetchone()[0]
            tables = con.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        finally:
            con.close()
        return {"exists": True, "ok": verdict == "ok", "detail": verdict,
                "tables": tables, "bytes": path.stat().st_size}
    except sqlite3.Error as e:
        return {"exists": True, "ok": False, "detail": f"{type(e).__name__}: {e}"}


def fallback_stats() -> Dict[str, Any]:
    """Counters that prove a degraded path was taken instead of being swallowed."""
    out: Dict[str, Any] = {}
    try:
        from kernel.utils import fallbacks
        out.update(fallbacks.snapshot())
    except Exception as e:  # counter module failure must itself be visible
        out["counter_error"] = f"{type(e).__name__}: {e}"
    try:
        from kernel.hypothesis import contradiction_gate as cg
        out["jaccard_fallbacks"] = getattr(cg, "FALLBACK_STATS", {}).get("jaccard", 0)
        out["embedding_failed"] = bool(getattr(cg, "_ST_FAILED", False))
    except Exception as e:  # import failure must be visible
        out["error"] = f"{type(e).__name__}: {e}"
    return out


def embedding_status() -> Dict[str, Any]:
    try:
        from kernel.hypothesis.contradiction_gate import _embed
        import kernel.hypothesis.contradiction_gate as cg
        cg._embed.cache_clear()
        cg._ST_MODEL, cg._ST_FAILED = None, False
        vec = _embed("durability probe")
        ok = vec is not None and len(vec) == 384
        return {"status": "available" if ok else "degraded->jaccard", "dim": len(vec) if vec else 0,
                "fallbacks": getattr(cg, "FALLBACK_STATS", {}).get("jaccard", 0)}
    except Exception as e:
        return {"status": f"degraded->jaccard ({type(e).__name__})", "fallbacks": None}


def backup_status(outdir: Path | None = None) -> Dict[str, Any]:
    outdir = Path(outdir or os.environ.get("BACKUP_DIR", str(data_root() / "backups")))
    manifests = sorted(outdir.glob("*-manifest.json"))
    if not manifests:
        return {"outdir": str(outdir), "exists": False, "stale": True,
                "age_hours": None, "off_machine": "UNSATISFIED (no backup yet)"}
    newest = manifests[-1]
    try:
        meta = json.loads(newest.read_text())
    except (OSError, ValueError) as e:
        return {"outdir": str(outdir), "exists": True, "stale": True, "error": str(e),
                "off_machine": "UNKNOWN (unreadable manifest)"}
    age_h = (time.time() - newest.stat().st_mtime) / 3600.0
    offline = meta.get("off_machine")
    if isinstance(offline, dict):
        off = ("SATISFIED " + str(offline.get("target"))) if offline.get("verified") \
            else "UNSATISFIED (" + str(offline.get("reason", "unverified")) + ")"
    else:  # legacy boolean flag: never trust it as proof
        off = "UNSATISFIED (legacy flag, unverified)"
    drill = _latest_drill(outdir)
    drill_age_d = (time.time() - drill["at"]) / 86400.0 if drill.get("at") else None
    return {"outdir": str(outdir), "exists": True, "manifest": newest.name,
            "age_hours": round(age_h, 1), "stale": age_h > BACKUP_MAX_AGE_H,
            "files": len(meta.get("files") or []), "off_machine": off,
            "fireflow": meta.get("fireflow"),
            "fireflow_configured": bool(os.environ.get("FIREFLOW_DIR")),
            "drill_age_days": round(drill_age_d, 1) if drill_age_d is not None else None,
            "drill_ok": bool(drill.get("ok")),
            "drill_stale": drill_age_d is None or drill_age_d > DRILL_MAX_AGE_D}


def backup_issues(backup: Dict[str, Any]) -> List[str]:
    """Staleness/coverage issues for one backup_status() result."""
    issues = []
    if backup.get("stale"):
        issues.append(f"backup stale (age={backup.get('age_hours')}h > {BACKUP_MAX_AGE_H}h)")
    if backup.get("drill_stale"):
        issues.append(f"restore drill missing/stale (> {DRILL_MAX_AGE_D}d)")
    if "UNSATISFIED" in str(backup.get("off_machine")):
        issues.append("OFF_MACHINE: UNSATISFIED — D1 deferred (git copies are public/stale, not a backup)")
    if backup.get("fireflow_configured"):
        ff = backup.get("fireflow") or {}
        if ff.get("status") != "ok":
            reason = ff.get("reason") or ff.get("status") or "not in latest manifest"
            issues.append(f"fireflow source not backed up: {reason}")
    return issues


def _latest_drill(outdir: Path) -> Dict[str, Any]:
    drills = sorted(outdir.glob("*-drill.json"))
    if not drills:
        return {}
    try:
        return json.loads(drills[-1].read_text())
    except (OSError, ValueError):
        return {"ok": False, "at": drills[-1].stat().st_mtime, "error": "unreadable drill"}


def report(outdir: Path | None = None) -> Dict[str, Any]:
    stores = {str(p.relative_to(pie_root())): quick_check(p) for p in store_paths()}
    backup = backup_status(outdir)
    # Missing stores are surfaced separately; only a present-but-broken store is an issue.
    missing = [name for name, chk in stores.items() if not chk.get("exists")]
    issues = [f"integrity: {name} -> {chk['detail']}"
              for name, chk in stores.items() if chk.get("exists") and not chk["ok"]]
    fallbacks = fallback_stats()
    for site, n in (fallbacks.get("counts") or {}).items():
        issues.append(f"silent fallback {site} x{n}: "
                      f"{(fallbacks.get('reasons') or {}).get(site, 'no reason')}")
    issues.extend(backup_issues(backup))
    return {"stores": stores, "missing": missing, "backup": backup,
            "embedding": embedding_status(),
            "fallbacks": fallbacks, "issues": issues,
            "thresholds": {"backup_max_age_h": BACKUP_MAX_AGE_H,
                           "drill_max_age_d": DRILL_MAX_AGE_D}}
