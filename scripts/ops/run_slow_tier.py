"""H80 slow-tier runner: executes every slow-marked test once and records
evidence counts to ci_slow_run.json (consumed by the State Brief tier table
and scripts/dev/check_test_tiers.py staleness rule).

Designed to run as an orchestrator job (weekly cadence, shipped disabled):
  orchestrator.py submit --type slow-tests --entrypoint scripts/ops/run_slow_tier.py --arg @PY@ --arg scripts/ops/run_slow_tier.py
  orchestrator.py worker --once
Standalone too: conda run -n myenv python scripts/ops/run_slow_tier.py
Exit code mirrors pytest (0 = all slow tests passed).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "system_devpt_reports/sim_twn/ci_slow_run.json"
PY = sys.executable


def _counts(text: str) -> dict:
    out = {}
    for pat, key in ((r"(\d+) failed", "failed"), (r"(\d+) passed", "passed"),
                     (r"(\d+) skipped", "skipped"), (r"(\d+) errors?", "errors")):
        m = re.search(pat, text)
        out[key] = int(m.group(1)) if m else 0
    return out


def run(out_path: Path = OUT, timeout: int = 1800) -> dict:
    cmd = [PY, "-m", "pytest", "-q", "-o", "addopts=", "-n", "4",
           "--dist", "loadfile", "-m", "slow"]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                       timeout=timeout)
    text = (p.stdout or "") + (p.stderr or "")
    failed = sorted(set(re.findall(r"^FAILED (\S+)", text, flags=re.M)))
    rec = {
        "schema": "ci_slow_run/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "command": "pytest -q -o addopts= -n 4 --dist loadfile -m slow",
        "rc": p.returncode,
        "overall": "pass" if p.returncode == 0 else "fail",
        "duration_s": round(time.time() - t0, 1),
        "counts": _counts(text),
        "failed_nodeids": failed,
        "summary_tail": "\n".join(text.strip().splitlines()[-3:]),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"slow tier: {rec['overall']} counts={rec['counts']} "
          f"duration={rec['duration_s']}s -> {out_path}")
    return rec


def main() -> int:
    rec = run()
    return int(rec["rc"])


if __name__ == "__main__":
    raise SystemExit(main())
