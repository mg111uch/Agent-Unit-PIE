"""Guarded test-tier/demotion workflow CLI (TST-03).

Dry-run by default; pass --apply to execute. Operations:
  slow <paths...>     mark test files slow via pytestmark = pytest.mark.slow
  retire <paths...>   move tests to legacy and append retirement register entry
  check               run check_test_tiers.check() and return its status (0/1)
  list                summarize slow-marked, legacy, and retirement counts

No git commands are ever executed.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import date as _date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_test_tiers as tiers  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TESTS_DIR = ROOT / "tests"
LEGACY_DIR = ROOT / "legacy_project_docs/tests"
RETIREMENTS = ROOT / "system_devpt_reports/sim_twn/test_retirements.json"

RETIRE_SCHEMA = "test_retirements/1"
RETIRE_POLICY = "TST-03: no test leaves CI permanently; retirement requires this register entry"
REQUIRED_ENTRY_FIELDS = ("file", "reason", "replacement_coverage", "approver", "date")
_SLOW_MARK_RE = re.compile(r"^\s*pytestmark\s*=\s*pytest\.mark\.slow\b", re.MULTILINE)


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _resolve_input(raw: os.PathLike | str) -> Path:
    p = Path(raw)
    if not p.is_absolute():
        p = Path.cwd() / p
    return p.resolve()


def _validate_test_path(raw: os.PathLike | str, tests_dir: Path = TESTS_DIR,
                       legacy_dir: Path = LEGACY_DIR) -> Path:
    tests_root = Path(tests_dir).resolve()
    legacy_root = Path(legacy_dir).resolve()
    res = _resolve_input(raw)
    if _is_within(res, legacy_root):
        raise ValueError(f"path is already in legacy tests: {res}")
    if not _is_within(res, tests_root):
        raise ValueError(f"path escapes tests dir {tests_root}: {res}")
    if res.suffix != ".py" or not res.name.startswith("test_"):
        raise ValueError(f"not a test_*.py file: {res}")
    if not res.is_file():
        raise ValueError(f"missing test file: {res}")
    return res


def _is_slow_marked(text: str) -> bool:
    return bool(_SLOW_MARK_RE.search(text))


def _imports_pytest(tree: ast.Module) -> bool:
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "pytest" and alias.asname in (None, "pytest"):
                    return True
    return False


def _marker_insert_line(tree: ast.Module) -> int:
    """1-based line number after module docstring and leading imports (0 if none)."""
    body = tree.body
    idx = 0
    if (body and isinstance(body[0], ast.Expr)
            and isinstance(getattr(body[0], "value", None), ast.Constant)
            and isinstance(body[0].value.value, str)):
        idx = 1
    last = body[0].end_lineno if idx else 0
    while idx < len(body) and isinstance(body[idx], (ast.Import, ast.ImportFrom)):
        last = max(last, body[idx].end_lineno or body[idx].lineno)
        idx += 1
    return last or 0


def _apply_slow_marker(text: str) -> Optional[str]:
    """Return updated text with marker inserted, or None if already marked."""
    if _is_slow_marked(text):
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        raise ValueError(f"cannot parse test file: {exc}") from exc
    insert_at = _marker_insert_line(tree)
    block = ["pytestmark = pytest.mark.slow"]
    if not _imports_pytest(tree):
        block = ["import pytest", "", "pytestmark = pytest.mark.slow"]
    lines = text.splitlines()
    prefix = lines[:insert_at]
    suffix = lines[insert_at:]
    out = list(prefix)
    if out and out[-1].strip():
        out.append("")
    out.extend(block)
    if suffix and suffix[0].strip():
        out.append("")
    out.extend(suffix)
    trailing = "\n" if text.endswith("\n") or text == "" else ""
    return "\n".join(out) + trailing


def plan_mark_slow(path: os.PathLike | str, tests_dir: Path = TESTS_DIR,
                   legacy_dir: Path = LEGACY_DIR) -> bool:
    """True if marking slow would modify the file; validates path either way."""
    res = _validate_test_path(path, tests_dir, legacy_dir)
    text = res.read_text(encoding="utf-8")
    return _apply_slow_marker(text) is not None


def mark_slow(path: os.PathLike | str, tests_dir: Path = TESTS_DIR,
              legacy_dir: Path = LEGACY_DIR) -> bool:
    """Mark a test file slow. Returns True if changed, False if already marked."""
    res = _validate_test_path(path, tests_dir, legacy_dir)
    text = res.read_text(encoding="utf-8")
    new_text = _apply_slow_marker(text)
    if new_text is None:
        return False
    res.write_text(new_text, encoding="utf-8")
    return True


def load_register(path: os.PathLike | str = RETIREMENTS) -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        return {"schema": RETIRE_SCHEMA, "policy": RETIRE_POLICY, "entries": []}
    doc = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or not isinstance(doc.get("entries", []), list):
        raise ValueError(f"invalid retirement register: {p}")
    doc.setdefault("schema", RETIRE_SCHEMA)
    doc.setdefault("policy", RETIRE_POLICY)
    doc.setdefault("entries", [])
    if not all(isinstance(e, dict) for e in doc["entries"]):
        raise ValueError(f"invalid retirement register entries: {p}")
    return doc


def _atomic_write_json(path: os.PathLike | str, doc: Dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp",
                                    dir=str(p.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _validate_date(value: Optional[str]) -> str:
    if value is None or str(value).strip() == "":
        return _date.today().isoformat()
    s = str(value).strip()
    try:
        parsed = datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"invalid date {s!r}; expected YYYY-MM-DD") from exc
    if parsed.isoformat() != s:
        raise ValueError(f"invalid date {s!r}; expected YYYY-MM-DD")
    return s


def _validate_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(entry, dict):
        raise ValueError("retirement entry must be an object")
    for field in REQUIRED_ENTRY_FIELDS:
        val = entry.get(field)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"retirement entry missing non-empty '{field}'")
    if not isinstance(entry.get("live_imports"), list):
        raise ValueError("retirement entry missing 'live_imports' list")
    _validate_date(entry.get("date"))
    return entry


def add_retirement_entry(entry: Dict[str, Any],
                         retirements_path: os.PathLike | str = RETIREMENTS) -> Dict[str, Any]:
    """Validate entry, refuse duplicates, append and atomically rewrite register."""
    _validate_entry(entry)
    reg_path = Path(retirements_path)
    reg = load_register(reg_path)
    if any(e.get("file") == entry["file"] for e in reg["entries"]):
        raise ValueError(f"duplicate retirement entry: {entry['file']}")
    reg["entries"].append(entry)
    _atomic_write_json(reg_path, reg)
    return entry


def retire_plan(path: os.PathLike | str, reason: str, replacement: str,
                approver: str, date: Optional[str] = None,
                *, tests_dir: Path = TESTS_DIR, legacy_dir: Path = LEGACY_DIR,
                retirements: os.PathLike | str = RETIREMENTS) -> Dict[str, Any]:
    """Build a retirement plan (no filesystem mutation)."""
    reason = str(reason or "").strip()
    replacement = str(replacement or "").strip()
    approver = str(approver or "").strip()
    for label, val in (("reason", reason),
                       ("replacement_coverage", replacement),
                       ("approver", approver)):
        if not val:
            raise ValueError(f"retire requires non-empty {label}")
    resolved_date = _validate_date(date)
    src = _validate_test_path(path, tests_dir, legacy_dir)
    legacy_root = Path(legacy_dir).resolve()
    dst = legacy_root / src.name
    if dst.exists():
        raise ValueError(f"target already exists: {dst}")
    reg_path = Path(retirements)
    reg = load_register(reg_path)
    if any(e.get("file") == src.name for e in reg["entries"]):
        raise ValueError(f"duplicate retirement entry: {src.name}")
    entry = {
        "file": src.name,
        "reason": reason,
        "replacement_coverage": replacement,
        "approver": approver,
        "date": resolved_date,
        "live_imports": sorted(tiers.live_imports(src)),
    }
    _validate_entry(entry)
    return {"src": src, "dst": dst, "entry": entry, "retirements": reg_path}


def apply_retire(plan: Dict[str, Any],
                 retirements_path: Optional[os.PathLike | str] = None) -> Path:
    """Move source file to legacy and append register entry; restore on failure."""
    moved = apply_retires([plan], retirements_path=retirements_path)
    return moved[0]


def apply_retires(plans: Iterable[Dict[str, Any]],
                  retirements_path: Optional[os.PathLike | str] = None) -> List[Path]:
    plans = list(plans)
    if not plans:
        raise ValueError("no retirement plans")
    reg_path = (Path(retirements_path) if retirements_path is not None
                else Path(plans[0]["retirements"]))
    reg = load_register(reg_path)
    existing = {e.get("file") for e in reg["entries"]}
    names = set()
    for plan in plans:
        entry = plan["entry"]
        _validate_entry(entry)
        name = entry["file"]
        if name in existing or name in names:
            raise ValueError(f"duplicate retirement entry: {name}")
        names.add(name)
        src, dst = Path(plan["src"]), Path(plan["dst"])
        if not src.is_file():
            raise ValueError(f"missing test file: {src}")
        if src.name != dst.name:
            raise ValueError(f"source/target name mismatch: {src.name} vs {dst.name}")
        if dst.exists():
            raise ValueError(f"target already exists: {dst}")
    moved_pairs: List[tuple] = []
    try:
        for plan in plans:
            src, dst = Path(plan["src"]), Path(plan["dst"])
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            moved_pairs.append((src, dst))
        for plan in plans:
            reg["entries"].append(plan["entry"])
        _atomic_write_json(reg_path, reg)
    except Exception:
        for src, dst in reversed(moved_pairs):
            try:
                if dst.exists() and not src.exists():
                    src.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dst), str(src))
            except Exception:
                pass
        raise
    return [Path(p["dst"]) for p in plans]


def _cmd_slow(args: argparse.Namespace, apply_flag: bool) -> int:
    tests_dir, legacy_dir = Path(args.tests_dir), Path(args.legacy_dir)
    plans = []
    for raw in args.paths:
        src = _validate_test_path(raw, tests_dir, legacy_dir)
        text = src.read_text(encoding="utf-8")
        plans.append((src, _apply_slow_marker(text) is not None))
    for src, would_change in plans:
        if not would_change:
            print(f"slow: already marked {src}")
        elif apply_flag:
            mark_slow(src, tests_dir=tests_dir, legacy_dir=legacy_dir)
            print(f"slow: marked {src}")
        else:
            print(f"DRY-RUN would mark slow: {src}")
    if not apply_flag:
        print("DRY-RUN no files modified")
    return 0


def _cmd_retire(args: argparse.Namespace, apply_flag: bool) -> int:
    tests_dir, legacy_dir = Path(args.tests_dir), Path(args.legacy_dir)
    reg_path = Path(args.retirements)
    plans: List[Dict[str, Any]] = []
    seen = set()
    for raw in args.paths:
        plan = retire_plan(raw, args.reason, args.replacement, args.approver,
                           date=args.date, tests_dir=tests_dir,
                           legacy_dir=legacy_dir, retirements=reg_path)
        name = plan["entry"]["file"]
        if name in seen:
            raise ValueError(f"duplicate retirement entry: {name}")
        seen.add(name)
        plans.append(plan)
    for plan in plans:
        print(f"retire plan: {plan['src']} -> {plan['dst']}")
        print(f"  live_imports: {plan['entry']['live_imports']}")
        print("  entry: " + json.dumps(plan["entry"]))
    if not apply_flag:
        print(f"DRY-RUN no files moved, register unchanged ({reg_path})")
        return 0
    apply_retires(plans, retirements_path=reg_path)
    print(f"retired {len(plans)} file(s); register updated: {reg_path}")
    return 0


def _cmd_check() -> int:
    errors = tiers.check()
    if errors:
        for err in errors:
            print(f"RED {err}")
        return 1
    print("PASS test tiers")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    tests_dir = Path(args.tests_dir)
    legacy_dir = Path(args.legacy_dir)
    slow = 0
    if tests_dir.is_dir():
        for f in sorted(tests_dir.glob("test_*.py")):
            try:
                if _is_slow_marked(f.read_text(encoding="utf-8", errors="ignore")):
                    slow += 1
            except OSError:
                continue
    legacy_n = len(list(legacy_dir.glob("test_*.py"))) if legacy_dir.is_dir() else 0
    reg = load_register(args.retirements)
    print(f"slow_marked={slow} legacy={legacy_n} retirements={len(reg['entries'])}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="test_tier_ops.py",
        description="Guarded test-tier/demotion workflow CLI (dry-run by default).")
    ap.add_argument("--apply", action="store_true",
                    help="execute changes (default: dry-run)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_slow = sub.add_parser("slow", help="mark test files slow")
    p_slow.add_argument("paths", nargs="+")
    p_slow.add_argument("--apply", action="store_true")
    p_slow.add_argument("--tests-dir", default=str(TESTS_DIR))
    p_slow.add_argument("--legacy-dir", default=str(LEGACY_DIR))

    p_ret = sub.add_parser("retire", help="move tests to legacy and register")
    p_ret.add_argument("paths", nargs="+")
    p_ret.add_argument("--reason", default="")
    p_ret.add_argument("--replacement", default="")
    p_ret.add_argument("--approver", default="")
    p_ret.add_argument("--date", default=None)
    p_ret.add_argument("--apply", action="store_true")
    p_ret.add_argument("--tests-dir", default=str(TESTS_DIR))
    p_ret.add_argument("--legacy-dir", default=str(LEGACY_DIR))
    p_ret.add_argument("--retirements", default=str(RETIREMENTS))

    sub.add_parser("check", help="run check_test_tiers.check()")

    p_list = sub.add_parser("list", help="summary counts")
    p_list.add_argument("--tests-dir", default=str(TESTS_DIR))
    p_list.add_argument("--legacy-dir", default=str(LEGACY_DIR))
    p_list.add_argument("--retirements", default=str(RETIREMENTS))
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    apply_flag = False
    if "--apply" in raw:
        apply_flag = True
        raw = [a for a in raw if a != "--apply"]
    args = _build_parser().parse_args(raw)
    apply_flag = apply_flag or bool(getattr(args, "apply", False))
    try:
        if args.cmd == "slow":
            return _cmd_slow(args, apply_flag)
        if args.cmd == "retire":
            return _cmd_retire(args, apply_flag)
        if args.cmd == "check":
            return _cmd_check()
        if args.cmd == "list":
            return _cmd_list(args)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
