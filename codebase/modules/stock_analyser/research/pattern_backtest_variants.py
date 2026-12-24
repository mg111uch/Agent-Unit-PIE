#!/usr/bin/env python3
"""Pre-registered target/exit variants for P1/P5 (PAPER plan §7, 2026-12-20).

Each variant is its OWN trial (own params hash, appended to the shared
pattern_trials.jsonl with trial_type="variant"). Base mechanics (scan,
entry_next-open, artifact guard, costs, placebo geometry) are imported
from pattern_backtest.py and unchanged; only exit/target logic varies:

  be1r      P5: stop rises to breakeven+cost buffer after +1R unfavourable-free rise
  partial   P5: book 50% at +1R, remainder with breakeven stop
  resistcap P1+P5: target capped at prior 250-bar high (measured move overshoots supply)
  time5     P5: time-stop 5 sessions instead of 15
  r2filter  P1+P5: only enter when (target-entry)/(entry-invalidation) >= 2

Register first (`--preregister-variants`), then `--run-variants` (refuses
on params-hash mismatch). No tuning after seeing results: a variant that
fails is recorded, not adjusted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from research.pattern_backtest import (PARAMS, _adv, _metrics, entry_skip,
                                       params_sha, placebo_p, scan_symbol_p1,
                                       scan_symbol_p5, summarize_pattern,
                                       twin_targets)

ROOT = Path(__file__).resolve().parents[4]
PREREG_PATH = ROOT / "codebase/modules/stock_analyser/research/pattern_prereg_variants.json"
TRIALS_PATH = ROOT / "codebase/modules/stock_analyser/research/pattern_trials.jsonl"

VARIANTS = {
    "be1r": {"patterns": ["P5"], "description": "breakeven stop (entry*1.0046) after +1R"},
    "partial": {"patterns": ["P5"], "description": "book 50% at +1R, remainder breakeven-stopped"},
    "resistcap": {"patterns": ["P1", "P5"], "description": "target capped at prior 250-bar high"},
    "time5": {"patterns": ["P5"], "description": "time-stop 5 sessions"},
    "r2filter": {"patterns": ["P1", "P5"], "description": "entry only if reward:risk >= 2"},
}
BE_BUFFER = 1.0046  # entry * (1 + 46bps) breakeven buffer


def variants_sha() -> str:
    doc = {"variants": VARIANTS, "base_params_sha": params_sha()}
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()


def write_prereg_variants(path: Path = PREREG_PATH) -> dict:
    doc = {"variants": VARIANTS, "base_params_sha": params_sha(),
           "variants_sha": variants_sha(),
           "created": datetime.now(timezone.utc).isoformat()}
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("variants_sha") != doc["variants_sha"]:
            raise SystemExit("preregistration exists with different variants_sha — refusing overwrite")
        return old
    path.write_text(json.dumps(doc, indent=2))
    return doc


def require_prereg_variants(path: Path = PREREG_PATH) -> dict:
    if not path.exists():
        raise SystemExit("missing variant preregistration — run --preregister-variants first")
    doc = json.loads(path.read_text())
    if doc.get("variants_sha") != variants_sha():
        raise SystemExit("variant params changed since preregistration — refusing to run")
    return doc


def simulate_variant(bars: dict, entry_idx: int, entry: float, target: float,
                     invalidation: float, variant: str) -> dict:
    open_, high, low, close = bars["open"], bars["high"], bars["low"], bars["close"]
    time_stop = 5 if variant == "time5" else PARAMS["time_stop_sessions"]
    risk = entry - invalidation
    inv = invalidation
    one_r = entry + risk if risk > 0 else None
    booked_price = None
    be_active = variant in ("be1r", "partial")
    for i in range(entry_idx, len(close)):
        session = i - entry_idx + 1
        if open_[i] < inv:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_invalidation"
        elif open_[i] >= target:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_target"
        elif high[i] >= target:
            exit_idx, exit_price, reason = i, float(target), "target"
        else:
            # +1R activation (be1r / partial) before invalidation check
            if be_active and one_r is not None and high[i] >= one_r:
                if variant == "partial" and booked_price is None:
                    booked_price = float(one_r)
                inv = max(inv, entry * BE_BUFFER)
            if close[i] < inv:
                exit_idx, exit_price, reason = i, float(close[i]), "invalidation"
            elif session >= time_stop:
                exit_idx, exit_price, reason = i, float(close[i]), "time_stop"
            else:
                continue
        hold = slice(entry_idx, exit_idx + 1)
        # recompute hold range below for partial (exit_idx defined in all paths)
        final_exit = exit_price
        if booked_price is not None:
            final_exit = 0.5 * booked_price + 0.5 * exit_price
            reason = f"partial+{reason}"
        return {"exit_idx": exit_idx, "exit": final_exit, "reason": reason,
                "MAE_pct": float(np.min(low[hold]) / entry - 1),
                "MFE_pct": float(np.max(high[hold]) / entry - 1)}
    final_exit = float(close[-1])
    if booked_price is not None:
        final_exit = 0.5 * booked_price + 0.5 * final_exit
    return {"exit_idx": len(close) - 1, "exit": final_exit, "reason": "data_end",
            "MAE_pct": float(np.min(low[entry_idx:]) / entry - 1),
            "MFE_pct": float(np.max(high[entry_idx:]) / entry - 1)}


def build_variant_trades(pattern: str, symbol: str, bars: dict, events: list[dict],
                         artifacts: set[int], variant: str) -> tuple[list[dict], Counter]:
    trades, skipped = [], Counter()
    open_, high = bars["open"], bars["high"]
    for event in events:
        entry_idx = event["entry_idx"]
        if entry_idx >= len(open_):
            skipped["no_bars_after_entry"] += 1
            continue
        entry = float(open_[entry_idx])
        target = float(event["target"])
        if variant == "resistcap":
            lo_idx = max(0, event["idx"] - 250)
            if event["idx"] > lo_idx:
                target = min(target, float(np.max(high[lo_idx:event["idx"]])))
        reason = entry_skip(entry, target, event["invalidation"], entry_idx, len(open_))
        if reason:
            skipped[reason] += 1
            continue
        if variant == "r2filter":
            risk = entry - event["invalidation"]
            if risk <= 0 or (target - entry) / risk < 2.0:
                skipped["r2_filter"] += 1
                continue
        sim = simulate_variant(bars, entry_idx, entry, target,
                               event["invalidation"], variant)
        window_start = max(0, event["idx"] - 30)
        if entry_idx in artifacts or any(window_start <= a <= sim["exit_idx"] for a in artifacts):
            skipped["corp_action"] += 1
            continue
        row = {"symbol": symbol, "pattern": pattern, "entry_idx": entry_idx, "entry": entry,
               "target": target, "invalidation": event["invalidation"],
               "exit_idx": sim["exit_idx"], "exit": sim["exit"], "exit_reason": sim["reason"],
               "entry_date": str(bars["date"][entry_idx])[:10]}
        row.update(_metrics(sim, entry, sim["exit"], event["invalidation"]))
        if variant == "partial" and str(sim["reason"]).startswith("partial+"):
            # The flat round-trip model charges ONE exit leg; a partial exit has
            # two sells (booked half + final half). Charge half the round-trip
            # tariff (11.5 bps) on the booked leg. Flat-model consistent; the
            # per-sell DP flat fee is approximated by this bps split.
            for key in ("net46", "net92"):
                if row.get(key) is not None:
                    row[key] = round(row[key] - 11.5, 4)
        trades.append(row)
    return trades, skipped


def _placebo_variant_means(trades, bars_by_symbol, pools, variant, seed=PARAMS["placebo_seed"],
                           iterations=PARAMS["placebo_twins"]) -> list[float]:
    rng = random.Random(seed)
    means = []
    for _ in range(iterations):
        values = []
        for trade in trades:
            pool = pools.get(trade["symbol"]) or []
            if not pool:
                continue
            idx = pool[rng.randrange(len(pool))]
            bars = bars_by_symbol[trade["symbol"]]
            entry = float(bars["open"][idx])
            target, invalidation = twin_targets(trade["entry"], trade["target"],
                                                trade["invalidation"], entry)
            if variant == "resistcap":
                lo_idx = max(0, idx - 250)
                if idx > lo_idx:
                    target = min(target, float(np.max(bars["high"][lo_idx:idx])))
            if variant == "r2filter":
                risk = entry - invalidation
                if risk <= 0 or (target - entry) / risk < 2.0:
                    continue
            sim = simulate_variant(bars, idx, entry, target, invalidation, variant)
            values.append((sim["exit"] - entry) / entry * 1e4 - PARAMS["cost_bps"])
        if values:
            means.append(statistics.mean(values))
    return means


def run_variants(db: str, variants: dict | None = None) -> dict:
    from data.nse_bhav import load_bhav
    variants = variants or VARIANTS
    started = time.perf_counter()
    panel = load_bhav(db)
    panel["date"] = pd.to_datetime(panel["date"])
    # precompute per-symbol bars + events once
    sym_data = {}
    for symbol, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date")
        bars = {
            "date": group["date"].dt.strftime("%Y-%m-%d").to_numpy(),
            "open": group["open"].to_numpy(float), "high": group["high"].to_numpy(float),
            "low": group["low"].to_numpy(float), "close": group["close"].to_numpy(float),
            "qty": group["qty"].to_numpy(float), "turnover": group["turnover_lacs"].to_numpy(float),
        }
        adv = _adv(bars["turnover"])
        evs = {"P1": scan_symbol_p1(bars["open"], bars["high"], bars["low"], bars["close"],
                                    bars["qty"], bars["turnover"], adv),
               "P5": scan_symbol_p5(bars["open"], bars["high"], bars["low"], bars["close"],
                                    bars["qty"], bars["turnover"], adv)}
        if not any(evs.values()):
            continue
        closes = bars["close"]
        with np.errstate(invalid="ignore", divide="ignore"):
            jumps = np.abs(closes[1:] / closes[:-1] - 1)
        artifacts = set((np.flatnonzero(jumps > 0.35) + 1).tolist())
        pool = np.flatnonzero(
            (np.arange(len(bars["close"])) >= PARAMS["min_history"])
            & (np.arange(len(bars["close"])) <= len(bars["close"]) - 2)
            & (adv >= PARAMS["liquidity_lacs"])).tolist()
        sym_data[symbol] = (bars, evs, artifacts, pool)
    bars_by_symbol = {s: v[0] for s, v in sym_data.items()}
    pools = {s: v[3] for s, v in sym_data.items()}
    report = {"variants_sha": variants_sha(), "base_params_sha": params_sha(), "variants": {}}
    for vname, vspec in variants.items():
        vrep = {}
        for pname in vspec["patterns"]:
            trades, skipped, n_events = [], Counter(), 0
            for symbol, (bars, evs, artifacts, _pool) in sym_data.items():
                n_events += len(evs[pname])
                new_trades, new_skipped = build_variant_trades(
                    pname, symbol, bars, evs[pname], artifacts, vname)
                trades.extend(new_trades)
                skipped.update(new_skipped)
            placebo = _placebo_variant_means(trades, bars_by_symbol, pools, vname)
            vrep[pname] = summarize_pattern(pname, n_events, trades, skipped, placebo)
        report["variants"][vname] = vrep
    report["runtime_s"] = round(time.perf_counter() - started, 1)
    return report


def append_variant_trials(report: dict, path: Path = TRIALS_PATH) -> None:
    results = {v: {p: {"n": s["n_trades"], "exp_net46": s["expectancy"]["net46"],
                       "placebo_p": s["placebo_p"]}
                   for p, s in pats.items()}
               for v, pats in report["variants"].items()}
    line = {"ts": datetime.now(timezone.utc).isoformat(), "trial_type": "variant",
            "variants_sha": report["variants_sha"], "params_sha": report["base_params_sha"],
            "results": results}
    if path.exists():
        try:
            last = json.loads(path.read_text().splitlines()[-1])
        except (ValueError, IndexError):
            last = {}
        if last.get("trial_type") == "variant" and last.get("results") == results \
                and last.get("variants_sha") == report["variants_sha"]:
            print("duplicate variant trial skipped (use --repro to force)")
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(line) + "\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pre-registered P1/P5 exit/target variants (read-only DB).")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--preregister-variants", action="store_true")
    group.add_argument("--run-variants", action="store_true")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--repro", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if args.preregister_variants:
        print(json.dumps(write_prereg_variants(), indent=2))
        return 0
    require_prereg_variants()
    report = run_variants(args.db)
    if not args.repro:
        append_variant_trials(report)
    else:
        line = {"ts": datetime.now(timezone.utc).isoformat(), "trial_type": "variant",
                "variants_sha": report["variants_sha"], "params_sha": report["base_params_sha"],
                "results": {v: {p: {"n": s["n_trades"], "exp_net46": s["expectancy"]["net46"],
                                     "placebo_p": s["placebo_p"]} for p, s in pats.items()}
                            for v, pats in report["variants"].items()}, "repro": True}
        with TRIALS_PATH.open("a") as handle:
            handle.write(json.dumps(line) + "\n")
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text)
        print(json.dumps({"ok": True, "out": args.out, "runtime_s": report["runtime_s"],
                          "variants": {v: {p: s2["n_trades"] for p, s2 in pats.items()}
                                       for v, pats in report["variants"].items()}}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
