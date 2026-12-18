"""H86: generate the privacy data map (one command, deterministic).

    conda run -n myenv python scripts/dev/privacy_data_map.py [--check]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import privacy  # noqa: E402

MD = ROOT / "system_devpt_reports/economy/privacy_data_map.md"
JS = ROOT / "system_devpt_reports/economy/privacy_data_map.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="fail if the live economy schema has unmapped contact tables")
    a = ap.parse_args(argv)
    if a.check:
        problems = privacy.guard_problems()
        for p in problems:
            print("FAIL:", p)
        print("privacy data-map guard:", "PASS" if not problems else "RED")
        return 1 if problems else 0
    privacy.write_data_map(MD, JS)
    print(f"data map -> {MD} + {JS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
