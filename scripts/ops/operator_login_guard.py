"""H61 MANUAL->guard (PR-14): no new code may read the shared operator login.

Scans codebase/ + scripts/ (.py) for reads of the `.pie_operator` credential
file. Legitimate exclusion contexts (backup exclusion lists, this guard) are
allowlisted by relative path. Exit 1 on any finding.

    conda run -n myenv python scripts/ops/operator_login_guard.py --check
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOW = {"scripts/ops/backup.py", "scripts/ops/operator_login_guard.py",
         "scripts/ops/rehearsal_boundary.py"}
PATTERN = ".pie_operator"
READ_HINTS = ("open(", "read_text", "read_bytes", "Path(", "path(")


def findings(root: Path = ROOT, allow=ALLOW) -> list[dict]:
    out = []
    for base in ("codebase", "scripts"):
        for path in (root / base).rglob("*.py"):
            rel = path.relative_to(root).as_posix()
            if rel in allow or "__pycache__" in rel:
                continue
            for i, line in enumerate(
                    path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if PATTERN in line and any(h in line for h in READ_HINTS):
                    out.append({"file": rel, "line": i, "text": line.strip()[:120]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    bad = findings()
    for f in bad:
        print(f"{f['file']}:{f['line']}  {f['text']}")
    print(f"{len(bad)} finding(s)")
    return 1 if (a.check and bad) else 0


if __name__ == "__main__":
    raise SystemExit(main())
