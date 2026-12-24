"""Gate redundant test runs using test_ledger.json (stdlib only).

    python scripts/ops/test_gate.py --candidates tests/test_a.py --changed codebase/x.py --json
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ledger  # noqa: E402

_PATH_LIT_RE = re.compile(
    r"(?<![\w/.-])((?:scripts|codebase|data|tests)/[A-Za-z0-9_.\-/*]+)")


def _parse_iso(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _now_dt(now) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if isinstance(now, datetime):
        return now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    return _parse_iso(now) or datetime.now(timezone.utc)


def _is_file_candidate(c: str) -> bool:
    return "::" not in c and c.endswith(".py")


def _test_rel(candidate) -> str:
    s = str(candidate).replace("\\", "/").split("::", 1)[0]
    while s.startswith("./"):
        s = s[2:]
    return s


def _module_paths(parts, level, current_rel, root):
    out = []
    if level > 0:
        base = Path(current_rel).parent
        for _ in range(level - 1):
            base = base.parent
        if base.parts and ".." not in base.parts:
            target = root / base / Path(*parts) if parts else root / base
            out += [target.with_suffix(".py"), target / "__init__.py"]
    else:
        bases = ["", "codebase", "scripts", "tests"]
        sib = Path(current_rel).parent.as_posix()
        if sib not in ("", ".") and sib not in bases:
            bases.append(sib)
        for base in bases:
            target = root / base / Path(*parts) if base else root / Path(*parts)
            out += [target.with_suffix(".py"), target / "__init__.py"]
    return [p for p in out if p.is_file() and "__pycache__" not in p.parts]


def _literal_paths(text, root):
    files = []
    for m in _PATH_LIT_RE.finditer(text):
        lit = m.group(1).rstrip(".,);:'\"")
        if not lit or ".." in lit.split("/"):
            continue
        if lit.rstrip("/") in ("scripts", "codebase", "data", "tests"):
            continue  # bare top-level dir mention is not a dependency edge
        p = root / lit
        if any(ch in lit for ch in "*?["):
            files += [x for x in root.glob(lit)
                      if x.is_file() and x.suffix == ".py"
                      and "__pycache__" not in x.parts]
        elif p.is_file():
            if p.suffix == ".py":
                files.append(p)
        elif p.is_dir():
            if lit.count("/") < 2 and p.name in ("scripts", "codebase", "tests"):
                continue  # broad root dirs: only when explicitly deep-referenced
            files += [x for x in p.rglob("*.py")
                      if x.is_file() and "__pycache__" not in x.parts]
    return files


def _deps_for_file(rel, root, seen, files, root_test=None):
    if rel in seen:
        return
    seen.add(rel)
    p = root / rel
    files[rel] = p
    if not p.is_file():
        return
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(text)
    except (OSError, SyntaxError):
        return
    found = list(_literal_paths(text, root)) if rel == root_test else []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found += _module_paths(alias.name.split("."), 0, rel, root)
        elif isinstance(node, ast.ImportFrom):
            base_parts = node.module.split(".") if node.module else []
            if base_parts:
                found += _module_paths(base_parts, node.level, rel, root)
            for alias in node.names:
                if alias.name != "*":
                    found += _module_paths(base_parts + [alias.name],
                                           node.level, rel, root)
    for t in found:
        try:
            trel = t.relative_to(root).as_posix()
        except ValueError:
            continue
        _deps_for_file(trel, root, seen, files, root_test)


def dependency_fingerprint(candidate, root=ROOT) -> str:
    """Canonical per-test dependency sha256 (file + conftest + local imports/paths)."""
    root = Path(root)
    rel = _test_rel(candidate)
    seen, files = set(), {}
    _deps_for_file(rel, root, seen, files, root_test=rel)
    for extra in ("pytest.ini", "tests/conftest.py", "conftest.py"):
        p = root / extra
        if p.is_file():
            files.setdefault(extra, p)
    h = hashlib.sha256()
    for r in sorted(files):
        p = files[r]
        h.update(r.encode("utf-8") + b"\0")
        try:
            h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode("ascii"))
        except OSError:
            h.update(b"missing")
        h.update(b"\n")
    return h.hexdigest()


def _eval_records(records, *, run_fingerprint, max_age_days, now_dt) -> str | None:
    """Return a run reason, or None if records are fresh green."""
    if not records:
        return "never-run"
    if any((r or {}).get("outcome") != "passed" for _, r in records):
        return "failed"
    newest = None
    for _, r in records:
        ts = _parse_iso((r or {}).get("last_run_at"))
        if ts is None:
            return "stale"
        if newest is None or ts > newest:
            newest = ts
    if newest is None or (now_dt - newest).total_seconds() > max_age_days * 86400:
        return "stale"
    if run_fingerprint is not None and any(
            (r or {}).get("input_fingerprint") != run_fingerprint for _, r in records):
        return "fingerprint-changed"
    return None


def plan_tests(candidates, ledger, *, run_fingerprint=None, max_age_days=7, now=None,
               force=False) -> dict:
    """Decide which candidate test files/nodeids to run vs skip (fresh green)."""
    tests = (ledger or {}).get("tests") or {}
    now_dt = _now_dt(now)
    run, skipped, run_reasons = set(), [], {}
    fp_memo = {}
    for raw in candidates or ():
        cand = str(raw).replace("\\", "/")
        if _is_file_candidate(cand):
            prefix = cand + "::"
            records = [(nid, rec) for nid, rec in tests.items() if nid.startswith(prefix)]
        else:
            records = [(cand, tests[cand])] if cand in tests else []
        fp = run_fingerprint
        if callable(run_fingerprint) and not force:
            if cand not in fp_memo:
                fp_memo[cand] = run_fingerprint(cand)
            fp = fp_memo[cand]
        reason = "forced" if force else _eval_records(
            records, run_fingerprint=fp,
            max_age_days=max_age_days, now_dt=now_dt)
        if reason is None:
            skipped.append({"test": raw, "reason": "fresh-pass"})
        else:
            run.add(str(raw))
            run_reasons[str(raw)] = reason
    skipped.sort(key=lambda x: str(x["test"]))
    return {
        "run": sorted(run),
        "skipped": skipped,
        "run_reasons": {k: run_reasons[k] for k in sorted(run_reasons)},
    }


def changed_fingerprint(changed, root=ROOT) -> str:
    """sha256 of sorted changed paths plus stat size/mtime_ns when present."""
    root = Path(root)
    h = hashlib.sha256()
    for c in sorted(str(x).replace("\\", "/") for x in (changed or ())):
        h.update(c.encode("utf-8"))
        p = Path(c) if Path(c).is_absolute() else root / c
        try:
            st = p.stat()
            h.update(f"|{st.st_size}|{st.st_mtime_ns}".encode("ascii"))
        except OSError:
            h.update(b"|missing")
        h.update(b"\n")
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--candidates", nargs="+", required=True)
    ap.add_argument("--changed", nargs="*", default=None)
    ap.add_argument("--max-age-days", type=float, default=7)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--path", default=str(test_ledger.LEDGER))
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)
    ledger = test_ledger.load(args.path)
    fp = changed_fingerprint(args.changed, args.root) if args.changed is not None else None
    plan = plan_tests(args.candidates, ledger, run_fingerprint=fp,
                      max_age_days=args.max_age_days, force=args.force)
    if args.json:
        print(json.dumps(plan, indent=1, sort_keys=True))
    else:
        print("run: " + (", ".join(plan["run"]) or "(none)"))
        for item in plan["skipped"]:
            print(f"skip: {item['test']} ({item['reason']})")
        for test in plan["run"]:
            print(f"run: {test} ({plan['run_reasons'][test]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
