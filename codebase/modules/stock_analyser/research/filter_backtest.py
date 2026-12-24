"""Pre-registered actual-entry backtest: none vs Filter v1 vs v2 vs v2+profiles.

Population: triggered timeline events with a next-bar entry inside the
(invalidation, target) band and target_pct >= 8 (the D6 auto-buy criteria).
Outcomes come from filter_shadow.simulate_event (single implementation,
mirrors manual_journal.simulate_row). Preregistration hash-locks the arm
definitions and threshold snapshot before any run; `run` refuses on drift.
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
from research.filter_shadow import _stats, load_bars_by_symbol, next_open_entry, simulate_event

PROJECT_ROOT = Path(__file__).resolve().parents[4]
ARMS = ("none", "v1", "v2", "v2_profiles")
POPULATION = ("triggered; next-bar entry exists; invalidation < entry < target; "
              "target_pct >= 8 (from trigger close)")
METRICS = ["n_closed", "expectancy_net46_bps", "median_net46_bps", "hit_rate", "avg_R_gross"]


def _thresholds_snapshot() -> dict:
    consts = {k: getattr(fv, k) for k in (
        "FILTER_VERSION", "TARIFF_PCT", "LOCK_MAX_10", "GAIN10_FAIL", "STREAK_FAIL_NEG",
        "ENTRY_ABOVE_TRIGGER", "FRACTION_ALONG", "REMAINING_MIN", "NET_RR_MIN",
        "GAIN20_MAX", "STREAK_MAX_AFF", "SMA20_DIST_MAX", "VOL_RATIO_MIN",
        "VOL_RATIO_MAX", "MEDIAN_TURNOVER_MIN_LACS", "CLEARANCE_MIN",
        "DELIV_TRIGGER_MIN", "CLOSE_LOC_MIN", "REASON_ORDER")}
    # v1 trial snapshot is frozen pre-v3: exclude the v3-only reason code so
    # the locked params_sha remains reproducible after the v3 extension.
    consts["REASON_ORDER"] = [r for r in consts["REASON_ORDER"] if r != "N7_GAP_RISK"]
    return {**consts, "PATTERN_PROFILES": fv.PATTERN_PROFILES}


def _params_sha() -> str:
    payload = {"arms": list(ARMS), "population": POPULATION, "metrics": METRICS,
               "thresholds": _thresholds_snapshot()}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     default=str).encode()).hexdigest()


def build_prereg() -> dict:
    return {
        "prereg_id": "filter-actual-entry-v1",
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "hypothesis": ("On actual next-open entries, Filter v2 (and v2+pattern profiles) "
                       "improve net46 expectancy vs no filter and vs v1 gates; v1 arm "
                       "isolates the v2 breakout-quality additions (N5/N6/A5)."),
        "population": POPULATION,
        "arms": {
            "none": "all population events",
            "v1": "evaluate_filter(gates='v1', profile={}) PASS only",
            "v2": "evaluate_filter(gates='v2', profile={}) PASS only",
            "v2_profiles": "evaluate_filter(gates='v2') with pattern profiles",
        },
        "metrics": METRICS,
        "thresholds_snapshot": _thresholds_snapshot(),
        "params_sha256": _params_sha(),
    }


def _arm_verdict(arm: str, bars_df, event: dict, entry: float) -> bool:
    if arm == "none":
        return True
    cand = {"pattern": event.get("pattern"), "trigger_date": event.get("date"),
            "level": event.get("level"), "invalidation": event.get("invalidation"),
            "target": event.get("target")}
    if arm == "v1":
        return fv.evaluate_filter(bars_df, cand, asof=event.get("date"),
                                  entry_price=entry, profile={}, gates="v1")["verdict"] == "PASS"
    if arm == "v2":
        return fv.evaluate_filter(bars_df, cand, asof=event.get("date"),
                                  entry_price=entry, profile={}, gates="v2")["verdict"] == "PASS"
    return fv.evaluate_filter(bars_df, cand, asof=event.get("date"),
                              entry_price=entry, gates="v2")["verdict"] == "PASS"


def run_trial(timeline_path: str, db_path: str, limit: int | None = None) -> dict:
    events = json.loads(Path(timeline_path).read_text(encoding="utf-8"))
    trig = [e for e in events if e.get("state") == "triggered"]
    bars_by_symbol = load_bars_by_symbol(db_path)
    panel = load_bhav(db_path)
    panel["date"] = pd.to_datetime(panel["date"])
    frames = {str(s): g.sort_values("date").reset_index(drop=True)
              for s, g in panel.groupby("symbol", sort=True)}
    outcomes: dict[str, list[dict]] = {a: [] for a in ARMS}
    by_pattern: dict[str, list[dict]] = {}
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
        for arm in ARMS:
            if _arm_verdict(arm, frame, event, entry):
                outcomes[arm].append(outcome)
                if arm == "v2_profiles" and outcome.get("status") == "CLOSED":
                    pat = str(event.get("pattern") or "")
                    by_pattern.setdefault(pat, []).append(outcome)
    arms = {}
    for arm in ARMS:
        closed = [o for o in outcomes[arm] if o.get("status") == "CLOSED"]
        stats = _stats(closed)
        stats["n_population_pass"] = len(outcomes[arm])
        stats["n_non_closed"] = len(outcomes[arm]) - len(closed)
        arms[arm] = stats
    return {"population_n": population_n, "arms": arms,
            "v2_profiles_by_pattern": {p: _stats(rows) for p, rows in sorted(by_pattern.items())}}


def verify_prereg(prereg: dict) -> list[str]:
    errs = []
    if prereg.get("params_sha256") != _params_sha():
        errs.append("params_sha256 mismatch (thresholds/arms drifted since preregistration)")
    if prereg.get("thresholds_snapshot") != _thresholds_snapshot():
        errs.append("thresholds_snapshot mismatch vs current filter_v1 constants/profiles")
    return errs


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Hash-locked Filter v1/v2 actual-entry backtest.")
    parser.add_argument("--timeline", default="data/pattern_timeline.json")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--prereg", default="codebase/modules/stock_analyser/research/filter_trial_prereg.json")
    parser.add_argument("--trials", default="codebase/modules/stock_analyser/research/filter_trials.jsonl")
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
