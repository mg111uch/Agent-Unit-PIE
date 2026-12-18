"""H76 guard (SEC-01): every remaining FireFlow advisory has a recorded
decision (fixed or accepted with owner/date/expiry/reason).

Compares the accepted-risk register against the audit snapshot; an
empty register or snapshot is RED (non-vacuity), never a silent pass.
Exit 1 with one line per problem when coverage is incomplete.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTER = ROOT / "system_devpt_reports/sim_twn/fireflow_accepted_risks.json"
DEFAULT_SNAPSHOT = ROOT / "system_devpt_reports/sim_twn/ff_audit_snapshot.json"
REQUIRED = ("owner", "date", "expiry", "reason", "decision")


def _load(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # missing/corrupt register must read RED
        raise ValueError(f"cannot read {path}: {e}") from e


def check(register: Dict[str, Any], snapshot: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    entries = register.get("entries") or []
    projects = snapshot.get("projects") or {}
    want = {}
    for proj, data in projects.items():
        for pkg in data.get("packages") or []:
            want[(proj, pkg.get("name"))] = pkg
    if not entries:
        errors.append("register is empty (non-vacuity: nothing examined)")
    if not want:
        errors.append("snapshot has no packages (non-vacuity: nothing examined)")
    seen = {}
    for e in entries:
        key = (e.get("project"), e.get("package"))
        if key in seen:
            errors.append(f"duplicate entry {key[0]}:{key[1]}")
        seen[key] = e
        for field in REQUIRED:
            if not str(e.get(field) or "").strip():
                errors.append(f"{key[0]}:{key[1]} missing '{field}'")
        if e.get("decision") not in (None, "accepted"):
            errors.append(f"{key[0]}:{key[1]} bad decision {e.get('decision')!r}")
        date, expiry = str(e.get("date") or ""), str(e.get("expiry") or "")
        if date and expiry and expiry < date:
            errors.append(f"{key[0]}:{key[1]} expiry {expiry} before date {date}")
        pkg = want.get(key)
        if pkg is None:
            errors.append(f"stale entry {key[0]}:{key[1]} not in snapshot")
            continue
        if e.get("severity") != pkg.get("severity"):
            errors.append(f"{key[0]}:{key[1]} severity {e.get('severity')!r} "
                          f"!= snapshot {pkg.get('severity')!r}")
        if bool(e.get("prod")) != bool(pkg.get("prod")):
            errors.append(f"{key[0]}:{key[1]} prod flag mismatch")
    for (proj, name) in sorted(want, key=str):
        if (proj, name) not in seen:
            errors.append(f"uncovered advisory {proj}:{name} "
                          f"({want[(proj, name)].get('severity')})")
    return errors


def summary(register: Dict[str, Any]) -> Dict[str, Any]:
    entries = register.get("entries") or []
    by_sev: Dict[str, int] = {}
    for e in entries:
        by_sev[e.get("severity", "?")] = by_sev.get(e.get("severity", "?"), 0) + 1
    expiries = [str(e.get("expiry")) for e in entries if e.get("expiry")]
    return {"entries": len(entries), "by_severity": by_sev,
            "oldest_expiry": min(expiries) if expiries else None,
            "measured_at": register.get("measured_at")}


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="default mode")
    ap.add_argument("--register", default=str(DEFAULT_REGISTER))
    ap.add_argument("--snapshot", default=str(DEFAULT_SNAPSHOT))
    args = ap.parse_args(argv)
    try:
        register, snapshot = _load(Path(args.register)), _load(Path(args.snapshot))
    except ValueError as e:
        print(f"RED {e}")
        return 1
    errors = check(register, snapshot)
    s = summary(register)
    print(f"ff accepted risks: {s['entries']} entries examined, "
          f"by_severity={s['by_severity']}, oldest_expiry={s['oldest_expiry']}")
    if errors:
        for e in errors:
            print(f"RED {e}")
        return 1
    print("PASS register covers every snapshot advisory with owner/date/expiry")
    return 0


if __name__ == "__main__":
    sys.exit(main())
