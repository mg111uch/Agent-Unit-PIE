"""Deterministic close-out + MTM engine for the manual paper journal.

Reads the journal CSV written by the Manual tab server endpoint
(recorded_at,symbol,pattern,decision,entry,invalidation,target,size_shares,
risk_inr,thesis) and simulates only ``decision=take`` rows against NSE bhav
bars (read-only). No lookahead: a decision made at close enters at the OPEN of
the first bar strictly after the recorded date.

Per-bar exit precedence (documented, first match wins):
  1. gap_invalidation  open < invalidation      -> exit at open
  2. gap_target        open >= target           -> exit at open
  3. target            high >= target          -> exit at target
  4. invalidation      close < invalidation     -> exit at close
  5. time_stop         15th session (entry bar = session 1) -> exit at close

Costs: net_bps = gross_bps - 46 (round-trip tariff), stress_net_bps = gross - 92.
This is research tooling: it never writes the journal or the database.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
import statistics
import sys
from datetime import date
from pathlib import Path

TARIFF_BPS = 46
STRESS_BPS = 92
TIME_STOP_SESSIONS = 15
CORP_ACTION_THRESH = 0.20
TRADE_FIELDS = [
    "symbol", "pattern", "recorded_at", "decision", "status", "sim_entry", "entry_date",
    "exit_date", "exit_price", "exit_reason", "gross_bps", "net_bps", "stress_net_bps",
    "R_gross", "MAE_pct", "MFE_pct", "last_close", "unrealized_bps", "dist_to_invalidation_pct",
]


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _bars(con, symbol: str, asof: date | None):
    rows = con.execute(
        "SELECT date, open, high, low, close, prev_close FROM bhav_eq "
        "WHERE series='EQ' AND symbol=? ORDER BY date",
        (symbol,),
    ).fetchall()
    out = []
    for d, o, h, l, c, pc in rows:
        day = _day(d)
        if day is None or (asof is not None and day > asof):
            continue
        if None in (_num(o), _num(h), _num(l), _num(c)):
            continue
        out.append({"date": d, "open": float(o), "high": float(h), "low": float(l),
                    "close": float(c), "prev_close": _num(pc)})
    return out


def _round(value, nd=2):
    return None if value is None else round(float(value), nd)


def _bars_in_recorded_basis(bars: list[dict], actions, symbol: str,
                            recorded: date | None) -> list[dict]:
    """Rescale post-ex-date bars up to the basis at recording (verified table)."""
    if recorded is None or actions is None or not len(actions):
        return bars
    out = [dict(b) for b in bars]
    applied = 0
    for row in actions.itertuples(index=False):
        if str(getattr(row, "symbol", "")) != symbol:
            continue
        ex = _day(getattr(row, "ex_date", None))
        if ex is None or ex <= recorded:
            continue
        factor = 1.0 / float(getattr(row, "ratio"))
        for b in out:
            if _day(b["date"]) >= ex:
                for key in ("open", "high", "low", "close"):
                    if b.get(key) is not None:
                        b[key] = b[key] * factor
        applied += 1
    if applied and any(b.get("prev_close") is not None for b in out):
        prior = None
        for b in out:  # prev_close must follow the rescaled closes
            if prior is not None and b.get("prev_close") is not None:
                b["prev_close"] = prior
            prior = b["close"]
    return out if applied else bars


def simulate_row(con, row: dict, asof: date | None = None,
                 no_fill_guard: bool = False,
                 corp_action_guard: bool = False,
                 corp_actions=None,
                 bearish_review: bool = False) -> dict:
    """Simulate one take row. Returns a TRADE_FIELDS-shaped dict (never raises for bad data).

    ``no_fill_guard`` (O6, 2026-12-22): when True, an entry bar that opens at
    or beyond the target (>=) or invalidation (<=) is a NO_FILL non-trade
    (gross/net46/stress/R = 0) instead of a gap exit at that open. Default
    False keeps the legacy precedence byte-identical.

    ``corp_action_guard`` (O1, 2026-12-22): when True, a split/bonus-like day
    (|close/prev_close-1| > CORP_ACTION_THRESH) inside the entry..exit window
    returns status REVIEW_CA (no expectancy fields) instead of a booked trade.
    """
    out = {"symbol": row.get("symbol", ""), "pattern": row.get("pattern", ""),
           "recorded_at": row.get("recorded_at", ""),
           "decision": str(row.get("decision") or "take").strip().lower() or "take",
           "status": "ERROR", "exit_reason": "", "entry_date": None, "exit_date": None,
           "exit_price": None, "sim_entry": None,
           # O6 (2026-12-22): version the simulated row so a NO_FILL / REVIEW_CA
           # result is distinguishable from legacy gap-exit behaviour.
           "sim_version": "v2-guards" if (no_fill_guard or corp_action_guard) else "v1-legacy"}
    entry_form = _num(row.get("entry"))
    invalidation = _num(row.get("invalidation"))
    target = _num(row.get("target"))
    recorded = _day(row.get("recorded_at"))
    if recorded is None or entry_form is None or invalidation is None or target is None:
        out["exit_reason"] = "bad row: recorded_at/entry/invalidation/target required"
        return out
    bars = _bars(con, out["symbol"], asof)
    # O1: with a verified action table, bring post-ex bars back to the basis
    # the journal levels were recorded in; the split stops faking a gap exit.
    bars = _bars_in_recorded_basis(bars, corp_actions, out["symbol"], recorded)
    entry_idx = next((i for i, b in enumerate(bars) if _day(b["date"]) > recorded), None)
    if entry_idx is None:
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars after recorded_at"
        return out

    sim_entry = bars[entry_idx]["open"]
    out["sim_entry"] = _round(sim_entry, 4)
    out["entry_date"] = bars[entry_idx]["date"]
    if no_fill_guard and (sim_entry >= target or sim_entry <= invalidation):
        out.update({
            "status": "NO_FILL",
            "exit_date": bars[entry_idx]["date"],
            "exit_price": _round(sim_entry, 4),
            "exit_reason": "no_fill",
            "gross_bps": 0.0, "net_bps": 0.0, "stress_net_bps": 0.0, "R_gross": 0.0,
        })
        return out
    exit_idx = exit_price = reason = None
    for i in range(entry_idx, len(bars)):
        b = bars[i]
        session = i - entry_idx + 1
        if b["open"] < invalidation:
            exit_idx, exit_price, reason = i, b["open"], "gap_invalidation"
        elif b["open"] >= target:
            exit_idx, exit_price, reason = i, b["open"], "gap_target"
        elif b["high"] >= target:
            exit_idx, exit_price, reason = i, target, "target"
        elif b["close"] < invalidation:
            exit_idx, exit_price, reason = i, b["close"], "invalidation"
        elif session >= TIME_STOP_SESSIONS:
            exit_idx, exit_price, reason = i, b["close"], "time_stop"
        if exit_idx is not None:
            break

    if corp_action_guard:
        action = None
        for i in range(entry_idx, len(bars)):
            prev_close = bars[i].get("prev_close")
            if prev_close is None or not (prev_close > 0):
                continue
            if abs(bars[i]["close"] / prev_close - 1.0) > CORP_ACTION_THRESH:
                action = i
                break
        if action is not None and (exit_idx is None or action <= exit_idx):
            out["status"] = "REVIEW_CA"
            out["exit_reason"] = "review_ca"
            return out

    if exit_idx is None:
        last = bars[-1]
        out["status"] = "OPEN"
        if bearish_review:
            out["bearish_review"] = _bearish_in_hold(bars[entry_idx:])
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        out["dist_to_invalidation_pct"] = (
            _round((last["close"] - invalidation) / last["close"] * 100, 4) if last["close"] else None)
        return out

    hold = bars[entry_idx:exit_idx + 1]
    if bearish_review:
        out["bearish_review"] = _bearish_in_hold(hold)
    gross = (exit_price - sim_entry) / sim_entry * 1e4
    risk = sim_entry - invalidation
    out.update({
        "status": "CLOSED",
        "exit_date": bars[exit_idx]["date"],
        "exit_price": _round(exit_price, 4),
        "exit_reason": reason,
        "gross_bps": _round(gross),
        "net_bps": _round(gross - TARIFF_BPS),
        "stress_net_bps": _round(gross - STRESS_BPS),
        "R_gross": _round((exit_price - sim_entry) / risk, 4) if risk else None,
        "MAE_pct": _round(min(b["low"] for b in hold) / sim_entry - 1, 4),
        "MFE_pct": _round(max(b["high"] for b in hold) / sim_entry - 1, 4),
    })
    return out


def _bearish_in_hold(bars: list[dict]) -> bool:
    """Bearish engulfing / shooting star inside a hold window (P12 review)."""
    for i in range(1, len(bars)):
        prev, cur = bars[i - 1], bars[i]
        o, h, l, c = cur["open"], cur["high"], cur["low"], cur["close"]
        engulf = (c < o and prev["close"] > prev["open"]
                  and o >= prev["close"] and c <= prev["open"])
        rng, body = h - l, abs(c - o)
        upper, lower = h - max(o, c), min(o, c) - l
        if engulf or (rng > 0 and upper >= 2 * max(body, 1e-9)
                      and lower <= 0.3 * rng and c < o):
            return True
    return False


def _pattern_key(pattern: str) -> str:
    token = str(pattern or "").split("_")[0]
    return token if token.startswith("P") and token[1:].isdigit() else (pattern or "UNK")


def _decision_block(trades: list[dict]) -> dict:
    closed = [t for t in trades if t["status"] == "CLOSED"]
    nets = [t["net_bps"] for t in closed if t["net_bps"] is not None]
    rs = [t["R_gross"] for t in closed if t["R_gross"] is not None]
    return {"closed": len(closed),
            "expectancy_net_bps": _round(statistics.mean(nets)) if nets else None,
            "hit_rate": _round(sum(1 for n in nets if n > 0) / len(nets), 4) if nets else None,
            "avg_R": _round(statistics.mean(rs), 4) if rs else None}


def summarize(trades: list[dict], taken: int, rejected: int) -> dict:
    takes = [t for t in trades if (t.get("decision") or "take") == "take"]
    rejects = [t for t in trades if t.get("decision") == "reject"]
    closed = [t for t in takes if t["status"] == "CLOSED"]
    opened = [t for t in takes if t["status"] in ("OPEN", "OPEN_PENDING")]
    nets = [t["net_bps"] for t in closed if t["net_bps"] is not None]
    rs = [t["R_gross"] for t in closed if t["R_gross"] is not None]
    by_pattern = {}
    for t in closed:
        key = _pattern_key(t["pattern"])
        bucket = by_pattern.setdefault(key, {"closed": 0, "_nets": [], "_rs": []})
        bucket["closed"] += 1
        if t["net_bps"] is not None:
            bucket["_nets"].append(t["net_bps"])
        if t["R_gross"] is not None:
            bucket["_rs"].append(t["R_gross"])
    for bucket in by_pattern.values():
        bnets = bucket.pop("_nets", [])
        brs = bucket.pop("_rs", [])
        bucket["expectancy_net_bps"] = _round(statistics.mean(bnets)) if bnets else None
        bucket["avg_R"] = _round(statistics.mean(brs), 4) if brs else None
    summary = {
        "taken": taken,
        "rejected": rejected,
        "closed": len(closed),
        "open": len(opened),
        "expectancy_net_bps": _round(statistics.mean(nets)) if nets else None,
        "hit_rate": _round(sum(1 for n in nets if n > 0) / len(nets), 4) if nets else None,
        "avg_R": _round(statistics.mean(rs), 4) if rs else None,
        "by_pattern": by_pattern,
        "review_ca": sum(1 for t in trades if t["status"] == "REVIEW_CA"),
    }
    if rejects:  # O7: only when reject rows were simulated
        summary["by_decision"] = {"take": _decision_block(takes),
                                  "reject": _decision_block(rejects)}
    return summary


def simulate_hold(con, row: dict, asof: date | None = None) -> dict:
    """Plain 15-session hold twin (S4): same entry as simulate_row, exit at the
    CLOSE of the TIME_STOP_SESSIONS-th session (entry bar = session 1).

    No target/invalidation exits: this is the mechanical-hold comparator.
    """
    out = {"symbol": row.get("symbol", ""), "pattern": row.get("pattern", ""),
           "recorded_at": row.get("recorded_at", ""),
           "decision": str(row.get("decision") or "take").strip().lower() or "take",
           "status": "ERROR", "exit_reason": "", "entry_date": None, "exit_date": None,
           "exit_price": None, "sim_entry": None}
    entry_form = _num(row.get("entry"))
    invalidation = _num(row.get("invalidation"))
    recorded = _day(row.get("recorded_at"))
    if recorded is None or entry_form is None or invalidation is None:
        out["exit_reason"] = "bad row: recorded_at/entry/invalidation required"
        return out
    bars = _bars(con, out["symbol"], asof)
    entry_idx = next((i for i, b in enumerate(bars) if _day(b["date"]) > recorded), None)
    if entry_idx is None:
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars after recorded_at"
        return out
    sim_entry = bars[entry_idx]["open"]
    out["sim_entry"] = _round(sim_entry, 4)
    out["entry_date"] = bars[entry_idx]["date"]
    exit_idx = entry_idx + TIME_STOP_SESSIONS - 1
    if exit_idx >= len(bars):
        last = bars[-1]
        out["status"] = "OPEN"
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        return out
    exit_price = bars[exit_idx]["close"]
    hold = bars[entry_idx:exit_idx + 1]
    gross = (exit_price - sim_entry) / sim_entry * 1e4
    risk = sim_entry - invalidation
    out.update({
        "status": "CLOSED", "exit_date": bars[exit_idx]["date"],
        "exit_price": _round(exit_price, 4), "exit_reason": "time_stop",
        "gross_bps": _round(gross), "net_bps": _round(gross - TARIFF_BPS),
        "stress_net_bps": _round(gross - STRESS_BPS),
        "R_gross": _round((exit_price - sim_entry) / risk, 4) if risk else None,
        "MAE_pct": _round(min(b["low"] for b in hold) / sim_entry - 1, 4),
        "MFE_pct": _round(max(b["high"] for b in hold) / sim_entry - 1, 4),
    })
    return out


def paired_exits(journal_path: str, db_path: str, asof: str | None = None,
                 seed: int = 20261222, n_boot: int = 2000) -> dict:
    """S4 paired-exit harness: rule exits vs a plain hold on identical entries.

    Month-block bootstrap over the rule arm's entry month; lb95 is the 2.5th
    percentile of resampled mean paired differences (deterministic per seed).
    """
    empty = {"ok": True, "n_pairs": 0, "mean_diff_bps": None, "lb95_bps": None,
             "rule_expectancy_net46": None, "hold_expectancy_net46": None, "rows": []}
    path = Path(journal_path)
    if not path.is_file():
        return empty
    asof_day = _day(asof) if asof else None
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    rows: list[dict] = []
    try:
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                if str(row.get("decision", "")).strip().lower() != "take":
                    continue
                rule = simulate_row(con, row, asof_day, no_fill_guard=True,
                                    corp_action_guard=True)
                hold = simulate_hold(con, row, asof_day)
                if rule["status"] in ("NO_FILL", "REVIEW_CA"):
                    continue
                if rule["status"] != "CLOSED" or hold["status"] != "CLOSED":
                    continue
                try:  # same non-trade test on the hold arm (it has no guards)
                    h_entry = float(hold.get("sim_entry") or 0)
                    tgt, inv = float(row["target"]), float(row["invalidation"])
                except (KeyError, TypeError, ValueError):
                    continue
                if h_entry > 0 and (h_entry >= tgt or h_entry <= inv):
                    continue
                rows.append({
                    "symbol": rule["symbol"], "pattern": rule["pattern"],
                    "entry_date": rule["entry_date"], "rule_reason": rule["exit_reason"],
                    "rule_net_bps": rule["net_bps"], "hold_net_bps": hold["net_bps"],
                    "diff_bps": _round(rule["net_bps"] - hold["net_bps"]),
                })
    finally:
        con.close()
    blocks: dict[str, list[float]] = {}
    for r in rows:
        blocks.setdefault(str(r["entry_date"])[:7], []).append(r["diff_bps"])
    keys = sorted(blocks)
    rng = random.Random(seed)
    means = []
    if keys:
        for _ in range(n_boot):
            sample: list[float] = []
            for _ in keys:
                sample.extend(blocks[rng.choice(keys)])
            means.append(statistics.mean(sample))
    means.sort()
    lb95 = means[int(0.025 * len(means))] if means else None
    return {"ok": True, "n_pairs": len(rows),
            "mean_diff_bps": _round(statistics.mean([r["diff_bps"] for r in rows])) if rows else None,
            "lb95_bps": _round(lb95) if lb95 is not None else None,
            "rule_expectancy_net46": _round(statistics.mean([r["rule_net_bps"] for r in rows])) if rows else None,
            "hold_expectancy_net46": _round(statistics.mean([r["hold_net_bps"] for r in rows])) if rows else None,
            "rows": rows}


def evaluate_journal(journal_path: str, db_path: str, asof: str | None = None,
                     no_fill_guard: bool = False,
                     corp_action_guard: bool = False,
                     simulate_rejects: bool = False,
                     corp_actions=None,
                     bearish_review: bool = False) -> dict:
    path = Path(journal_path)
    if not path.is_file():
        return {"ok": True, "trades": [], "note": "no journal yet"}
    asof_day = _day(asof) if asof else None
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    trades, taken, rejected = [], 0, 0
    try:
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                decision = str(row.get("decision", "")).strip().lower()
                if decision == "take" or (simulate_rejects and decision == "reject"):
                    if decision == "take":
                        taken += 1
                    else:
                        rejected += 1
                    trades.append(simulate_row(con, row, asof_day,
                                               no_fill_guard=no_fill_guard,
                                               corp_action_guard=corp_action_guard,
                                               corp_actions=corp_actions,
                                               bearish_review=bearish_review))
                else:
                    rejected += 1
    finally:
        con.close()
    summary = summarize(trades, taken, rejected)
    flagged = [t["net_bps"] for t in trades
               if t.get("status") == "CLOSED" and t.get("bearish_review")
               and t.get("net_bps") is not None]
    clean = [t["net_bps"] for t in trades
             if t.get("status") == "CLOSED" and not t.get("bearish_review")
             and t.get("net_bps") is not None]
    if flagged:
        summary["bearish_review"] = {
            "flagged": {"n": len(flagged), "mean_net46": _round(statistics.mean(flagged))},
            "unflagged": {"n": len(clean),
                          "mean_net46": _round(statistics.mean(clean)) if clean else None}}
    return {"ok": True, "summary": summary, "trades": trades}


def _load_manifests(manifest_dir) -> dict[str, dict]:
    """All immutable screen manifests flattened: key -> item (+ screen date)."""
    out: dict[str, dict] = {}
    for file in sorted(Path(manifest_dir).glob("*.json")):
        try:
            man = json.loads(file.read_text(encoding="utf-8"))
        except ValueError:
            continue
        screen_date = str(man.get("screen_date") or "")[:10]
        for key, item in (man.get("items") or {}).items():
            out[key] = {**item, "screen_date": screen_date,
                        "manifest_sha": man.get("manifest_sha")}
    return out


def _load_labels(labels_path) -> dict[str, dict]:
    """Hash-chained label rows: key -> row (first appearance wins)."""
    out: dict[str, dict] = {}
    path = Path(labels_path)
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("key") and row["key"] not in out:
            out[row["key"]] = row
    return out


def evaluate_s2(journal_path: str, db_path: str, asof: str | None = None,
                n_perm: int = 1000, seed: int = 20261222,
                labels_path: str | None = None,
                manifest_dir: str | None = None) -> dict:
    """S2 two-arm read: APPROVE vs REJECT labels, guards forced, stratified.

    Both guards are always on; rows whose entry opens beyond target/invalidation,
    with a target under 8% above the open, or hitting a split-like day are
    dropped. Strata = (screen_date or recorded date, pattern); the statistic is
    the pair-weighted mean of within-stratum (approve - reject) net46, with a
    one-sided permutation p over labels shuffled inside each stratum.
    """
    asof_day = _day(asof) if asof else None
    source: list[dict] = []
    coverage = None
    if labels_path and manifest_dir:
        manifests = _load_manifests(manifest_dir)
        labels = _load_labels(labels_path)
        per_date: dict[str, dict] = {}
        for key in manifests:
            rec = per_date.setdefault(manifests[key]["screen_date"],
                                      {"eligible": 0, "missing": 0})
            rec["eligible"] += 1
            if key not in labels:
                rec["missing"] += 1
        dropped = {d for d, v in per_date.items() if v["missing"]}
        frac = len(dropped) / len(per_date) if per_date else 0.0
        coverage = {"dates": len(per_date), "dates_dropped": len(dropped),
                    "dropped_frac": _round(frac, 4),
                    "verdict": "NOT MET" if frac > 0.10 else "OK"}
        for key, lab in labels.items():
            item = manifests.get(key)
            if item is None or item["screen_date"] in dropped:
                continue
            source.append({"recorded_at": item.get("trigger_date"),
                           "symbol": item.get("symbol"), "pattern": item.get("pattern"),
                           "entry": item.get("entry"),
                           "invalidation": item.get("invalidation"),
                           "target": item.get("target"), "label": lab.get("label"),
                           "screen_date": item.get("screen_date")})
    else:
        path = Path(journal_path)
        if not path.is_file():
            return {"ok": True, "n": 0, "note": "no journal yet"}
        with path.open(newline="") as handle:
            source = list(csv.DictReader(handle))
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    rows, unlabelled = [], 0
    try:
        for row in source:
                label = str(row.get("label") or "").strip().upper()
                if label not in ("APPROVE", "REJECT"):
                    unlabelled += 1
                    continue
                sim = simulate_row(con, row, asof_day, no_fill_guard=True,
                                   corp_action_guard=True)
                if sim.get("status") in ("NO_FILL", "REVIEW_CA") \
                        or sim.get("status") != "CLOSED" or sim.get("net_bps") is None:
                    continue
                entry = float(sim.get("sim_entry") or 0)
                try:
                    target = float(row.get("target") or 0)
                except (TypeError, ValueError):
                    continue
                if entry > 0 and target > 0 and (target / entry - 1) < 0.08:
                    continue  # <8% at the open = no trade
                rows.append({"label": label, "net_bps": sim["net_bps"],
                             "stratum": f"{str(row.get('screen_date') or row.get('recorded_at'))[:10]}"
                                        f"|{_pattern_key(row.get('pattern'))}"})
    finally:
        con.close()
    arms = {}
    for lab in ("APPROVE", "REJECT"):
        vals = [r["net_bps"] for r in rows if r["label"] == lab]
        arms[lab] = {"n": len(vals),
                     "mean_net46": _round(statistics.mean(vals)) if vals else None}
    blocks: dict[str, dict[str, list]] = {}
    for r in rows:
        blocks.setdefault(r["stratum"], {"APPROVE": [], "REJECT": []})[r["label"]].append(r["net_bps"])
    pairs = {k: v for k, v in blocks.items() if v["APPROVE"] and v["REJECT"]}

    def stat(sel: dict) -> float | None:
        weight = sum(min(len(v["APPROVE"]), len(v["REJECT"])) for v in sel.values())
        if not weight:
            return None
        return sum(min(len(v["APPROVE"]), len(v["REJECT"]))
                   * (statistics.mean(v["APPROVE"]) - statistics.mean(v["REJECT"]))
                   for v in sel.values()) / weight

    observed = stat(pairs)
    rng = random.Random(seed)
    hits = total = 0
    if observed is not None:
        for _ in range(n_perm):
            shuffled = {}
            for key, val in pairs.items():
                vals = val["APPROVE"] + val["REJECT"]
                rng.shuffle(vals)
                shuffled[key] = {"APPROVE": vals[:len(val["APPROVE"])],
                                 "REJECT": vals[len(val["APPROVE"]):]}
            s = stat(shuffled)
            if s is not None:
                total += 1
                hits += 1 if s >= observed else 0
    return {"ok": True, "n_labelled_closed": len(rows), "unlabelled": unlabelled,
            "arms": arms,
            "stratified_diff_bps": _round(observed) if observed is not None else None,
            "p_one_sided": _round(hits / total, 4) if total else None,
            "strata_pairs": len(pairs), "coverage": coverage}


def pattern_scoreboard(journal_path: str, db_path: str, asof: str | None = None) -> dict:
    """Per-pattern closed-trade expectancy with both guards on."""
    payload = evaluate_journal(journal_path, db_path, asof,
                               no_fill_guard=True, corp_action_guard=True)
    groups: dict[str, list[dict]] = {}
    for trade in payload.get("trades", []):
        if trade.get("status") != "CLOSED" or trade.get("net_bps") is None:
            continue
        groups.setdefault(_pattern_key(trade.get("pattern")), []).append(trade)
    out = {}
    for pat, rows in sorted(groups.items()):
        nets = [r["net_bps"] for r in rows]
        rs = [r["R_gross"] for r in rows if r.get("R_gross") is not None]
        out[pat] = {"n": len(rows), "mean_net46": _round(statistics.mean(nets)),
                    "hit_rate": _round(sum(1 for x in nets if x > 0) / len(nets), 4),
                    "avg_R": _round(statistics.mean(rs), 4) if rs else None}
    return {"ok": True, "patterns": out}


def label_coverage(manifest_dir: str, labels_path: str) -> dict:
    """S2 coverage gate over immutable screen manifests vs recorded labels.

    A screen date with ANY eligible item unlabelled is dropped; more than 10%
    dropped dates means NOT MET. Labels are the hash-chained JSONL rows.
    """
    labelled = set()
    path = Path(labels_path)
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                labelled.add(str(json.loads(line).get("key") or ""))
            except ValueError:
                continue
    per = []
    for file in sorted(Path(manifest_dir).glob("*.json")):
        try:
            man = json.loads(file.read_text(encoding="utf-8"))
        except ValueError:
            continue
        eligible = set((man.get("items") or {}).keys())
        missing = eligible - labelled
        per.append({"screen_date": man.get("screen_date"), "eligible": len(eligible),
                    "missing": len(missing), "dropped": bool(missing)})
    dropped = [p for p in per if p["dropped"]]
    frac = len(dropped) / len(per) if per else 0.0
    return {"ok": True, "dates": len(per), "dates_dropped": len(dropped),
            "dropped_frac": _round(frac, 4), "dates_detail": per,
            "verdict": "NOT MET" if frac > 0.10 else "OK"}


def _write_csv(payload: dict, out: str | None) -> None:
    fields = TRADE_FIELDS
    stream = open(out, "w", newline="") if out else sys.stdout
    try:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for trade in payload["trades"]:
            writer.writerow(trade)
    finally:
        if out:
            stream.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Close-out + MTM engine for the manual paper journal (read-only DB).")
    parser.add_argument("--journal", default="data/manual_journal.csv")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--asof", help="YYYY-MM-DD (cap bars at this date)")
    parser.add_argument("--no-fill-guard", action="store_true",
                        help="entry open beyond target/invalidation = NO_FILL non-trade")
    parser.add_argument("--corp-action-guard", action="store_true",
                        help="split/bonus-like day in the hold window = REVIEW_CA")
    parser.add_argument("--simulate-rejects", action="store_true",
                        help="also simulate decision=reject rows (by_decision summary)")
    parser.add_argument("--corp-actions",
                        help="verified action table CSV (symbol,ex_date,ratio) for O1 adjustment")
    parser.add_argument("--evaluate-s2", action="store_true",
                        help="S2 two-arm read by label (guards forced, stratified)")
    parser.add_argument("--labels", help="hash-chained manual_labels.jsonl for S2")
    parser.add_argument("--manifest-dir", help="screen manifest dir for S2 coverage")
    parser.add_argument("--paired-exits", action="store_true",
                        help="S4 paired rule-exit vs plain-hold comparison")
    parser.add_argument("--permutations", type=int, default=1000,
                        help="S2 label permutations")
    parser.add_argument("--bearish-review", action="store_true",
                        help="flag hold windows with a bearish reversal (P12) and compare")
    parser.add_argument("--scoreboard", action="store_true",
                        help="per-pattern expectancy table (guards on)")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument("--out", help="write the formatted payload to this file")
    args = parser.parse_args(argv)

    if args.paired_exits:
        print(json.dumps(paired_exits(args.journal, args.db, args.asof), indent=2))
        return 0
    if args.evaluate_s2:
        print(json.dumps(evaluate_s2(args.journal, args.db, args.asof,
                                     n_perm=args.permutations,
                                     labels_path=args.labels,
                                     manifest_dir=args.manifest_dir), indent=2))
        return 0
    if args.scoreboard:
        print(json.dumps(pattern_scoreboard(args.journal, args.db, args.asof), indent=2))
        return 0
    actions = None
    if args.corp_actions:
        from research.event_prep import load_corp_actions
        actions = load_corp_actions(args.corp_actions)
    payload = evaluate_journal(args.journal, args.db, args.asof, args.no_fill_guard,
                               args.corp_action_guard, args.simulate_rejects,
                               corp_actions=actions,
                               bearish_review=args.bearish_review)
    if args.format == "csv":
        if "note" in payload:
            print(payload["note"], file=sys.stderr)
            payload = {"ok": True, "trades": []}
        _write_csv(payload, args.out)
        if args.out:
            print(json.dumps({"ok": payload["ok"], "out": args.out, "trades": len(payload["trades"])}))
    else:
        text = json.dumps(payload, indent=2)
        if args.out:
            Path(args.out).write_text(text)
            print(json.dumps({"ok": payload["ok"], "out": args.out,
                              "trades": len(payload["trades"])}))
        else:
            print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
