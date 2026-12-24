#!/usr/bin/env python3
"""Extend data/manual_replay.json positions with pattern geometry for chart annotation."""
import json, sqlite3
from pathlib import Path

ROOT = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
session = json.loads((ROOT / "data/manual_replay.json").read_text())
con = sqlite3.connect(f"file:{ROOT}/data/bhav_copy.db?mode=ro", uri=True)
for p in session["positions"]:
    bars = con.execute(
        "SELECT date,open,high,low,close FROM bhav_eq WHERE series='EQ' AND symbol=? ORDER BY date",
        (p["symbol"],)).fetchall()
    dates = [b[0] for b in bars]
    ti = dates.index(p["trigger_date"])
    if p["pattern"].startswith("P1"):
        base = bars[ti - 30:ti]
        p["pattern_geom"] = {
            "kind": "P1", "start_date": base[0][0], "end_date": base[-1][0],
            "top": max(b[2] for b in base), "bottom": min(b[3] for b in base),
            "mark_date": p["trigger_date"],
            "label": f"P1 base {base[0][0]}..{base[-1][0]} breakout {p['trigger_date']}"}
    else:
        gap = bars[ti]
        p["pattern_geom"] = {
            "kind": "P5", "start_date": p["trigger_date"], "end_date": dates[ti + 2],
            "top": gap[2], "bottom": gap[3], "mark_date": p["trigger_date"],
            "gap_open": gap[1],
            "label": f"P5 gap {p['trigger_date']} open {gap[1]} hold/no-fill"}
    print(p["symbol"], p["pattern_geom"]["kind"], p["pattern_geom"]["start_date"], "->", p["pattern_geom"]["end_date"])
(ROOT / "data/manual_replay.json").write_text(json.dumps(session, indent=1))
print("updated")
