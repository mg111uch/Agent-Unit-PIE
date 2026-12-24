#!/usr/bin/env python3
"""OPT-G04 backup eviction planner (read-only, flags only, --no-delete).

Walks `data/backups/` metadata only (name, size, mtime) and classifies each
file conservatively:
  - UNSAFE_TO_EVICT: newest backup for its db-family prefix, OR mtime within
    7 days, OR filename contains the latest backup date.
  - KEEP: not unsafe, but restore is not verified.
  - EVICT_CANDIDATE: old, non-newest, and restore verified.

Deletion is hard-disabled in code (`--no-delete` is an explicit no-op).
Prints JSON rows + summary with reclaimable GiB; exits 0 on a report, 1 only
on an I/O/setup error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = ROOT / "data/backups"
SEVEN_DAYS = 7.0
_DATE_TS_RE = re.compile(r"(\d{8})T\d{6}Z")
_LEADING_TS_RE = re.compile(r"^\d{8}T\d{6}Z[-_]?", re.IGNORECASE)
_SIDECAR_RE = re.compile(
    r"(\.(?:sha256|sha1|md5|gpg|asc|sig|verified|restore_ok|ok))+$")
_EXT_RE = re.compile(r"\.(?:db|sqlite|sqlite3|json|tar|gz|zip|tgz|txt)$")
_VERIFIED_NAME_TOKENS = ("verified", "restore_ok", "restore-ok")


def date_token(name: str) -> str:
    m = _DATE_TS_RE.search(name) or re.search(r"(\d{8})", name)
    return m.group(1) if m else ""


def family_prefix(name: str) -> str:
    """Best-effort db-family prefix, ignoring timestamp and sidecar suffix."""
    s = _LEADING_TS_RE.sub("", name.lower())
    s = _SIDECAR_RE.sub("", s)
    s = re.sub(r"-(?:wal|shm)$", "", s)
    s = re.sub(r"[_-]\d{8}t\d{6}z(?=\.[^.]+$|$)", "", s, flags=re.IGNORECASE)
    while True:
        new = _EXT_RE.sub("", s)
        if new == s:
            break
        s = new
    return s or name.lower()


def verified_restore(path: Path, name: str) -> bool:
    """Parse filename or sibling/pair markers; default false."""
    low = name.lower()
    if any(tok in low for tok in _VERIFIED_NAME_TOKENS):
        return True
    if low.endswith("drill.json"):
        return True
    for suffix in (".verified", ".restore_ok", ".ok"):
        try:
            if path.with_name(name + suffix).exists():
                return True
        except OSError:
            pass
    m = _DATE_TS_RE.search(name)
    if m:
        try:
            if path.with_name(f"{m.group(0)}-drill.json").exists():
                return True
        except OSError:
            pass
    return False


def _human_gib(nbytes: int) -> float:
    return round(nbytes / (1024 ** 3), 4)


def plan_backups(root: Path | str = DEFAULT_ROOT,
                 now: float | None = None) -> dict:
    root = Path(root)
    if not root.is_dir():
        return {"ok": False, "rc": 1, "root": str(root),
                "error": f"backup root not found: {root}",
                "rows": [], "summary": {}}
    now = time.time() if now is None else float(now)
    entries: list[dict] = []
    try:
        with os.scandir(root) as it:
            for entry in it:
                try:
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    st = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                name = entry.name
                entries.append({
                    "path": Path(entry.path),
                    "name": name,
                    "bytes": int(st.st_size),
                    "mtime": float(st.st_mtime),
                    "date": date_token(name),
                    "family": family_prefix(name),
                })
    except OSError as exc:
        return {"ok": False, "rc": 1, "root": str(root),
                "error": f"{type(exc).__name__}: {exc}",
                "rows": [], "summary": {}}

    latest_date = max((e["date"] for e in entries if e["date"]), default="")
    family_latest: dict[str, str] = {}
    family_latest_mtime: dict[str, float] = {}
    for e in entries:
        fam = e["family"]
        if e["date"] and e["date"] > family_latest.get(fam, ""):
            family_latest[fam] = e["date"]
        if e["mtime"] > family_latest_mtime.get(fam, float("-inf")):
            family_latest_mtime[fam] = e["mtime"]

    rows = []
    for e in sorted(entries, key=lambda x: x["name"]):
        age = max(0.0, (now - e["mtime"]) / 86400.0)
        fam = e["family"]
        newest_family = (
            bool(e["date"]) and e["date"] == family_latest.get(fam)
        ) or (not e["date"]
              and e["mtime"] == family_latest_mtime.get(fam))
        within_7d = age <= SEVEN_DAYS
        has_latest = bool(latest_date) and latest_date in e["name"]
        verified = verified_restore(e["path"], e["name"])
        unsafe_reasons = []
        if newest_family:
            unsafe_reasons.append("newest for db-family prefix")
        if within_7d:
            unsafe_reasons.append(f"mtime within 7 days ({age:.1f}d)")
        if has_latest:
            unsafe_reasons.append(f"name contains latest date {latest_date}")
        if unsafe_reasons:
            verdict = "UNSAFE_TO_EVICT"
            reason = "; ".join(unsafe_reasons)
        elif not verified:
            verdict = "KEEP"
            reason = "restore not verified (KEEP safety)"
        else:
            verdict = "EVICT_CANDIDATE"
            reason = "old, non-newest, restore verified"
        rows.append({
            "name": e["name"],
            "bytes": e["bytes"],
            "age_days": round(age, 2),
            "verified_restore": bool(verified),
            "verdict": verdict,
            "reason": reason,
        })

    counts = Counter(r["verdict"] for r in rows)
    reclaimable = [r for r in rows if r["verdict"] == "EVICT_CANDIDATE"]
    reclaim_bytes = sum(r["bytes"] for r in reclaimable)
    total_bytes = sum(r["bytes"] for r in rows)
    return {
        "ok": True,
        "rc": 0,
        "root": str(root),
        "read_only": True,
        "no_delete": True,
        "deleted": 0,
        "latest_date": latest_date,
        "rows": rows,
        "summary": {
            "total_files": len(rows),
            "total_bytes": total_bytes,
            "total_gib": _human_gib(total_bytes),
            "verdict_counts": {
                "EVICT_CANDIDATE": counts.get("EVICT_CANDIDATE", 0),
                "KEEP": counts.get("KEEP", 0),
                "UNSAFE_TO_EVICT": counts.get("UNSAFE_TO_EVICT", 0),
            },
            "reclaimable_files": len(reclaimable),
            "reclaimable_bytes": reclaim_bytes,
            "reclaimable_gib": _human_gib(reclaim_bytes),
        },
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT_ROOT),
                    help="backup directory to inspect (metadata only)")
    ap.add_argument("--json", action="store_true",
                    help="emit JSON (always JSON; accepted for symmetry)")
    ap.add_argument("--no-delete", action="store_true",
                    help="no-op: deletion is hard-disabled in this tool")
    a = ap.parse_args(argv)
    try:
        report = plan_backups(a.root)
    except Exception as exc:
        report = {"ok": False, "rc": 1, "root": a.root,
                  "error": f"{type(exc).__name__}: {exc}",
                  "rows": [], "summary": {}}
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(report.get("rc", 1))


if __name__ == "__main__":
    raise SystemExit(main())
