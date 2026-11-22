"""One command to run the whole test suite (H01).

    conda run -n myenv python scripts/ops/run_tests.py

Uses pytest when it is installed; otherwise falls back to stdlib unittest,
which is what the existing suite uses. Extra args are forwarded.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list) -> int:
    try:
        import pytest  # noqa: F401
        cmd = [sys.executable, "-m", "pytest", *argv]
    except ModuleNotFoundError:
        cmd = [sys.executable, "-m", "unittest", "discover",
               "-s", "tests", "-t", ".", "-v", *argv]
    print("+", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
