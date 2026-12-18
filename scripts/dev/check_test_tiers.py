"""H80 guard (TST-03): the regression-coverage policy, enforced.

Policy: no test leaves CI permanently. Checks:
1. Demoted-but-live detector — every test under legacy_project_docs/tests/
   that imports a live root (modules/agent_core/kernel/development/
   data_vault/model_discovery/scripts) must have a retirement entry in
   test_retirements.json (reason, replacement coverage, approver, date).
2. Slow-tier staleness — ci_slow_run.json must exist and be <=14d old
   (weekly cadence, 2 missed runs = RED).
3. Slow inventory non-vacuity — at least one slow-marked test in tests/.
Exit 1 with RED lines on any violation; prints examined counts either way.
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
LEGACY_DIR = ROOT / "legacy_project_docs/tests"
RETIREMENTS = ROOT / "system_devpt_reports/sim_twn/test_retirements.json"
SLOW_RECORD = ROOT / "system_devpt_reports/sim_twn/ci_slow_run.json"
TESTS_DIR = ROOT / "tests"
LIVE_ROOTS = {"modules", "agent_core", "kernel", "development",
              "data_vault", "model_discovery", "scripts"}
REQUIRED_FIELDS = ("reason", "replacement_coverage", "approver", "date")
MAX_SLOW_AGE_DAYS = 14.0


def live_imports(path: Path) -> set:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, SyntaxError):
        return set()
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots & LIVE_ROOTS


def load_retirements(path: Path = RETIREMENTS) -> Dict[str, dict]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return {e.get("file"): e for e in doc.get("entries") or []
            if isinstance(e, dict) and e.get("file")}


def demoted_but_live(legacy_dir: Path = LEGACY_DIR,
                     retirements: Optional[Dict[str, dict]] = None) -> List[str]:
    """Legacy test files importing live modules without a retirement entry."""
    regs = retirements if retirements is not None else load_retirements()
    out = []
    for f in sorted(Path(legacy_dir).glob("test_*.py")):
        live = live_imports(f)
        if live and f.name not in regs:
            out.append(f.name)
    return out


def slow_status(record: Optional[dict], now: Optional[datetime] = None,
                max_age_days: float = MAX_SLOW_AGE_DAYS) -> str:
    if not record or not record.get("generated_at"):
        return "RED-never-run"
    try:
        gen = datetime.fromisoformat(str(record["generated_at"]))
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=timezone.utc)
    except ValueError:
        return "RED-never-run"
    now = now or datetime.now(timezone.utc)
    age = (now - gen).total_seconds() / 86400
    return "RED-stale" if age > max_age_days else "ok"


def slow_inventory(tests_dir: Path = TESTS_DIR) -> int:
    n = 0
    for f in Path(tests_dir).glob("test_*.py"):
        try:
            n += f.read_text(encoding="utf-8", errors="ignore").count(".mark.slow")
        except OSError:
            continue
    return n


def check(legacy_dir: Path = LEGACY_DIR, retirements_path: Path = RETIREMENTS,
          slow_record: Optional[dict] = None, now: Optional[datetime] = None) -> List[str]:
    errors: List[str] = []
    regs = load_retirements(retirements_path)
    legacy_files = {f.name for f in Path(legacy_dir).glob("test_*.py")}
    for name in demoted_but_live(legacy_dir, regs):
        errors.append(f"demoted-but-live without retirement entry: {name}")
    for name, entry in sorted(regs.items()):
        if name not in legacy_files:
            errors.append(f"stale retirement entry (no such legacy file): {name}")
        for field in REQUIRED_FIELDS:
            if not str(entry.get(field) or "").strip():
                errors.append(f"{name}: retirement entry missing '{field}'")
    if slow_inventory() == 0:
        errors.append("slow inventory empty (non-vacuity: no slow-marked tests)")
    rec = slow_record
    if rec is None:
        try:
            rec = json.loads(Path(SLOW_RECORD).read_text(encoding="utf-8"))
        except Exception:
            rec = None
    status = slow_status(rec, now=now)
    if status != "ok":
        errors.append(f"slow tier {status} (cadence weekly, stale >{MAX_SLOW_AGE_DAYS:.0f}d)")
    return errors


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="default mode")
    ap.add_argument("--legacy-dir", default=str(LEGACY_DIR))
    ap.add_argument("--retirements", default=str(RETIREMENTS))
    args = ap.parse_args(argv)
    legacy = Path(args.legacy_dir)
    regs = load_retirements(Path(args.retirements))
    errors = check(legacy_dir=legacy, retirements_path=Path(args.retirements))
    n_legacy = len(list(legacy.glob("test_*.py")))
    print(f"test tiers: legacy={n_legacy} files, retirements={len(regs)}, "
          f"slow-marked={slow_inventory()}, demoted_uncovered={len(demoted_but_live(legacy, regs))}")
    if errors:
        for e in errors:
            print(f"RED {e}")
        return 1
    print("PASS no test leaves CI permanently (slow cadence + retirement register)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
