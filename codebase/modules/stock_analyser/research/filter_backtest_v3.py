"""Pre-registered v3 gap-risk trial: v2 vs v2+N7_GAP_RISK on actual entries.

Separate preregistration/ledger from filter-actual-entry-v1 (locked, sha
0e9efd12…). Arms here: "v2" (profiles, no N7) vs "v3" (profiles + N7).
Population identical to v1 trial: triggered, next-bar entry in band,
target_pct >= 8. Run refuses on prereg drift, exactly like filter_backtest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from data.nse_bhav import load_bhav
from research import filter_v1 as fv
from research.filter_backtest import POPULATION, _thresholds_snapshot
from research.filter_shadow import _stats, load_bars_by_symbol, next_open_entry, simulate_event

ARMS = ("v2", "v3")
METRICS = ["n_closed", "expectancy_net46_bps", "median_net46_bps", "hit_rate", "avg_R_gross"]


def _params_sha() -> str:
    payload = {"arms": list(ARMS), "population": POPULATION, "metrics": METRICS,
               "thresholds": _thresholds_snapshot(),
               "gap": {"GAP_ATR_PCT_MAX": fv.GAP_ATR_PCT_MAX,
                       "GAP_WORST_60_MAX": fv.GAP_WORST_60_MAX}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     default=str).encode()).hexdigest()


def build_prereg() -> dict:
    return {
        "prereg_id": "filter-gaprisk-v3",
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "hypothesis": ("Adding N7_GAP_RISK (ATR14% > 4% or worst 60-bar overnight "
                       "gap < -5%) to v2 improves net46 expectancy and cuts "
                       "gap-through-stop tail losses on actual next-open entries."),
        "population": POPULATION,
        "arms": {
            "v2": "evaluate_filter(gates='v2') with pattern profiles, PASS only",
            "v3": "evaluate_filter(gates='v3') with pattern profiles, PASS only",
        },
        "metrics": METRICS,
        "thresholds_snapshot": _thresholds_snapshot(),
        "gap_thresholds": {"GAP_ATR_PCT_MAX": fv.GAP_ATR_PCT_MAX,
                           "GAP_WORST_60_MAX": fv.GAP_WORST_60_MAX},
        "params_sha256": _params_sha(),
    }


def verify_prereg(prereg: dict) -> list[str]:
    errs = []
    if prereg.get("params_sha256") != _params_sha():
        errs.append("params_sha256 mismatch (thresholds/arms drifted since preregistration)")
    if prereg.get("thresholds_snapshot") != _thresholds_snapshot():
        errs.append("thresholds_snapshot mismatch vs current filter_v1 constants/profiles")
    if prereg.get("gap_thresholds") != {"GAP_ATR_PCT_MAX": fv.GAP_ATR_PCT_MAX,
                                        "GAP_WORST_60_MAX": fv.GAP_WORST_60_MAX}:
        errs.append("gap_thresholds mismatch vs current filter_v1 gap constants")
    return errs


def run_trial(timeline_path: str, db_path: str, limit: int | None = None) -> dict:
    events = json.loads(Path(timeline_path).read_text(encoding="utf-8"))
    trig = [e for e in events if e.get("state") == "triggered"]
    bars_by_symbol = load_bars_by_symbol(db_path)
    panel = load_bhav(db_path)
    panel["date"] = pd.to_datetime(panel["date"])
    frames = {str(s): g.sort_values("date").reset_index(drop=True)
              for s, g in panel.groupby("symbol", sort=True)}
    outcomes: dict[str, list[dict]] = {a: [] for a in ARMS}
    gate_tail: dict[str, dict] = {}  # N7-only rejects: v3 fails, v2 passes
    population_n = 0
    for event in trig:
        if limit and population_n >= limit:
            break
        symbol = str(event.get("symbol") or "")
        bars = bars_by_symbol.get(symbol)
        nxt = next_open_entry(bars, event)
        if not nxt:
            continue
        entry = nxt[1]
        try:
            inv = float(event["invalidation"])
            tgt = float(event["target"])
            tp = float(event.get("target_pct")) if event.get("target_pct") is not None else (
                (tgt / float(event["close"]) - 1) * 100 if event.get("close") else None)
        except (KeyError, TypeError, ValueError):
            continue
        if tp is None or tp < 8 or not (inv < entry < tgt):
            continue
        population_n += 1
        outcome = simulate_event(bars, event)
        frame = frames.get(symbol)
        if frame is None:
            continue
        cand = {"pattern": event.get("pattern"), "trigger_date": event.get("date"),
                "level": event.get("level"), "invalidation": inv, "target": tgt}
        v2 = fv.evaluate_filter(frame, cand, asof=event.get("date"),
                                entry_price=entry, gates="v2")
        v3 = fv.evaluate_filter(frame, cand, asof=event.get("date"),
                                entry_price=entry, gates="v3")
        if v2["verdict"] == "PASS":
            outcomes["v2"].append(outcome)
        if v3["verdict"] == "PASS":
            outcomes["v3"].append(outcome)
        if v2["verdict"] == "PASS" and v3["verdict"] == "REJECT" \
                and "N7_GAP_RISK" in (v3["reasons"] or []):
            gate_tail.setdefault("n7_only_rejects", []).append(outcome)
    arms = {}
    for arm in ARMS:
        closed = [o for o in outcomes[arm] if o.get("status") == "CLOSED"]
        stats = _stats(closed)
        stats["n_population_pass"] = len(outcomes[arm])
        stats["n_non_closed"] = len(outcomes[arm]) - len(closed)
        arms[arm] = stats
    tail_closed = [o for o in gate_tail.get("n7_only_rejects", [])
                   if o.get("status") == "CLOSED"]
    return {"population_n": population_n, "arms": arms,
            "n7_only_rejects": _stats(tail_closed)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Hash-locked Filter v3 gap-risk trial.")
    parser.add_argument("--timeline", default="data/pattern_timeline.json")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--prereg", default="codebase/modules/stock_analyser/research/filter_gaprisk_prereg.json")
    parser.add_argument("--trials", default="codebase/modules/stock_analyser/research/filter_gaprisk_trials.jsonl")
    parser.add_argument("--limit", type=int, help="smoke-run first N population events")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preregister")
    sub.add_parser("run")
    args = parser.parse_args(argv)
    prereg_path = Path(args.prereg)
    if args.cmd == "preregister":
        prereg = build_prereg()
        prereg_path.parent.mkdir(parents=True, exist_ok=True)
        prereg_path.write_text(json.dumps(prereg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"prereg_id": prereg["prereg_id"], "params_sha256": prereg["params_sha256"],
                          "path": str(prereg_path)}))
        return 0
    if not prereg_path.exists():
        print("run refused: preregistration missing (run `preregister` first)", file=sys.stderr)
        return 2
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    errs = verify_prereg(prereg)
    if errs:
        print("run refused: " + "; ".join(errs), file=sys.stderr)
        return 2
    result = run_trial(args.timeline, args.db, limit=args.limit)
    line = {"ts": datetime.now(timezone.utc).isoformat(), "prereg_id": prereg["prereg_id"],
            "params_sha256": prereg["params_sha256"], **result}
    trials_path = Path(args.trials)
    trials_path.parent.mkdir(parents=True, exist_ok=True)
    with trials_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")
    print(json.dumps(line))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
