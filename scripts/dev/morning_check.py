#!/usr/bin/env python3
"""One-call fresh-session orientation: doctor + ledger parity + census +
evening state + round digest tail. Compact JSON; read-only except the
census rebuild (shell_census writes its sidecar, same as its CLI)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


def _run(args, timeout=300):
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main() -> int:
    out = {}
    # 1. kernel doctor (text) — extract lines + overall
    rc, txt = _run([PY, "scripts/kernel/topic_ops.py", "doctor"])
    lines = [ln.strip() for ln in txt.splitlines()
             if any(k in ln for k in ("registry", "default pins", "log rows",
                                      "overall", "ISSUE:"))]
    out["doctor_rc"] = rc
    out["doctor"] = lines[:14]
    # 2. ledger parity strict
    rc, txt = _run([PY, "scripts/dev/ledger_parity_check.py", "--strict"])
    try:
        d = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])
        out["ledger_parity"] = {"ok": d.get("ok"), "plan": d.get("plan_state_count"),
                                "kernel": d.get("kernel_handout_log_count")}
    except Exception:
        out["ledger_parity"] = {"ok": False, "raw_tail": txt.strip().splitlines()[-2:]}
    # 3. census sidecar (rebuild via shell_census if available)
    census = ROOT / "data/reports/shell_pattern_census.json"
    if (ROOT / "scripts/dev/shell_census.py").exists():
        _run([PY, "scripts/dev/shell_census.py"])
    if census.exists():
        d = json.loads(census.read_text())
        out["census"] = {"at": d.get("at"), "scripts_24h": d.get("scripts_24h"),
                         "top_tools": [t.get("tool") for t in (d.get("top_tools") or [])[:3]]}
    # 4. evening loop state + receipts tail
    state = ROOT / "data/evening_loop_state.json"
    out["evening_state"] = json.loads(state.read_text()) if state.exists() else None
    ev = ROOT / "data/evening_loop.jsonl"
    if ev.exists():
        out["evening_last"] = ev.read_text().strip().splitlines()[-1][:220]
    # 5. round digest tail
    dig = ROOT / "data/reports/round_digest.jsonl"
    if dig.exists():
        out["round_digest_tail"] = dig.read_text().strip().splitlines()[-1][:220]
    # 6. bhav freshness
    import sqlite3
    con = sqlite3.connect(f"file:{ROOT}/data/bhav_copy.db?mode=ro", uri=True)
    out["bhav_max_date"] = con.execute("SELECT MAX(date) FROM bhav_eq").fetchone()[0]
    con.close()
    out["ok"] = bool(out.get("ledger_parity", {}).get("ok"))
    print(json.dumps(out, indent=1, default=str))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
