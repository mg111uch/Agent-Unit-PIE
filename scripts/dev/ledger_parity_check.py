#!/usr/bin/env python3
"""PLAN_STATE vs kernel handout_log parity (ARCH-D01 increment).

PLAN_STATE.md is hand-maintained markdown; kernel.db `project_history`
holds handout_log nodes. This checker reports handout ids present on one
side only (drift), so the two truths can't silently diverge. Report-only
by default; --strict exits 1 on any drift.

    conda run -n myenv python scripts/dev/ledger_parity_check.py [--strict]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_STATE = ROOT / "system_devpt_reports/sim_twn/PLAN_STATE.md"
ID_RE = re.compile(r"\b(H\d{2,4}|D_\d{3})\b")


def plan_state_ids() -> set[str]:
    text = PLAN_STATE.read_text(encoding="utf-8", errors="ignore")
    rows = set(re.findall(r"^\| (H\d+|D_\d+) \|", text, flags=re.M))
    sections = set(re.findall(r"^## (H\d+|D_\d+)\b", text, flags=re.M))
    return rows | sections


def kernel_ids() -> set[str]:
    con = sqlite3.connect(f"file:{ROOT}/data/kernel.db?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT title, metadata_json FROM semantic_nodes "
            "WHERE topic_id='project_history'").fetchall()
    finally:
        con.close()
    ids = set()
    for title, meta in rows:
        md = {}
        try:
            md = json.loads(meta or "{}")
        except Exception:
            pass
        if md.get("kind") != "handout_log":
            continue
        m = ID_RE.search(title or "")
        if m:
            ids.add(m.group(1))
    return ids


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    plan, kern = plan_state_ids(), kernel_ids()
    report = {
        "plan_state_count": len(plan),
        "kernel_handout_log_count": len(kern),
        "missing_in_kernel": sorted(plan - kern),
        "missing_in_plan_state": sorted(kern - plan),
    }
    report["ok"] = not report["missing_in_kernel"] and not report["missing_in_plan_state"]
    print(json.dumps(report, indent=1))
    return 1 if (a.strict and not report["ok"]) else 0


if __name__ == "__main__":
    sys.exit(main())
