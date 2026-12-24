"""P1/P5 historical backtest harness (falsification only, never promotion).

Frozen pre-registered semantics (M-signed 2026-12-19): no lookahead, as-of
liquidity, journal-identical exits, 46/92 bps costs, per-trade placebo twins.
Parameters live in ``PARAMS`` and are hashed together with the detector file;
``--run`` refuses to execute unless ``pattern_prereg.json`` matches.

Backtest-positive != trade it; backtest-negative kills the pattern.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from data.nse_bhav import load_bhav

PROJECT_ROOT = Path(__file__).resolve().parents[4]
RESEARCH_DIR = PROJECT_ROOT / "codebase" / "modules" / "stock_analyser" / "research"
DETECTOR_PATH = RESEARCH_DIR / "manual_screen.py"
PREREG_PATH = RESEARCH_DIR / "pattern_prereg.json"
TRIALS_PATH = RESEARCH_DIR / "pattern_trials.jsonl"

PARAMS = {
    "min_history": 20,  # operator 2026-12-20: trades may start ~day 21 (one month history)
    "liquidity_lacs": 500,
    "liquidity_window": 20,
    "p1_base_sessions": 30,
    "p1_max_range": 0.12,
    "p1_vol_mult": 1.5,
    "p1_vol_window": 20,
    "p5_gap_min": 0.02,
    "p5_hold_frac": 0.25,
    "p5_confirm_bars": 3,
    "p5_entry_lag": 3,
    "time_stop_sessions": 15,
    "cost_bps": 46,
    "stress_bps": 92,
    "placebo_seed": 7,
    "placebo_twins": 100,
}


# --- pre-registration -------------------------------------------------
def params_sha() -> str:
    canonical = json.dumps(PARAMS, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def detector_sha() -> str:
    return hashlib.sha256(DETECTOR_PATH.read_bytes()).hexdigest()[:16]


def detector_hashes() -> dict:
    """Per-pattern sha256[:8] of each detect_pN source block (regex-scoped).

    Scopes the detector identity to the pattern functions instead of the whole
    file, so unrelated edits to manual_screen.py do not look like a new trial.
    """
    text = DETECTOR_PATH.read_text()
    out = {}
    for n in (1, 2, 3, 4, 5):
        match = re.search(rf"^def detect_p{n}\(.*?(?=^def |\Z)", text, re.S | re.M)
        out[f"P{n}"] = hashlib.sha256(match.group(0).encode()).hexdigest()[:8] if match else None
    quality = re.search(r"^def quality_score\(.*?(?=^def |\Z)", text, re.S | re.M)
    out["quality"] = hashlib.sha256(quality.group(0).encode()).hexdigest()[:8] if quality else None
    return out


def prereg_doc() -> dict:
    return {"params": PARAMS, "params_sha": params_sha(), "detector_sha": detector_sha(),
            "detector_hashes": detector_hashes(),
            "created": datetime.now(timezone.utc).isoformat()}


def write_prereg(path: Path = PREREG_PATH) -> dict:
    """Write the pre-registration. Refuses to overwrite a *different* one."""
    doc = prereg_doc()
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("params_sha") == doc["params_sha"] and old.get("detector_sha") == doc["detector_sha"]:
            return {"ok": True, "path": str(path), "note": "already registered (unchanged)"}
        print(f"error: {path} exists with different params/detector sha; review the change, "
              f"then remove it to re-register", file=sys.stderr)
        raise SystemExit(2)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2))
    return {"ok": True, "path": str(path), "params_sha": doc["params_sha"], "detector_sha": doc["detector_sha"]}


def require_prereg(path: Path = PREREG_PATH) -> dict:
    if not path.exists():
        print(f"error: {path} missing; run --preregister after reviewing PARAMS", file=sys.stderr)
        raise SystemExit(2)
    old = json.loads(path.read_text())
    if old.get("params_sha") != params_sha() or old.get("detector_sha") != detector_sha():
        print(f"error: pre-registration mismatch in {path}; review PARAMS/detector, then remove it to re-register",
              file=sys.stderr)
        raise SystemExit(2)
    return old


# --- detectors (numpy-vectorized per symbol) --------------------------
def _adv(turnover: np.ndarray) -> np.ndarray:
    return pd.Series(turnover, dtype=float).rolling(PARAMS["liquidity_window"]).mean().shift(1).to_numpy()


def _masked(mask: np.ndarray, n: int) -> np.ndarray:
    mask = mask.copy()
    mask[: PARAMS["min_history"]] = False
    return mask


def scan_symbol_p1(open_, high, low, close, qty, turnover, adv=None) -> list[dict]:
    n = len(close)
    if n < PARAMS["min_history"] + 2:
        return []
    adv = _adv(turnover) if adv is None else adv
    base_high = pd.Series(high, dtype=float).rolling(PARAMS["p1_base_sessions"]).max().shift(1).to_numpy()
    base_low = pd.Series(low, dtype=float).rolling(PARAMS["p1_base_sessions"]).min().shift(1).to_numpy()
    close_prev = pd.Series(close, dtype=float).shift(1).to_numpy()
    qty_avg = pd.Series(qty, dtype=float).rolling(PARAMS["p1_vol_window"]).mean().shift(1).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        mask = ((adv >= PARAMS["liquidity_lacs"]) & np.isfinite(base_high)
                & (close_prev > 0) & ((base_high - base_low) / close_prev <= PARAMS["p1_max_range"])
                & (close > base_high) & (qty_avg > 0) & (qty >= PARAMS["p1_vol_mult"] * qty_avg))
    events = []
    for t in np.flatnonzero(_masked(mask, n)):
        events.append({"idx": int(t), "entry_idx": int(t) + 1,
                       "target": float(close[t] + (base_high[t] - base_low[t])),
                       "invalidation": float(base_high[t])})
    return events


def scan_symbol_p5(open_, high, low, close, qty, turnover, adv=None) -> list[dict]:
    n = len(close)
    if n < PARAMS["min_history"] + 2:
        return []
    adv = _adv(turnover) if adv is None else adv
    close_prev = pd.Series(close, dtype=float).shift(1).to_numpy()
    forward_low = pd.Series(low, dtype=float).rolling(PARAMS["p5_confirm_bars"]).min().shift(
        -(PARAMS["p5_confirm_bars"] - 1)).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        gap = open_ >= close_prev * (1 + PARAMS["p5_gap_min"])
        hold = close >= open_ - PARAMS["p5_hold_frac"] * (open_ - close_prev)
        no_fill = forward_low > close_prev
        mask = ((adv >= PARAMS["liquidity_lacs"]) & (close_prev > 0) & gap & hold & no_fill)
    events = []
    for t in np.flatnonzero(_masked(mask, n)):
        events.append({"idx": int(t), "entry_idx": int(t) + PARAMS["p5_entry_lag"],
                       "target": float(high[t] + (open_[t] - close_prev[t])),
                       "invalidation": float(close_prev[t])})
    return events


# --- trade simulation (journal-identical exits) -----------------------
def entry_skip(entry: float, target: float, invalidation: float, entry_idx: int, n: int):
    if entry_idx >= n - 1:
        return "no_bars_after_entry"
    if entry >= target:
        return "target_already_exceeded"
    if entry <= invalidation:
        return "entry_below_invalidation"
    return None


def simulate_trade(bars: dict, entry_idx: int, entry: float, target: float, invalidation: float) -> dict:
    """Exit scan from the entry bar inclusive; precedence per frozen spec."""
    open_, high, low, close = bars["open"], bars["high"], bars["low"], bars["close"]
    for i in range(entry_idx, len(close)):
        session = i - entry_idx + 1
        if open_[i] < invalidation:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_invalidation"
        elif open_[i] >= target:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_target"
        elif high[i] >= target:
            exit_idx, exit_price, reason = i, float(target), "target"
        elif close[i] < invalidation:
            exit_idx, exit_price, reason = i, float(close[i]), "invalidation"
        elif session >= PARAMS["time_stop_sessions"]:
            exit_idx, exit_price, reason = i, float(close[i]), "time_stop"
        else:
            continue
        hold = slice(entry_idx, exit_idx + 1)
        return {"exit_idx": exit_idx, "exit": exit_price, "reason": reason,
                "MAE_pct": float(np.min(low[hold]) / entry - 1),
                "MFE_pct": float(np.max(high[hold]) / entry - 1)}
    return {"exit_idx": len(close) - 1, "exit": float(close[-1]), "reason": "data_end",
            "MAE_pct": float(np.min(low[entry_idx:]) / entry - 1),
            "MFE_pct": float(np.max(high[entry_idx:]) / entry - 1)}


def _metrics(trade: dict, entry: float, exit_price: float, invalidation: float) -> dict:
    gross = (exit_price - entry) / entry * 1e4
    risk = entry - invalidation
    return {"gross_bps": gross, "net46": gross - PARAMS["cost_bps"], "net92": gross - PARAMS["stress_bps"],
            "R_gross": (exit_price - entry) / risk if risk else None,
            "MAE_pct": trade["MAE_pct"], "MFE_pct": trade["MFE_pct"]}


def build_trades(pattern: str, symbol: str, bars: dict, events: list[dict],
                 artifacts: set[int] | None = None,
                 exclude_artifact: bool = False) -> tuple[list[dict], Counter]:
    trades, skipped = [], Counter()
    open_ = bars["open"]
    artifacts = artifacts or set()
    action_days: set[int] = set()
    if exclude_artifact:  # O9: opt-in 20% action-day exclusion (not in PARAMS)
        prev = bars.get("prev_close")
        if prev is not None:
            with np.errstate(invalid="ignore", divide="ignore"):
                jumps = np.abs(bars["close"] / prev - 1.0)
            action_days = set(np.flatnonzero((prev > 0) & (jumps > 0.20)).tolist())
    for event in events:
        entry_idx = event["entry_idx"]
        if entry_idx >= len(open_):
            skipped["no_bars_after_entry"] += 1
            continue
        entry = float(open_[entry_idx])
        reason = entry_skip(entry, event["target"], event["invalidation"], entry_idx, len(open_))
        if reason:
            skipped[reason] += 1
            continue
        sim = simulate_trade(bars, entry_idx, entry, event["target"], event["invalidation"])
        # Corporate-action artifact guard (plan §3.7): never trade a window
        # spanning a split/bonus discontinuity.
        window_start = max(0, event["idx"] - 30)
        if entry_idx in artifacts or any(window_start <= a <= sim["exit_idx"] for a in artifacts):
            skipped["corp_action"] += 1
            continue
        if exclude_artifact and any(event["idx"] <= a <= sim["exit_idx"] for a in action_days):
            skipped["corp_action_020"] += 1
            continue
        row = {"symbol": symbol, "pattern": pattern, "entry_idx": entry_idx, "entry": entry,
               "target": event["target"], "invalidation": event["invalidation"],
               "exit_idx": sim["exit_idx"], "exit": sim["exit"], "exit_reason": sim["reason"],
               "entry_date": str(bars["date"][entry_idx])[:10]}
        row.update(_metrics(sim, entry, sim["exit"], event["invalidation"]))
        trades.append(row)
    return trades, skipped


# --- placebo ----------------------------------------------------------
def twin_targets(entry: float, target: float, invalidation: float, twin_entry: float) -> tuple[float, float]:
    return (twin_entry * (1 + (target - entry) / entry),
            twin_entry * (1 + (invalidation - entry) / entry))


def placebo_means(trades: list[dict], bars_by_symbol: dict, pools: dict,
                  seed: int = PARAMS["placebo_seed"], iterations: int = PARAMS["placebo_twins"]) -> list[float]:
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
            target, invalidation = twin_targets(trade["entry"], trade["target"], trade["invalidation"], entry)
            sim = simulate_trade(bars, idx, entry, target, invalidation)
            values.append((sim["exit"] - entry) / entry * 1e4 - PARAMS["cost_bps"])
        if values:
            means.append(statistics.mean(values))
    return means


def placebo_p(real_mean: float | None, means: list[float]) -> float | None:
    if real_mean is None or not means:
        return None
    hits = sum(1 for m in means if m >= real_mean)
    return (hits + 1) / (len(means) + 1)


# --- aggregation ------------------------------------------------------
def _mean(values):
    return round(statistics.mean(values), 4) if values else None


def _median(values):
    return round(statistics.median(values), 4) if values else None


def summarize_pattern(name: str, n_events: int, trades: list[dict], skipped: Counter,
                      placebo: list[float]) -> dict:
    gross = [t["gross_bps"] for t in trades]
    net46 = [t["net46"] for t in trades]
    net92 = [t["net92"] for t in trades]
    rs = [t["R_gross"] for t in trades if t["R_gross"] is not None]
    by_year: dict[str, list[float]] = {}
    for trade in trades:
        by_year.setdefault(trade["entry_date"][:4], []).append(trade["net46"])
    return {
        "n_events": n_events,
        "n_trades": len(trades),
        "skipped": dict(sorted(skipped.items())),
        "expectancy": {"gross": _mean(gross), "net46": _mean(net46), "net92": _mean(net92)},
        "median": {"gross": _median(gross), "net46": _median(net46), "net92": _median(net92)},
        "win_rate": round(sum(1 for v in net46 if v > 0) / len(net46), 4) if net46 else None,
        "avg_R": _mean(rs),
        "MAE_mean": _mean([t["MAE_pct"] for t in trades]),
        "MFE_mean": _mean([t["MFE_pct"] for t in trades]),
        "placebo_p": placebo_p(_mean(net46), placebo),
        "by_year": {year: {"n": len(vals), "exp_net46": _mean(vals)} for year, vals in sorted(by_year.items())},
    }


def run_backtest(db: str, patterns=("P1", "P5"),
                 exclude_artifact: bool = False) -> dict:
    started = time.perf_counter()
    panel = load_bhav(db)
    panel["date"] = pd.to_datetime(panel["date"])
    trades = {name: [] for name in patterns}
    events = {name: 0 for name in patterns}
    skipped = {name: Counter() for name in patterns}
    bars_by_symbol: dict[str, dict] = {}
    pools: dict[str, list[int]] = {}

    for symbol, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date")
        bars = {
            "date": group["date"].dt.strftime("%Y-%m-%d").to_numpy(),
            "open": group["open"].to_numpy(float), "high": group["high"].to_numpy(float),
            "low": group["low"].to_numpy(float), "close": group["close"].to_numpy(float),
            "qty": group["qty"].to_numpy(float), "turnover": group["turnover_lacs"].to_numpy(float),
            "prev_close": group["prev_close"].to_numpy(float),
        }
        adv = _adv(bars["turnover"])
        found = {}
        if "P1" in patterns:
            found["P1"] = scan_symbol_p1(bars["open"], bars["high"], bars["low"], bars["close"],
                                         bars["qty"], bars["turnover"], adv)
        if "P5" in patterns:
            found["P5"] = scan_symbol_p5(bars["open"], bars["high"], bars["low"], bars["close"],
                                         bars["qty"], bars["turnover"], adv)
        if not any(found.values()):
            continue
        pools[symbol] = np.flatnonzero(
            (np.arange(len(bars["close"])) >= PARAMS["min_history"])
            & (np.arange(len(bars["close"])) <= len(bars["close"]) - 2)
            & (adv >= PARAMS["liquidity_lacs"])
        ).tolist()
        bars_by_symbol[symbol] = bars
        closes = bars["close"]
        with np.errstate(invalid="ignore", divide="ignore"):
            jumps = np.abs(closes[1:] / closes[:-1] - 1)
        artifacts = set((np.flatnonzero(jumps > 0.35) + 1).tolist())
        for name, evs in found.items():
            events[name] += len(evs)
            new_trades, new_skipped = build_trades(name, symbol, bars, evs, artifacts,
                                                   exclude_artifact=exclude_artifact)
            trades[name].extend(new_trades)
            skipped[name].update(new_skipped)

    report = {"params_sha": params_sha(), "detector_sha": detector_sha(), "patterns": {}}
    for name in patterns:
        placebo = placebo_means(trades[name], bars_by_symbol, pools)
        report["patterns"][name] = summarize_pattern(name, events[name], trades[name], skipped[name], placebo)
    report["runtime_s"] = round(time.perf_counter() - started, 1)
    return report


def append_trials(report: dict, path: Path = TRIALS_PATH, patterns=("P1", "P5"),
                  repro: bool = False) -> bool:
    """Append one trial line; an identical consecutive result is skipped unless --repro.

    Records the pattern subset and per-pattern detector hashes so a subset rerun
    under the same params is distinguishable from a full run.
    """
    subset = list(patterns)
    results = {name: {"n": stats["n_trades"], "exp_net46": stats["expectancy"]["net46"],
                      "placebo_p": stats["placebo_p"]}
               for name, stats in report["patterns"].items()}
    if path.exists() and not repro:
        try:
            last = json.loads(path.read_text().splitlines()[-1])
        except (ValueError, IndexError):
            last = {}
        if (last.get("params_sha") == report["params_sha"]
                and last.get("patterns") == subset and last.get("results") == results):
            print("duplicate trial skipped (use --repro to force)")
            return False
    line = {"ts": datetime.now(timezone.utc).isoformat(), "params_sha": report["params_sha"],
            "detector_hashes": detector_hashes(), "patterns": subset, "results": results}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(line) + "\n")
    return True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pre-registered P1/P5 backtest harness (read-only DB).")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--preregister", action="store_true")
    group.add_argument("--run", action="store_true")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--patterns", default="P1,P5")
    parser.add_argument("--repro", action="store_true", help="append an identical rerun to the trial log")
    parser.add_argument("--exclude-artifact", action="store_true",
                        help="opt-in: drop windows spanning a >20%% action-like day")
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    if args.preregister:
        print(json.dumps(write_prereg(), indent=2))
        return 0
    require_prereg()
    patterns = tuple(p.strip() for p in args.patterns.split(",") if p.strip())
    if not patterns or any(p not in ("P1", "P5") for p in patterns):
        parser.error("--patterns must be a subset of P1,P5")
    report = run_backtest(args.db, patterns, exclude_artifact=args.exclude_artifact)
    append_trials(report, patterns=patterns, repro=args.repro)
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text)
        print(json.dumps({"ok": True, "out": args.out, "runtime_s": report["runtime_s"],
                          "patterns": {k: v["n_trades"] for k, v in report["patterns"].items()}}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
