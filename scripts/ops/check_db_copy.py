"""CI guard (H40 A7): no file-level copy of a live SQLite database.

Raw `shutil.copy`/`os.replace` of a `*.db` file, or deleting `-wal`/`-shm`
sidecars of a live database, can corrupt SQLite. Use the online backup API
(`scripts/ops/backup.py`, `sqlite3.Connection.backup`) or a sandbox copy.

    python scripts/ops/check_db_copy.py [--check]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN = ("codebase", "scripts")
# Restore drills may copy a *snapshot*; tests and sandboxes are allowed.
ALLOW_FILES = {
    "scripts/ops/backup.py",
    "scripts/kernel/smoke_kernel.py",  # seeds via sqlite3.backup into a temp root
}
COPY_RE = re.compile(r"(shutil\.copy(file|2)?|os\.replace|os\.rename)\s*\([^)\n]*\.db\b")
# Touching SQLite sidecars at all is the hazard: deleting/moving them corrupts
# the database. Allowlisted file above is the only legitimate use (sandbox seed).
WAL_RE = re.compile(r"[\"']-(wal|shm)[\"']")
# Filename predicates ("-wal" in low, name.endswith("-shm")) classify names
# and never touch sidecars; still flag the line if it also performs an action.
WAL_PREDICATE_RE = re.compile(
    r"""(?:["']-(?:wal|shm)["']\s+(?:not\s+)?in\b|"""
    r"""(?:startswith|endswith)\s*\([^)]*["']-(?:wal|shm)["'])""")
WAL_ACTION_RE = re.compile(
    r"(?i)\b(?:unlink|remove|rename|replace|rmtree|rmdir|move|delete)\b")
SKIP_RE = re.compile(r"(tempfile|mkdtemp|scratch|/tmp/|tmp /|dest\b)")


def scanned_count(root: Path = ROOT) -> int:
    return sum(1 for base in SCAN for _ in (root / base).rglob("*.py"))


def findings(root: Path = ROOT) -> list[dict]:
    out = []
    for base in SCAN:
        for path in (root / base).rglob("*.py"):
            rel = path.relative_to(root).as_posix()
            if rel in ALLOW_FILES:
                continue
            for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                if COPY_RE.search(line) and not SKIP_RE.search(line):
                    out.append({"file": rel, "line": i, "rule": "live-db-copy", "text": line.strip()[:120]})
                elif WAL_RE.search(line) and not (
                        WAL_PREDICATE_RE.search(line)
                        and not WAL_ACTION_RE.search(line)):
                    out.append({"file": rel, "line": i, "rule": "wal-sidecar-delete", "text": line.strip()[:120]})
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    bad = findings()
    for f in bad:
        print(f"{f['file']}:{f['line']}  [{f['rule']}]  {f['text']}")
    scanned = scanned_count()
    print(f"{len(bad)} finding(s); files_scanned={scanned}")
    # H71 non-vacuity: examining nothing is red under --check.
    return 1 if (a.check and (bad or not scanned)) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
