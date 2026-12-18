"""Regenerate the H81 D2 readiness packet (derived-docs chain step).

Thin wrapper around modules.economy.readiness_packet.generate() with the
canonical output dir; prints the files + inputs hash. Run standalone or via
pie.derived_regen (step 'readiness_packet', before state_brief).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import readiness_packet as rp  # noqa: E402

OUT = ROOT / "system_devpt_reports/economy/pilot_packet"


def main() -> int:
    result = rp.generate(OUT)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
