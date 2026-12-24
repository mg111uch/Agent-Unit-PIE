#!/usr/bin/env python3
"""Add per-position entry rationale to data/manual_replay.json from screener metrics."""
import json
from pathlib import Path

ROOT = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
session = json.loads((ROOT / "data/manual_replay.json").read_text())
cands = {r["symbol"]: r for r in json.load(open("/tmp/opencode/candidates_20200630.json"))}
for p in session["positions"]:
    c = cands[p["symbol"]]
    g = p["pattern_geom"]
    if p["pattern"].startswith("P1"):
        why = (f"P1 base breakout: 30-session base {g['start_date']}..{g['end_date']} "
               f"range {g['bottom']:.1f}-{g['top']:.1f} ({c.get('base_range_pct', 0)*100:.1f}%), "
               f"breakout close {c['close']:.2f} on {p['trigger_date']} on volume "
               f"{c.get('vol_ratio')}x the 20d average. Target {p['target']:.1f} = measured move "
               f"(+{p['target_pct']:.1f}%); invalidation {p['invalidation']:.1f} = base high (close below exits). "
               f"RS percentile {c.get('rs_pct20')} (weak — entry accepted on structure, noted), "
               f"weekly structure pass, quality score {c.get('quality_score')}.")
    else:
        why = (f"P5 gap continuation: gapped +{c.get('gap_pct', 0)*100:.2f}% on {p['trigger_date']} "
               f"(open {g['gap_open']:.2f} vs prev close {p['invalidation']:.2f}), held ≥75% of the gap "
               f"on day 1 and no fill below gap reference for 3 sessions (confirmation {g['end_date']}). "
               f"Target {p['target']:.1f} (+{p['target_pct']:.1f}% measured from gap day); invalidation "
               f"{p['invalidation']:.2f} = gap reference (prev close). RS percentile {c.get('rs_pct20')}, "
               f"weekly structure pass, quality score {c.get('quality_score')}. "
               f"Entered at next open after confirmation ({p['entry_date']} @{p['entry_price']}).")
    p["rationale"] = why
    print(p["symbol"], "rationale chars:", len(why))
(ROOT / "data/manual_replay.json").write_text(json.dumps(session, indent=1))
print("updated")
