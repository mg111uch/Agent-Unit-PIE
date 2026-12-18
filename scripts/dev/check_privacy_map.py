"""H86/PRIV-01 guard: every contact-bearing economy table has a data-map entry.

    conda run -n myenv python scripts/dev/check_privacy_map.py [--check]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts/dev"))

from modules.economy import privacy  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    problems = privacy.guard_problems()
    examined = len(privacy.DATA_STORES)
    for p in problems:
        print("FAIL:", p)
    ok = not problems and examined > 0
    print(f"privacy map guard: {'PASS' if ok else 'RED'} "
          f"({examined} mapped stores examined)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
