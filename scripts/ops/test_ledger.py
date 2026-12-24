"""Persist test/CI run history (stdlib only, schema test_ledger/1).

    python scripts/ops/test_ledger.py show
    python scripts/ops/test_ledger.py prune --max-age-days 90
    python scripts/ops/test_ledger.py record --junitxml out.xml --tier fast
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "system_devpt_reports" / "sim_twn" / "test_ledger.json"
SCHEMA = "test_ledger/1"


def _now_iso(now=None) -> str:
    if isinstance(now, str):
        return now
    dt = now or datetime.now(timezone.utc)
    return dt.isoformat()


def _parse_iso(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _empty() -> dict:
    return {"schema": SCHEMA, "updated_at": None, "tests": {}, "ci": {}}


def load(path=LEDGER) -> dict:
    """Load ledger, tolerating missing/corrupt files (returns clean ledger)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return _empty()
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return _empty()
    out = _empty()
    out["updated_at"] = data.get("updated_at")
    if isinstance(data.get("tests"), dict):
        out["tests"] = data["tests"]
    if isinstance(data.get("ci"), dict):
        out["ci"] = data["ci"]
    return out


def save(ledger: dict, path=LEDGER) -> dict:
    """Atomic write (sorted keys, indent=1)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    ledger.setdefault("schema", SCHEMA)
    tmp = p.with_name(f"{p.name}.tmp.{os.getpid()}")
    tmp.write_text(json.dumps(ledger, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)
    return ledger


def _fp_for(spec, nodeid, memo):
    """Resolve str / callable(nodeid) / dict(nodeid|file) fingerprint, memoized per file."""
    if spec is None or isinstance(spec, str):
        return spec
    file_key = str(nodeid).split("::", 1)[0]
    if isinstance(spec, dict):
        val = spec.get(nodeid, spec.get(file_key))
        return val(nodeid) if callable(val) else val
    if callable(spec):
        if file_key not in memo:
            memo[file_key] = spec(nodeid)
        return memo[file_key]
    return spec


def record_results(ledger, results, *, run_at=None, tier="fast", commit=None,
                   input_fingerprint=None) -> dict:
    ts = _now_iso(run_at)
    ledger.setdefault("schema", SCHEMA)
    tests = ledger.setdefault("tests", {})
    fp_memo: dict = {}
    for r in results or ():
        nodeid = r.get("nodeid")
        if not nodeid:
            continue
        old = dict(tests.get(nodeid) or {})
        dur = r.get("duration_s")
        fp = r.get("input_fingerprint")
        if fp is None:
            fp = _fp_for(input_fingerprint, nodeid, fp_memo)
        old.update({
            "last_run_at": ts,
            "duration_s": float(dur) if dur is not None else None,
            "outcome": str(r.get("outcome", "passed")).lower(),
            "tier": tier,
            "commit": commit,
            "input_fingerprint": fp,
            "run_count": int(old.get("run_count", 0)) + 1,
        })
        tests[nodeid] = old
    ledger["updated_at"] = ts
    return ledger


def _repo_test_modules(root: Path = ROOT) -> dict:
    """Map dotted module names to repo test file paths (posix)."""
    out = {}
    base = root / "tests"
    if not base.is_dir():
        return out
    for p in base.rglob("test_*.py"):
        rel = p.relative_to(root).as_posix()
        out[rel[:-3].replace("/", ".")] = rel
    return out


def parse_junit(junit_path, root: Path = ROOT) -> list[dict]:
    """Parse pytest JUnit XML testcase elements into result dicts."""
    tree = ET.parse(str(junit_path))
    modules = _repo_test_modules(root)
    results = []
    for tc in tree.getroot().iter("testcase"):
        name = tc.get("name", "")
        classname = tc.get("classname", "")
        nodeid = None
        parts = classname.split(".") if classname else []
        for i in range(len(parts), 0, -1):
            mod = ".".join(parts[:i])
            if mod in modules:
                rest = parts[i:] + [name]
                nodeid = modules[mod] + "::" + "::".join(rest)
                break
        if nodeid is None:
            nodeid = f"{classname}::{name}" if classname else name
        if tc.find("failure") is not None or tc.find("error") is not None:
            outcome = "failed"
        elif tc.find("skipped") is not None:
            outcome = "skipped"
        else:
            outcome = "passed"
        try:
            dur = float(tc.get("time", 0.0) or 0.0)
        except ValueError:
            dur = 0.0
        results.append({"nodeid": nodeid, "outcome": outcome, "duration_s": dur})
    return results


def merge_junit(junit_path, ledger=None, *, run_at=None, tier="fast", commit=None,
                input_fingerprint=None, path=LEDGER) -> dict:
    if ledger is None:
        ledger = load(path)
    ledger = record_results(ledger, parse_junit(junit_path), run_at=run_at, tier=tier,
                            commit=commit, input_fingerprint=input_fingerprint)
    save(ledger, path)
    return ledger


def record_ci(ledger, steps, *, tier, run_at=None, commit=None, overall=None) -> dict:
    ts = _now_iso(run_at)
    ledger.setdefault("schema", SCHEMA)
    ci = ledger.setdefault("ci", {})
    stored = {}
    for step in steps or ():
        name = step.get("name")
        if not name:
            continue
        dur = step.get("duration_s")
        row = {
            "status": step.get("status"),
            "duration_s": float(dur) if dur is not None else None,
        }
        sk = step.get("skipped_tests")
        if sk:
            row["skipped_tests"] = sk[:50]
        stored[name] = row
    if overall is None:
        statuses = [s["status"] for s in stored.values()]
        overall = "pass" if statuses and all(s == "pass" for s in statuses) else "fail"
    ci[tier] = {
        "last_run_at": ts,
        "commit": commit,
        "overall": overall,
        "steps": stored,
    }
    ledger["updated_at"] = ts
    return ledger


def prune(ledger, max_age_days=90, now=None) -> dict:
    now_dt = _parse_iso(_now_iso(now)) or datetime.now(timezone.utc)
    cutoff = now_dt - timedelta(days=max_age_days)
    tests = ledger.get("tests") or {}
    for nodeid in list(tests):
        ts = _parse_iso((tests[nodeid] or {}).get("last_run_at"))
        if ts is None or ts < cutoff:
            del tests[nodeid]
    ci = ledger.get("ci") or {}
    for tier in list(ci):
        ts = _parse_iso((ci[tier] or {}).get("last_run_at"))
        if ts is None or ts < cutoff:
            del ci[tier]
    ledger["tests"] = tests
    ledger["ci"] = ci
    ledger["updated_at"] = now_dt.isoformat()
    return ledger


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("show", "prune", "record"):
        sp = sub.add_parser(name)
        sp.add_argument("--path", default=str(LEDGER))
        if name == "prune":
            sp.add_argument("--max-age-days", type=float, default=90)
        if name == "record":
            sp.add_argument("--junitxml", required=True)
            sp.add_argument("--tier", default="fast")
            sp.add_argument("--commit", default=None)
            sp.add_argument("--fingerprint", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "show":
        led = load(args.path)
        print(json.dumps({
            "schema": led.get("schema"),
            "updated_at": led.get("updated_at"),
            "tests": len(led.get("tests") or {}),
            "ci": sorted((led.get("ci") or {}).keys()),
        }, indent=1, sort_keys=True))
        return 0
    if args.cmd == "prune":
        led = prune(load(args.path), max_age_days=args.max_age_days)
        save(led, args.path)
        print(json.dumps({"tests": len(led["tests"]), "ci": len(led["ci"])}))
        return 0
    led = merge_junit(args.junitxml, path=args.path, tier=args.tier,
                      commit=args.commit, input_fingerprint=args.fingerprint)
    print(json.dumps({"tests": len(led["tests"]), "tier": args.tier}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
