"""Trial 2: frozen P5 partial+breakeven, 40-session mandate, portfolio placebo.

Merged trial spec v2 (batch_authoring/runs/stock_strategy_2026-12-22/C_TRIAL_CRITIQUE.md): min_history=40, exact measured P5
signal (NO volume condition; vol_ratio/quality/RS are covariates only), entry
next open, no 8% filter in the primary, 50% booked at +1R with the runner stop
at entry + ACTUAL book_cost per share, 15-session time stop, 3 sleeves of
₹16,667 with ₹500 risk cap, all-EQ liquid primary universe.

In-process only: ``pb.PARAMS["min_history"]`` is overridden to 40 here (the
base harness file on disk keeps its own registered value). All scans read the
module-level PARAMS at call time, so the override must happen at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import research.pattern_backtest as pb
from data.nse_bhav import load_bhav

_BASE_PARAMS_SHA = pb.params_sha()  # registered base identity, captured before the override
pb.PARAMS = {**pb.PARAMS, "min_history": 40}

PARAMS2 = {
    "min_history": 40, "liquidity_lacs": 500, "liquidity_window": 20,
    "gap_min": 0.02, "hold_frac": 0.25, "confirm_bars": 3, "entry_lag": 3,
    "time_stop": 15, "cost_bps": 46, "placebo_seed": 7, "timing_twins": 100,
    "selection_reps": 1000, "bootstrap_reps": 10000, "block_sessions": 20,
    "base_capital": 50000, "sleeves": 3, "risk_cap_inr": 500, "pass_net46": 10.0,
}
RESEARCH = Path(__file__).resolve().parent
PREREG2 = RESEARCH / "pattern_prereg_trial2.json"

try:  # real delivery costs (capital.yaml knobs); flat fallback if unavailable
    from backtest.costs import book_cost
except Exception:  # noqa: BLE001
    book_cost = None
try:
    from config import load_capital

    _CAP_CFG = load_capital()
except Exception:  # noqa: BLE001
    _CAP_CFG = {}


def round_trip_cost(notional: float) -> float:
    n = abs(float(notional))
    if book_cost is not None:
        return float(book_cost(n, cfg=_CAP_CFG))
    return n * PARAMS2["cost_bps"] / 10000.0


def params2_sha() -> str:
    canonical = json.dumps(PARAMS2, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def prereg2_doc() -> dict:
    return {"params": PARAMS2, "params_sha": params2_sha(), "base_params_sha": _BASE_PARAMS_SHA,
            "detector_hashes": pb.detector_hashes(),
            "created": datetime.now(timezone.utc).isoformat()}


def write_prereg_trial2(path: Path = PREREG2) -> dict:
    doc = prereg2_doc()
    if path.exists():
        old = json.loads(path.read_text())
        if (old.get("params_sha") == doc["params_sha"]
                and old.get("base_params_sha") == doc["base_params_sha"]
                and old.get("detector_hashes") == doc["detector_hashes"]):
            return old
        raise SystemExit("trial2 preregistration exists with different hashes — refusing overwrite")
    path.write_text(json.dumps(doc, indent=2))
    return doc


def require_prereg_trial2(path: Path = PREREG2) -> dict:
    if not path.exists():
        raise SystemExit("missing trial2 preregistration — run --preregister-trial2 first")
    doc = json.loads(path.read_text())
    if (doc.get("params_sha") != params2_sha() or doc.get("base_params_sha") != _BASE_PARAMS_SHA
            or doc.get("detector_hashes") != pb.detector_hashes()):
        raise SystemExit("trial2 params/detector changed since preregistration — refusing to run")
    return doc


# --- sizing / simulation ----------------------------------------------
def sized_qty(entry: float, invalidation: float, sleeve: float,
              risk_cap: float = PARAMS2["risk_cap_inr"]) -> int:
    if entry <= 0:
        return 0
    qty_sleeve = int(sleeve // entry)
    stop = float(entry) - float(invalidation)
    qty_risk = int(risk_cap // stop) if stop > 0 else qty_sleeve
    return max(0, min(qty_sleeve, qty_risk))


def be_stop_price(entry: float, qty: int) -> float:
    """entry + actual round-trip book_cost per share."""
    if qty <= 0:
        return entry * (1 + PARAMS2["cost_bps"] / 10000.0)
    return entry + round_trip_cost(entry * qty) / qty


def simulate_trial2(bars: dict, entry_idx: int, entry: float, target: float,
                    invalidation: float, qty: int) -> dict:
    open_, high, low, close = bars["open"], bars["high"], bars["low"], bars["close"]
    risk = entry - invalidation
    one_r = entry + risk if risk > 0 else None
    booked = None
    inv = invalidation
    be_stop = None
    for i in range(entry_idx, len(close)):
        session = i - entry_idx + 1
        if open_[i] < inv:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_invalidation"
        elif open_[i] >= target:
            exit_idx, exit_price, reason = i, float(open_[i]), "gap_target"
        elif high[i] >= target:
            exit_idx, exit_price, reason = i, float(target), "target"
        else:
            if one_r is not None and booked is None and high[i] >= one_r:
                booked = float(one_r)
                be_stop = be_stop_price(entry, qty)
                inv = max(inv, be_stop)
            if close[i] < inv:
                exit_idx, exit_price, reason = i, float(close[i]), "invalidation"
            elif session >= PARAMS2["time_stop"]:
                exit_idx, exit_price, reason = i, float(close[i]), "time_stop"
            else:
                continue
        hold = slice(entry_idx, exit_idx + 1)
        final_exit = 0.5 * booked + 0.5 * exit_price if booked is not None else exit_price
        return {"exit_idx": exit_idx, "exit": final_exit, "exit_leg": exit_price,
                "reason": ("partial+" if booked is not None else "") + reason,
                "booked_price": booked, "be_stop": be_stop,
                "MAE_pct": float(np.min(low[hold]) / entry - 1),
                "MFE_pct": float(np.max(high[hold]) / entry - 1)}
    final_exit = float(close[-1])
    if booked is not None:
        final_exit = 0.5 * booked + 0.5 * final_exit
    return {"exit_idx": len(close) - 1, "exit": final_exit, "exit_leg": float(close[-1]),
            "reason": ("partial+" if booked is not None else "") + "data_end",
            "booked_price": booked, "be_stop": be_stop,
            "MAE_pct": float(np.min(low[entry_idx:]) / entry - 1),
            "MFE_pct": float(np.max(high[entry_idx:]) / entry - 1)}


def trade_metrics(entry: float, exit_price: float, booked_price, qty: int) -> dict:
    notional = qty * entry
    if notional <= 0:
        return {"gross_bps": None, "net46": None, "net92": None, "cost_inr": None}
    gross_inr = qty * (exit_price - entry)
    cost = round_trip_cost(notional)
    if booked_price is not None:  # extra sell leg for the booked half (documented approximation)
        cost += 0.5 * round_trip_cost(0.5 * exit_price * qty)
    return {"gross_bps": round(gross_inr / notional * 1e4, 4),
            "net46": round((gross_inr - cost) / notional * 1e4, 4),
            "net92": round((gross_inr - 2 * cost) / notional * 1e4, 4),
            "cost_inr": round(cost, 2)}


# --- event precompute -------------------------------------------------
def build_candidates(db: str):
    started = time.perf_counter()
    panel = load_bhav(db)
    panel["date"] = pd.to_datetime(panel["date"])
    sleeve = PARAMS2["base_capital"] / PARAMS2["sleeves"]
    candidates, skipped = [], {}
    bars_by_symbol, pools = {}, {}

    def bump(key):
        skipped[key] = skipped.get(key, 0) + 1

    for symbol, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date")
        bars = {
            "date": group["date"].dt.strftime("%Y-%m-%d").to_numpy(),
            "open": group["open"].to_numpy(float), "high": group["high"].to_numpy(float),
            "low": group["low"].to_numpy(float), "close": group["close"].to_numpy(float),
            "qty": group["qty"].to_numpy(float), "turnover": group["turnover_lacs"].to_numpy(float),
        }
        adv = pb._adv(bars["turnover"])
        events = pb.scan_symbol_p5(bars["open"], bars["high"], bars["low"], bars["close"],
                                   bars["qty"], bars["turnover"], adv)
        if not events:
            continue
        bars_by_symbol[symbol] = bars
        pools[symbol] = np.flatnonzero(
            (np.arange(len(bars["close"])) >= PARAMS2["min_history"])
            & (np.arange(len(bars["close"])) <= len(bars["close"]) - 2)
            & (adv >= PARAMS2["liquidity_lacs"])).tolist()
        closes = bars["close"]
        with np.errstate(invalid="ignore", divide="ignore"):
            artifacts = set((np.flatnonzero(np.abs(closes[1:] / closes[:-1] - 1) > 0.35) + 1).tolist())
        for ev in events:
            entry_idx = ev["entry_idx"]
            if entry_idx >= len(closes):
                bump("no_bars_after_entry")
                continue
            entry = float(bars["open"][entry_idx])
            reason = pb.entry_skip(entry, ev["target"], ev["invalidation"], entry_idx, len(closes))
            if reason:
                bump(reason)
                continue
            qty = sized_qty(entry, ev["invalidation"], sleeve)
            if qty < 1:
                bump("qty_zero")
                continue
            sim = simulate_trial2(bars, entry_idx, entry, ev["target"], ev["invalidation"], qty)
            if entry_idx in artifacts or any(max(0, ev["idx"] - 30) <= a <= sim["exit_idx"] for a in artifacts):
                bump("corp_action")
                continue
            m = trade_metrics(entry, sim["exit"], sim["booked_price"], qty)
            prior = bars["qty"][max(0, ev["idx"] - 20):ev["idx"]]
            candidates.append({
                "symbol": symbol, "entry_idx": entry_idx,
                "entry_date": str(bars["date"][entry_idx])[:10],
                "exit_date": str(bars["date"][sim["exit_idx"]])[:10],
                "entry": entry, "target": ev["target"], "invalidation": ev["invalidation"],
                "exit_price": sim["exit"], "booked_price": sim["booked_price"], "qty": qty,
                "reason": sim["reason"], "gross_bps": m["gross_bps"],
                "net46": m["net46"], "net92": m["net92"], "cost_inr": m["cost_inr"],
                "vol_ratio": round(float(bars["qty"][ev["idx"]]) / float(prior.mean()), 4)
                if len(prior) and prior.mean() > 0 else None,
            })
    return candidates, skipped, bars_by_symbol, pools, round(time.perf_counter() - started, 1)


# --- portfolio + placebos --------------------------------------------
def portfolio_sim(candidates: list[dict], rng: random.Random,
                  slots: int = PARAMS2["sleeves"]) -> tuple[list[dict], int]:
    by_date: dict[str, list[dict]] = {}
    for cand in candidates:
        by_date.setdefault(cand["entry_date"], []).append(cand)
    busy_until: list[str] = []
    taken, skipped = [], 0
    for day in sorted(by_date):
        busy_until = [x for x in busy_until if x >= day]  # busy entry..exit inclusive
        free = slots - len(busy_until)
        group = list(by_date[day])
        rng.shuffle(group)
        for cand in group:
            if free <= 0:
                skipped += 1
                continue
            taken.append(cand)
            busy_until.append(cand["exit_date"])
            free -= 1
    return taken, skipped


def _placebo_p(real_mean, means) -> float | None:
    if real_mean is None or not means:
        return None
    hits = sum(1 for m in means if m >= real_mean)
    return (hits + 1) / (len(means) + 1)


def selection_placebo(candidates, real_mean, reps=PARAMS2["selection_reps"],
                      seed=PARAMS2["placebo_seed"]) -> tuple[float | None, list[float]]:
    master = random.Random(seed)
    seeds = [master.randrange(2**31) for _ in range(reps)]
    means = []
    for s in seeds:
        taken, _ = portfolio_sim(candidates, random.Random(s))
        if taken:
            means.append(statistics.mean(t["net46"] for t in taken))
    return _placebo_p(real_mean, means), means


def timing_placebo(taken, bars_by_symbol, pools, real_mean,
                   twins=PARAMS2["timing_twins"], seed=PARAMS2["placebo_seed"]) -> tuple[float | None, list[float]]:
    rng = random.Random(seed)
    means = []
    for _ in range(twins):
        values = []
        for trade in taken:
            pool = pools.get(trade["symbol"]) or []
            if not pool:
                continue
            idx = pool[rng.randrange(len(pool))]
            bars = bars_by_symbol[trade["symbol"]]
            twin_entry = float(bars["open"][idx])
            target, invalidation = pb.twin_targets(trade["entry"], trade["target"],
                                                   trade["invalidation"], twin_entry)
            qty = sized_qty(twin_entry, invalidation,
                            PARAMS2["base_capital"] / PARAMS2["sleeves"])
            if qty < 1:
                continue
            sim = simulate_trial2(bars, idx, twin_entry, target, invalidation, qty)
            values.append(trade_metrics(twin_entry, sim["exit"], sim["booked_price"], qty)["net46"])
        if values:
            means.append(statistics.mean(values))
    return _placebo_p(real_mean, means), means


def bootstrap_lb(trades, calendar_index: dict, reps=PARAMS2["bootstrap_reps"],
                 block=PARAMS2["block_sessions"], seed=PARAMS2["placebo_seed"]) -> float | None:
    blocks: dict[int, list[float]] = {}
    for trade in trades:
        pos = calendar_index.get(trade["entry_date"])
        if pos is None:
            continue
        blocks.setdefault(pos // block, []).append(trade["net46"])
    if not blocks:
        return None
    keys = sorted(blocks)
    rng = random.Random(seed)
    means = []
    for _ in range(reps):
        sample = []
        for _ in keys:
            sample.extend(blocks[keys[rng.randrange(len(keys))]])
        if sample:
            means.append(statistics.mean(sample))
    means.sort()
    return round(means[int(0.05 * (len(means) - 1))], 4) if means else None


# --- report ----------------------------------------------------------
def run_trial2(db: str) -> dict:
    started = time.perf_counter()
    candidates, skipped, bars_by_symbol, pools, _ = build_candidates(db)
    taken, skipped_slot = portfolio_sim(candidates, random.Random(PARAMS2["placebo_seed"]))
    if skipped_slot:
        skipped["no_slot"] = skipped.get("no_slot", 0) + skipped_slot
    net46 = [t["net46"] for t in taken if t["net46"] is not None]
    net92 = [t["net92"] for t in taken if t["net92"] is not None]
    gross = [t["gross_bps"] for t in taken if t["gross_bps"] is not None]
    real_mean = round(statistics.mean(net46), 4) if net46 else None
    timing_p, _ = timing_placebo(taken, bars_by_symbol, pools, real_mean)
    selection_p, _ = selection_placebo(candidates, real_mean)
    calendar = sorted({t["entry_date"] for t in candidates} | {t["exit_date"] for t in taken})
    calendar_index = {d: i for i, d in enumerate(calendar)}
    lb = bootstrap_lb(taken, calendar_index)
    by_year: dict[str, list[float]] = {}
    for trade in taken:
        by_year.setdefault(trade["entry_date"][:4], []).append(trade["net46"])
    pass_flags = {
        "net46_ge_10": real_mean is not None and real_mean >= PARAMS2["pass_net46"],
        "lb_gt_0": lb is not None and lb > 0,
        "timing_p_le_05": timing_p is not None and timing_p <= 0.05,
        "selection_p_le_05": selection_p is not None and selection_p <= 0.05,
        "net92_ge_0": bool(net92) and statistics.mean(net92) >= 0,
    }
    pass_flags["overall"] = all(pass_flags.values())
    return {
        "params_sha": params2_sha(), "base_params_sha": _BASE_PARAMS_SHA,
        "detector_hashes": pb.detector_hashes(),
        "n_events": len(candidates) + sum(skipped.values()),
        "n_candidates": len(candidates), "n_selected": len(taken), "n_closed": len(taken),
        "skipped": dict(sorted(skipped.items())),
        "expectancy": {
            "gross_bps": round(statistics.mean(gross), 4) if gross else None,
            "net46_bps": real_mean,
            "net92_bps": round(statistics.mean(net92), 4) if net92 else None,
            "median_net46_bps": round(statistics.median(net46), 4) if net46 else None,
        },
        "timing_placebo_p": timing_p,
        "selection_placebo_p": selection_p,
        "bootstrap_LB95": lb,
        "sample_floor_ok": len(taken) >= 300,
        "pass": pass_flags,
        "by_year": {y: {"n": len(v), "exp_net46": round(statistics.mean(v), 4)}
                    for y, v in sorted(by_year.items())},
        "runtime_s": round(time.perf_counter() - started, 1),
    }


def append_trial2(report: dict, path: Path = pb.TRIALS_PATH, repro: bool = False) -> bool:
    line = {"trial_type": "trial2", "params_sha": report["params_sha"],
            "results": {"P5": {"n": report["n_closed"],
                               "exp_net46": report["expectancy"]["net46_bps"],
                               "pass": report["pass"]["overall"]}}}
    if path.exists() and not repro:
        try:
            last = json.loads(path.read_text().splitlines()[-1])
        except (ValueError, IndexError):
            last = {}
        if (last.get("trial_type") == "trial2" and last.get("params_sha") == line["params_sha"]
                and last.get("results") == line["results"]):
            print("duplicate trial2 skipped (use --repro to force)")
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(line) + "\n")
    return True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Trial 2: frozen P5 partial+BE under the 40-session mandate.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--preregister-trial2", action="store_true")
    group.add_argument("--run-trial2", action="store_true")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--repro", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if args.preregister_trial2:
        print(json.dumps(write_prereg_trial2(), indent=2))
        return 0
    require_prereg_trial2()
    report = run_trial2(args.db)
    append_trial2(report, repro=args.repro)
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text)
        print(json.dumps({"ok": True, "out": args.out, "runtime_s": report["runtime_s"],
                          "pass": report["pass"]}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
