"""Paper-league API for the browser sidepanel.

Thin wrapper over ``modules.stock_analyser.paper.cli``: its commands already
return plain dicts, so no finance logic is duplicated here. Read endpoints are
open; mutating endpoints need a human JWT (or dev skip-auth), like economy.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Body, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool

from agent_core.server import app
from agent_core.server.auth import require_auth

try:  # server adds `codebase/` to sys.path; keep importable outside PIE
    from modules.stock_analyser.paper import cli as paper_cli
    from modules.stock_analyser.paper import league as paper_league
    from modules.stock_analyser.paper import trees as paper_trees
except Exception:  # pragma: no cover - only when run outside PIE
    paper_cli = paper_league = paper_trees = None


_WS = Path(__file__).resolve().parents[3]
_BHAV_COLS = ("date", "open", "high", "low", "close", "qty", "deliv_per", "turnover_lacs")


def _require() -> None:
    if paper_cli is None:
        raise HTTPException(status_code=503, detail="stock analyser unavailable")


def _bhav_db() -> Optional[Path]:
    """NSE bhav archive DB; read-only, discovered by known workspace names."""
    for name in ("bhav_copy.db", "bhav.db"):
        p = _WS / "data" / name
        if p.is_file():
            return p
    return None


def _bhav_ro():
    p = _bhav_db()
    if p is None:
        raise HTTPException(status_code=404, detail="NSE bhav database not found")
    return sqlite3.connect(f"file:{p}?mode=ro", uri=True)


def _db(body: Optional[Dict[str, Any]]) -> Optional[str]:
    return (body or {}).get("db")


def _need(body: Dict[str, Any], key: str) -> str:
    value = (body or {}).get(key)
    if not isinstance(value, str) or not value.strip():
        raise HTTPException(status_code=400, detail=f"{key} is required")
    return value.strip()


def _trees_payload(db_path: Optional[str]) -> Dict[str, Any]:
    """Same fields as `cli.cmd_trees`, but structured for the UI."""
    from modules.stock_analyser.data.store import connect

    rows: List[Dict[str, Any]] = []
    trees = paper_trees.list_trees(db_path, include_dead=True)
    con = connect(db_path)
    try:
        for t in trees:
            syms = paper_trees.members(t["tree_id"], db_path)
            n_open, hold = 0, 0.0
            if syms:
                q = ",".join("?" * len(syms))
                for _sym, qty, px_in in con.execute(
                        f"SELECT symbol,qty,px_in FROM paper_trades WHERE strategy IN ({q})"
                        " AND status='OPEN'", syms).fetchall():
                    n_open += 1
                    hold += (qty or 0) * (px_in or 0)
            rows.append({**t, "members": syms, "subtrees": len(syms),
                         "open": n_open, "holding": round(hold, 0)})
    finally:
        con.close()
    return {"items": rows,
            "default": (paper_trees.default_tree(db_path) or {}).get("tree_id")}


# --- read -----------------------------------------------------------------
@app.get("/api/paper/trees")
async def paper_trees_route(user: dict = Depends(require_auth)):
    _require()
    return await run_in_threadpool(_trees_payload, None)


@app.get("/api/paper/portfolio")
async def paper_portfolio(tree: Optional[str] = None, cached: bool = False,
                          user: dict = Depends(require_auth)):
    _require()

    def work():
        tid, syms = paper_cli.resolve_tree(tree)
        return paper_cli.portfolio(syms, tree_id=tid, offline=cached)

    return await run_in_threadpool(work)


@app.get("/api/paper/shadow")
async def paper_shadow(horizon: int = 21, user: dict = Depends(require_auth)):
    _require()

    def work():
        return {"picks": paper_league.shadow_eval(horizon=horizon),
                "ic": paper_league.shadow_ic(horizon=horizon)}

    return await run_in_threadpool(work)


# --- actions (mutating) ---------------------------------------------------
@app.post("/api/paper/next")
async def paper_next(body: dict = Body(default={}),
                     user: dict = Depends(require_auth)):
    _require()
    trees = (body or {}).get("trees") or None
    return await run_in_threadpool(paper_cli.next_day, trees, _db(body))


@app.post("/api/paper/migrate")
async def paper_migrate(body: dict = Body(default={}),
                        user: dict = Depends(require_auth)):
    _require()
    out = await run_in_threadpool(
        paper_cli.migrate, _need(body, "from_tree"),
        _need(body, "to_tree"), _db(body))
    if out.get("error"):
        raise HTTPException(status_code=409, detail=str(out["error"]))
    return out


@app.post("/api/paper/promote")
async def paper_promote(body: dict = Body(default={}),
                        user: dict = Depends(require_auth)):
    _require()
    out = await run_in_threadpool(
        paper_cli.cmd_promote, _need(body, "run"),
        _need(body, "policy"), _db(body))
    if out.get("error"):
        raise HTTPException(status_code=409, detail=str(out["error"]))
    return out


@app.post("/api/paper/launch")
async def paper_launch(body: dict = Body(default={}),
                       user: dict = Depends(require_auth)):
    _require()
    out = await run_in_threadpool(
        paper_cli.cmd_launch, _need(body, "run"),
        _need(body, "policy"), _db(body))
    if out.get("error"):
        raise HTTPException(status_code=409, detail=str(out["error"]))
    return out


@app.post("/api/paper/backfill")
async def paper_backfill(body: dict = Body(default={}),
                         user: dict = Depends(require_auth)):
    _require()
    b = body or {}
    out = await run_in_threadpool(
        paper_cli.cmd_backfill, b.get("universe") or "MY_UNIVERSE_200",
        b.get("symbols"), b.get("span") or "1mo",
        b.get("timeframe") or "1D", _db(b))
    return out


@app.post("/api/paper/retire")
async def paper_retire(body: dict = Body(default={}),
                       user: dict = Depends(require_auth)):
    _require()
    try:
        window = int((body or {}).get("window_days", 21))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="window_days must be an int")
    return {"retired": await run_in_threadpool(
        paper_trees.retire_expired, window, _db(body))}


# --- dataset viewer (read-only) -------------------------------------------
@app.get("/api/paper/datasets")
async def paper_datasets(user: dict = Depends(require_auth)):
    """Registered research datasets, with their frozen split metadata."""
    _require()
    from modules.stock_analyser.data import datasets

    def work():
        items = []
        for d in datasets.list_datasets():
            full = datasets.get_dataset(d["id"]) or d
            splits = full.get("splits") or {}
            items.append({**d,
                          "members": splits.get("members") or [],
                          "snapshot": splits.get("universe_snapshot_hash") or "",
                          "bounds": {k: v for k, v in splits.items()
                                     if k not in ("members", "universe_snapshot_hash")}})
        return {"items": items, "regimes": datasets.REGIMES}

    return await run_in_threadpool(work)


@app.get("/api/paper/datasets/bhav/summary")
async def paper_bhav_summary(user: dict = Depends(require_auth)):
    """Coverage of the NSE bhav archive and its ingest ledger."""
    def work():
        con = _bhav_ro()
        try:
            rows, syms, d0, d1 = con.execute(
                "SELECT COUNT(*), COUNT(DISTINCT symbol), MIN(date), MAX(date)"
                " FROM bhav_eq WHERE series='EQ'").fetchone()
            ingest = [{"kind": r[0], "status": r[1], "n": r[2]} for r in con.execute(
                "SELECT kind,status,COUNT(*) FROM ingest_days GROUP BY kind,status"
                " ORDER BY kind,status")]
            oi_days, oi_last = con.execute(
                "SELECT COUNT(DISTINCT date), MAX(date) FROM part_oi").fetchone()
            return {"rows": rows, "symbols": syms, "start": d0, "end": d1,
                    "ingest": ingest, "oi_days": oi_days, "oi_last": oi_last}
        finally:
            con.close()

    return await run_in_threadpool(work)


@app.get("/api/paper/datasets/bhav/symbols")
async def paper_bhav_symbols(q: str = "", limit: int = 40,
                             user: dict = Depends(require_auth)):
    def work():
        con = _bhav_ro()
        try:
            return {"items": [r[0] for r in con.execute(
                "SELECT DISTINCT symbol FROM bhav_eq WHERE series='EQ' AND symbol LIKE ?"
                " ORDER BY symbol LIMIT ?", (f"{q.strip().upper()}%", min(5000, max(1, limit))))]}
        finally:
            con.close()

    return await run_in_threadpool(work)


@app.get("/api/paper/datasets/bhav/series")
async def paper_bhav_series(symbol: str, days: int = 60,
                            user: dict = Depends(require_auth)):
    """Most recent daily OHLCV + delivery rows for one symbol.

    days=0 means ALL history for the symbol (cap 2000 rows); otherwise
    the most recent `days` rows (cap 2000). Default 60."""
    sym = symbol.strip().upper()
    if not sym:
        raise HTTPException(status_code=400, detail="symbol is required")
    limit = 2000 if days == 0 else min(2000, max(1, days))

    def work():
        con = _bhav_ro()
        try:
            rows = con.execute(
                "SELECT date,open,high,low,close,qty,deliv_per,turnover_lacs FROM bhav_eq"
                " WHERE series='EQ' AND symbol=? ORDER BY date DESC LIMIT ?",
                (sym, limit)).fetchall()
            return {"symbol": sym,
                    "rows": [dict(zip(_BHAV_COLS, r)) for r in reversed(rows)]}
        finally:
            con.close()

    return await run_in_threadpool(work)


@app.get("/api/paper/manual/scan-entry")
async def paper_manual_scan_entry(symbol: str, cursor_date: str,
                                  user: dict = Depends(require_auth)):
    """Minimal bars for one auto-replace candidate evaluation.

    Returns the first bar strictly after cursor_date (the would-be entry,
    whose open the frontend band-checks and passes to the filter mirror)
    plus up to 260 bars ending at cursor_date for gate lookbacks. This
    replaces a full-history download per scanned candidate.
    """
    import re as _re
    sym = symbol.strip().upper()
    if not sym:
        raise HTTPException(status_code=400, detail="symbol is required")
    if not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", cursor_date or ""):
        raise HTTPException(status_code=422, detail="cursor_date=YYYY-MM-DD required")

    def work():
        con = _bhav_ro()
        try:
            nxt = con.execute(
                "SELECT date,open,high,low,close,qty,deliv_per,turnover_lacs FROM bhav_eq"
                " WHERE series='EQ' AND symbol=? AND date>? ORDER BY date LIMIT 1",
                (sym, cursor_date)).fetchone()
            hist = con.execute(
                "SELECT date,open,high,low,close,qty,deliv_per,turnover_lacs FROM bhav_eq"
                " WHERE series='EQ' AND symbol=? AND date<=? ORDER BY date DESC LIMIT 260",
                (sym, cursor_date)).fetchall()
            return {"symbol": sym,
                    "entry_bar": dict(zip(_BHAV_COLS, nxt)) if nxt else None,
                    "history_rows": [dict(zip(_BHAV_COLS, r)) for r in reversed(hist)]}
        finally:
            con.close()

    return await run_in_threadpool(work)


def _n500_symbols() -> set[str]:
    """Nifty-500 symbol set (empty when the list is missing)."""
    import csv as _csv
    path = _WS / "data" / "ind_nifty500list.csv"
    try:
        with path.open(newline="", encoding="utf-8") as fh:
            return {str(r.get("Symbol") or "").strip().upper()
                    for r in _csv.DictReader(fh) if r.get("Symbol")}
    except OSError:
        return set()


def _pattern_token(value) -> str:
    """Leading P<n> token (e.g. P10_morning_star -> P10).

    Never [:2]: that merges P1 with P10-P13, so enabling P10 would enable P1.
    """
    token = str(value or "").split("_")[0].strip().upper()
    return token if token.startswith("P") and token[1:].isdigit() else ""


def _scan_replace_core(work_items: list[dict]) -> dict:
    """Pure scan core for POST /manual/scan-replace (unit-testable).

    work_items: [{symbol, pattern, trigger_date, level, invalidation, target,
                  target_pct, quality_score, entry, entry_date, pass, reasons}]
    where pass/reasons are precomputed by the caller (Python evaluate_filter
    with profiles). Applies the stepwise 8/5/3/0 floors in fixture order.
    """
    for floor in (8, 5, 3, 0):
        for rank, it in enumerate(
                (w for w in work_items if float(w.get("target_pct") or 0) >= floor), 1):
            if it.get("pass"):
                return {"found": True, "floor": floor, "rank": rank,
                        "symbol": it["symbol"], "pattern": it.get("pattern"),
                        "entry": it.get("entry"), "entry_date": it.get("entry_date"),
                        "invalidation": it.get("invalidation"), "target": it.get("target"),
                        "target_pct": it.get("target_pct"),
                        "quality_score": it.get("quality_score")}
    return {"found": False}


@app.post("/api/paper/manual/scan-replace")
async def paper_manual_scan_replace(body: Dict[str, Any] = Body(...),
                                    user: dict = Depends(require_auth)):
    """Server-side auto-replace scan: one request for the whole pool.

    Body: {cursor_date, run_id, slot_replaces, enabled_patterns: [P1..],
           held: [symbols], sleeve: float}
    Returns {found, floor, rank, symbol, ..., funnel:{...}, rows: n}.
    Rejected verdicts (floor-8 pass only, as before) are appended to the
    dump file server-side; the browser receives only the winner + funnel.
    """
    import re as _re
    cursor_date = str(body.get("cursor_date") or "")[:10]
    if not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", cursor_date):
        raise HTTPException(status_code=422, detail="cursor_date=YYYY-MM-DD required")
    enabled = {_pattern_token(p) for p in (body.get("enabled_patterns") or [])}
    held = {str(s).upper() for s in (body.get("held") or [])}
    run_id = str(body.get("run_id") or "")[:40]
    slot_replaces = str(body.get("slot_replaces") or "")[:120]
    universe = str(body.get("universe") or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    gates = str(body.get("gates") or "v3").strip().lower()
    if gates not in ("v1", "v2", "v3", "neg", "none"):
        raise HTTPException(status_code=422, detail="gates must be v1|v2|v3|neg|none")
    candle_gate = str(body.get("candle_gate") or "").strip().lower()
    if candle_gate not in ("", "bullish"):
        raise HTTPException(status_code=422, detail="candle_gate must be ''|bullish")
    try:
        candle_min_quality = float(body.get("candle_min_quality") or 80)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="candle_min_quality must be a number")
    try:
        slot = int(body.get("slot") or 0)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="slot must be an integer")
    try:
        sleeve = float(body.get("sleeve"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="sleeve must be a number")

    def work():
        stock = str(_WS / "codebase" / "modules" / "stock_analyser")
        if stock not in sys.path:
            sys.path.append(stock)
        from modules.stock_analyser.research.filter_v1 import evaluate_filter as _ev
        import pandas as _pd
        n500 = _n500_symbols() if universe == "n500" else None
        # visible events at cursor (lazy chunk preferred, DB/JSON fallback)
        jpath = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                                    str(_WS / "data" / "pattern_timeline.json")))
        con = _bhav_ro()
        # Rolling 4-session pool: a trigger from the last 4 sessions stays
        # eligible at the cursor (newest occurrence wins per event).
        days = [r[0] for r in con.execute(
            "SELECT DISTINCT date FROM bhav_eq WHERE series='EQ' AND date<=?"
            " ORDER BY date DESC LIMIT ?", (cursor_date, RECENT_SESSIONS)).fetchall()]
        merged: dict[tuple, dict] = {}
        for ago, day in enumerate(days):
            hit_day = _timeline_lazy_query(jpath, str(day))
            if hit_day is None:
                hit_day = _timeline_query_db(_timeline_db_path(jpath), jpath, str(day))
            if hit_day is None:
                continue
            for e in hit_day["events"]:
                key = (e.get("symbol"), e.get("pattern"), e.get("date"))
                if key not in merged or ago < merged[key]["sessions_ago"]:
                    merged[key] = {**e, "sessions_ago": ago}
        pool = [e for e in merged.values()
                if e.get("state") == "triggered"
                and _pattern_token(e.get("pattern")) in enabled
                and str(e.get("symbol") or "").upper() not in held
                and (n500 is None or str(e.get("symbol") or "").upper() in n500)]
        pool.sort(key=lambda e: -(float(e.get("quality_score") or 0)))
        funnel = {"total": len(pool), "band_fail": 0, "evaluated": 0, "rejected": 0,
                  "candle_fail": 0,
                  "reasons": {}, "pass_floor": None, "universe": universe,
                  "recent_sessions": len(days)}
        verdict_rows: list[dict] = []
        winner = None
        try:
            for floor in (8, 5, 3, 0):
                for rank, e in enumerate(
                        (x for x in pool if float(x.get("target_pct") or 0) >= floor), 1):
                    sym = str(e.get("symbol") or "").upper()
                    nxt = con.execute(
                        "SELECT open FROM bhav_eq WHERE series='EQ' AND symbol=?"
                        " AND date>? ORDER BY date LIMIT 1", (sym, cursor_date)).fetchone()
                    if not nxt:
                        continue
                    entry = float(nxt[0])
                    inv = float(e["invalidation"])
                    tgt = float(e["target"])
                    if not (entry > 0 and inv < entry < tgt):
                        if floor == 8:
                            funnel["band_fail"] += 1
                        continue
                    if floor == 8:
                        funnel["evaluated"] += 1
                    hist = con.execute(
                        "SELECT date,open,high,low,close,qty,deliv_per,turnover_lacs"
                        " FROM bhav_eq WHERE series='EQ' AND symbol=? AND date<=?"
                        " ORDER BY date DESC LIMIT 260", (sym, cursor_date)).fetchall()
                    frame = _pd.DataFrame(
                        [dict(zip(_BHAV_COLS, r)) for r in reversed(hist)],
                        columns=list(_BHAV_COLS))
                    cand = {"pattern": e.get("pattern"), "trigger_date": e.get("date"),
                            "level": e.get("level"), "invalidation": inv, "target": tgt}
                    fv = _ev(frame, cand, asof=cursor_date, entry_price=entry, gates=gates)
                    if fv["verdict"] != "PASS":
                        if floor == 8:
                            funnel["rejected"] += 1
                            for reason in fv["reasons"] or ["insufficient-bars"]:
                                funnel["reasons"][reason] = funnel["reasons"].get(reason, 0) + 1
                            verdict_rows.append({
                                "cursor_date": cursor_date, "symbol": sym,
                                "pattern": _pattern_token(e.get("pattern")), "verdict": "REJECT",
                                "reasons": fv["reasons"] or ["insufficient-bars"],
                                "entry": entry, "invalidation": inv, "target": tgt,
                                "slot_replaces": slot_replaces, "run_id": run_id})
                        continue
                    candle_q, candle_name = 0.0, ""
                    if candle_gate == "bullish":
                        from modules.stock_analyser.research.candle_patterns import select_bullish
                        trig_day = str(e.get("date") or cursor_date)[:10]
                        hist_c = frame[frame["date"].astype(str).str[:10] <= trig_day]
                        sig = select_bullish(hist_c.to_dict("records"),
                                             min_quality=candle_min_quality)
                        if sig:
                            candle_q = float(sig["pattern"]["quality"])
                            candle_name = sig["pattern"]["name"]
                        else:
                            funnel["candle_fail"] += 1
                    # PASS: band already ok; check 1%-risk qty server-side
                    import math as _math
                    sq = _math.floor(sleeve / entry) if entry > 0 else 0
                    stop = entry - inv
                    rq = _math.floor(500.0 / stop) if stop > 0 else sq
                    qty = max(0, min(sq, rq))
                    if qty < 1:
                        continue
                    ndate = con.execute(
                        "SELECT date FROM bhav_eq WHERE series='EQ' AND symbol=?"
                        " AND date>? ORDER BY date LIMIT 1", (sym, cursor_date)).fetchone()[0]
                    cand_winner = {"found": True, "floor": floor, "rank": rank, "symbol": sym,
                              "pattern": e.get("pattern"), "entry": entry,
                              "sessions_ago": e.get("sessions_ago"),
                              "entry_date": str(ndate)[:10], "invalidation": inv,
                              "target": tgt, "target_pct": e.get("target_pct"),
                              "quality_score": e.get("quality_score"), "qty": qty,
                              "candle_quality": candle_q, "candle_pattern": candle_name,
                              "risk_inr": round(qty * (entry - inv)),
                              "position": {
                                  "symbol": sym, "pattern": e.get("pattern"),
                                  "trigger_date": cursor_date,
                                  "entry_date": str(ndate)[:10], "entry_price": entry,
                                  "invalidation": inv, "target": tgt,
                                  "target_pct": e.get("target_pct"),
                                  "quality_score": e.get("quality_score"),
                                  "rs_pct20": e.get("rs_pct20"),
                                  "weekly_pass": e.get("weekly_pass"),
                                  "pattern_geom": None, "_slot": slot, "_sleeve": sleeve,
                                  "_qty": qty,
                                  "_replaces": slot_replaces or "free-slot",
                                  "_takenAtIdx": None,
                                  "filter_verdict": "PASS", "filter_reasons": [],
                                  "filter_floor": floor,
                                  "candle_pattern": candle_name}}
                    if winner is None or candle_q > winner.get("candle_quality", 0):
                        winner = cand_winner
                        funnel["pass_floor"] = floor
                    verdict_rows.append({
                        "cursor_date": cursor_date, "symbol": sym,
                        "pattern": _pattern_token(e.get("pattern")), "verdict": "PASS",
                        "reasons": [], "entry": entry, "invalidation": inv, "target": tgt,
                        "slot_replaces": slot_replaces, "run_id": run_id})
                    if not candle_gate:
                        break
                if winner:
                    break
        finally:
            con.close()
        rows_total = 0
        for vr in verdict_rows:
            row = {f: "" for f in _FILTER_DUMP_FIELDS}
            row.update(
                recorded_at=datetime.now(timezone.utc).isoformat(),
                cursor_date=vr["cursor_date"], symbol=vr["symbol"],
                pattern=vr["pattern"], verdict=vr["verdict"],
                reasons=";".join(str(r) for r in vr["reasons"])[:500],
                entry=vr["entry"], invalidation=vr["invalidation"], target=vr["target"],
                slot_replaces=((run_id + " ") if run_id else "") + slot_replaces)
            rows_total = _filter_dump_append(row)
        out = dict(winner) if winner else {"found": False}
        out["funnel"] = funnel
        out["rows"] = rows_total
        return out

    return await run_in_threadpool(work)


_MANUAL_CANDIDATES = _WS / "data" / "manual_candidates.json"
_MANUAL_JOURNAL = _WS / "data" / "manual_journal.csv"
_JOURNAL_LOCK = threading.Lock()
_JOURNAL_FIELDS = ("recorded_at", "symbol", "pattern", "decision", "entry",
                   "invalidation", "target", "size_shares", "risk_inr", "thesis",
                   "event_note", "screen_date", "label", "reason", "seed",
                   "engine_version")
_MANUAL_FILTER_DUMP = _WS / "data" / "filter_verdicts_dump.md"
_FILTER_DUMP_LOCK = threading.Lock()
_FILTER_DUMP_FIELDS = ("recorded_at", "cursor_date", "symbol", "pattern", "verdict",
                      "reasons", "entry", "invalidation", "target", "slot_replaces")


def _filter_dump_path() -> Path:
    return Path(os.environ.get("PIE_FILTER_DUMP_MD", str(_MANUAL_FILTER_DUMP)))


def _filter_dump_append(row: dict) -> int:
    """Append one markdown table row (locked, sync; called via threadpool)."""
    with _FILTER_DUMP_LOCK:
        path = _filter_dump_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        max_bytes = int(os.environ.get("PIE_FILTER_DUMP_MAX_BYTES", "5242880") or 5242880)
        if path.exists() and path.stat().st_size > max_bytes:
            backup = path.with_name(path.name + ".1")
            backup.unlink(missing_ok=True)
            path.replace(backup)
        if not path.exists():
            path.write_text(
                "# Filter verdicts dump (D6 replay auto-replace)\n\n"
                "| recorded_at | cursor | symbol | pattern | verdict | reasons | entry | inv | target | replaces |\n"
                "|---|---|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
        # Identity + economics dedupe (reasons excluded: a stale re-scan can add
        # reasons). run_id prefixes slot_replaces but is stripped for the key.
        key_fields = ("cursor_date", "symbol", "pattern", "verdict", "entry",
                      "invalidation", "target", "slot_replaces")

        def _key(source: dict) -> tuple:
            values = []
            for field in key_fields:
                value = str(source.get(field, ""))
                if field == "slot_replaces":
                    parts = value.split()
                    value = parts[-1] if parts else ""
                values.append(value)
            return tuple(values)

        wanted = _key(row)
        data_rows = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("| 20"):
                continue
            data_rows += 1
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) >= len(_FILTER_DUMP_FIELDS):
                if _key(dict(zip(_FILTER_DUMP_FIELDS, cells))) == wanted:
                    return data_rows
        cells = [str(row.get(field, "")).replace("\n", " ").replace("|", "\\|")
                 for field in _FILTER_DUMP_FIELDS]
        with path.open("a", encoding="utf-8") as handle:
            handle.write("| " + " | ".join(cells) + " |\n")
        return data_rows + 1


def _filter_dump_clear() -> bool:
    with _FILTER_DUMP_LOCK:
        _filter_dump_path().unlink(missing_ok=True)
    return True


_LABELS_LOCK = threading.Lock()
_LABEL_ENUM = ("APPROVE", "REJECT")
_BLIND_FIELDS = ("quality_score", "filter_v1", "filter_verdict", "filter_reasons")


def _labels_path() -> Path:
    return Path(os.environ.get("PIE_MANUAL_LABELS", str(_WS / "data" / "manual_labels.jsonl")))


def _manifest_path() -> Path:
    return Path(os.environ.get("PIE_MANUAL_MANIFEST",
                               str(_WS / "data" / "manual_screen_manifest.json")))


def _manifest_dir() -> Path:
    return Path(os.environ.get("PIE_MANUAL_MANIFEST_DIR",
                               str(_WS / "data" / "manual_screen_manifests")))


def _label_key(symbol, pattern, trigger_date) -> str:
    return (f"{str(symbol or '').upper()}|{_pattern_token(pattern)}"
            f"|{str(trigger_date or '')[:10]}")


def _read_labels() -> list[dict]:
    path = _labels_path()
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def _label_index() -> dict[str, dict]:
    return {r["key"]: r for r in _read_labels() if r.get("key")}


def _append_label(entry: dict) -> dict:
    """Append one hash-chained label row; first appearance only (409 otherwise)."""
    path = _labels_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LABELS_LOCK:
        rows = _read_labels()
        if any(r.get("key") == entry["key"] for r in rows):
            raise HTTPException(status_code=409, detail=f"already labelled: {entry['key']}")
        prev = str(rows[-1].get("entry_hash") or "") if rows else "0" * 64
        entry["prev_hash"] = prev
        payload = json.dumps({k: entry[k] for k in sorted(entry) if k != "entry_hash"},
                             sort_keys=True, separators=(",", ":"))
        entry["entry_hash"] = hashlib.sha256((prev + payload).encode()).hexdigest()
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def _blind_items(items: list[dict]) -> list[dict]:
    """Strip quality/filter fields until the candidate has a recorded label."""
    labelled = _label_index()
    out = []
    for raw in items:
        it = dict(raw)
        if _label_key(it.get("symbol"), it.get("pattern"), it.get("trigger_date")) not in labelled:
            for field in _BLIND_FIELDS:
                it.pop(field, None)
            it["blind"] = True
        out.append(it)
    return out


def _write_screen_manifest(items: list[dict], screen_date: str, universe: str) -> dict:
    """Immutable eligible-set record for the blind label endpoint."""
    rows = {}
    for it in items:
        pat = str(it.get("pattern") or "")
        trig = str(it.get("trigger_date") or "")[:10]
        rows[_label_key(it.get("symbol"), pat, trig)] = {
            "symbol": it.get("symbol"), "pattern": pat, "trigger_date": trig,
            "entry": it.get("close"), "invalidation": it.get("invalidation"),
            "target": it.get("target"), "target_pct": it.get("target_pct"),
            "breakout_confirmed": it.get("breakout_confirmed"),
        }
    body = {"screen_date": str(screen_date)[:10], "universe": universe,
            "detector_version": next((i.get("detector_version") for i in items
                                      if i.get("detector_version")), "unknown"),
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "items": rows}
    body["manifest_sha"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    text = json.dumps(body, indent=1, sort_keys=True)
    path = _manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    imm = _manifest_dir() / f"{body['screen_date']}-{body['manifest_sha'][:12]}.json"
    imm.parent.mkdir(parents=True, exist_ok=True)
    if not imm.exists():
        imm.write_text(text, encoding="utf-8")
    return {"screen_date": body["screen_date"],
            "manifest_sha": body["manifest_sha"], "items": len(rows)}


@app.get("/api/paper/manual/candidates")
async def paper_manual_candidates(user: dict = Depends(require_auth)):
    """Latest manual_screen candidates (JSON produced by --json-out)."""
    path = Path(os.environ.get("PIE_MANUAL_CANDIDATES_JSON",
                               str(_MANUAL_CANDIDATES)))
    if not path.is_file():
        return {"items": [], "note": "no candidates file — run "
                "manual_screen.py --json-out data/manual_candidates.json"}
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise HTTPException(status_code=500,
                            detail=f"candidates file unreadable: {e}")
    items = items if isinstance(items, list) else []
    return {"items": _blind_items(items), "source": str(path)}


@app.post("/api/paper/manual/label")
async def paper_manual_label(body: Dict[str, Any] = Body(...),
                             user: dict = Depends(require_auth)):
    """Record a blind human label (APPROVE/REJECT) before the verdict is shown.

    Levels come from the latest screen manifest, never the client; the label is
    accepted only for the latest bhav session and before 09:15 IST on the next
    weekday. Rows are append-only and hash-chained in data/manual_labels.jsonl.
    """
    from datetime import date as _date, datetime as _dt, time as _time
    from datetime import timedelta as _td
    from zoneinfo import ZoneInfo
    label = str(body.get("label") or "").strip().upper()
    if label not in _LABEL_ENUM:
        raise HTTPException(status_code=422, detail="label must be APPROVE|REJECT")
    man_path = _manifest_path()
    if not man_path.is_file():
        raise HTTPException(status_code=409, detail="no screen manifest yet")
    try:
        man = json.loads(man_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=f"manifest unreadable: {exc}")
    key = _label_key(body.get("symbol"), body.get("pattern"), body.get("trigger_date"))
    item = (man.get("items") or {}).get(key)
    if item is None:
        raise HTTPException(status_code=422,
                            detail=f"candidate not in the latest manifest: {key}")
    if float(item.get("target_pct") or 0) < 8.0:
        raise HTTPException(status_code=422, detail="target below 8%")
    if _pattern_token(item.get("pattern")) == "P2" \
            and item.get("breakout_confirmed") is not True:
        raise HTTPException(status_code=422, detail="P2 without a confirmed breakout")
    ist = ZoneInfo("Asia/Kolkata")
    now = datetime.now(timezone.utc).astimezone(ist)
    try:
        screen_day = _date.fromisoformat(str(man.get("screen_date") or "")[:10])
    except ValueError:
        raise HTTPException(status_code=500, detail="manifest screen_date invalid")
    nxt = screen_day + _td(days=1)
    while nxt.weekday() >= 5:
        nxt += _td(days=1)
    if now >= _dt.combine(nxt, _time(9, 15), tzinfo=ist):
        raise HTTPException(status_code=409, detail="label window closed (next session opened)")
    con = _bhav_ro()
    try:
        latest = con.execute("SELECT MAX(date) FROM bhav_eq").fetchone()[0]
    finally:
        con.close()
    if str(man.get("screen_date"))[:10] != str(latest)[:10]:
        raise HTTPException(status_code=409,
                            detail="screen date is not the latest bhav date")
    entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "key": key, "symbol": str(item.get("symbol") or ""),
             "pattern": str(item.get("pattern") or ""),
             "trigger_date": str(item.get("trigger_date") or "")[:10],
             "screen_date": str(man.get("screen_date"))[:10],
             "manifest_sha": man.get("manifest_sha"), "label": label,
             "reason": str(body.get("reason") or "")[:200],
             "seed": str(body.get("seed") or "")[:40],
             "engine_version": str(body.get("engine_version") or "manual-journal-v2")[:40]}
    row = await run_in_threadpool(_append_label, entry)
    return {"ok": True, "label": row}


@app.get("/api/paper/manual/label/head")
async def paper_manual_label_head(user: dict = Depends(require_auth)):
    """Current head of the label hash chain (commit this before the cutoff)."""
    rows = await run_in_threadpool(_read_labels)
    return {"rows": len(rows),
            "head": str(rows[-1].get("entry_hash") or "") if rows else "0" * 64}


@app.post("/api/paper/manual/replay/state")
async def paper_manual_replay_state(body: Dict[str, Any] = Body(...),
                                    user: dict = Depends(require_auth)):
    """Server-computed replay table state at a cursor (positions + booked)."""
    import re as _re
    cursor = str(body.get("cursor_date") or "")[:10]
    if not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", cursor):
        raise HTTPException(status_code=422, detail="cursor_date=YYYY-MM-DD required")
    positions = body.get("positions") or []
    booked = body.get("booked") or {}
    client_calendar = [str(d)[:10] for d in (body.get("calendar") or [])]

    def work():
        stock = str(_WS / "codebase" / "modules" / "stock_analyser")
        if stock not in sys.path:
            sys.path.append(stock)
        from modules.stock_analyser.research.replay_engine import replay_actions, replay_view
        con = _bhav_ro()
        try:
            bars = {}
            for sym in {str(p.get("symbol") or "").upper() for p in positions}:
                bars[sym] = [
                    {"date": str(r[0])[:10], "open": r[1], "high": r[2],
                     "low": r[3], "close": r[4]}
                    for r in con.execute(
                        "SELECT date,open,high,low,close FROM bhav_eq"
                        " WHERE series='EQ' AND symbol=? ORDER BY date", (sym,))]
            calendar = client_calendar
            if not calendar:
                calendar = [r[0] for r in con.execute(
                    "SELECT DISTINCT date FROM bhav_eq WHERE series='EQ' ORDER BY date")]
        finally:
            con.close()
        view = replay_view(positions, booked, bars, cursor, calendar)
        view["actions"] = replay_actions(
            positions, booked, bars, cursor, calendar,
            replaced_for=body.get("replaced_for") or [],
            replace_retry=body.get("replace_retry") or {})
        return view
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/replay/export")
async def paper_manual_replay_export(body: Dict[str, Any] = Body(...),
                                     user: dict = Depends(require_auth)):
    """Build the replay export payload server-side and encode it (json|toon|hde)."""
    fmt = str(body.get("format") or "json").strip().lower()
    if fmt not in ("json", "toon", "hde"):
        raise HTTPException(status_code=422, detail="format must be json|toon|hde")
    try:
        from_session = int(body.get("from_session"))
        to_session = int(body.get("to_session"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="from_session/to_session required")
    if from_session < 1 or to_session < from_session:
        raise HTTPException(status_code=422, detail="need 1 <= from_session <= to_session")
    universe = str(body.get("universe") or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    calendar = [str(d)[:10] for d in (body.get("calendar") or [])]
    if not calendar:
        raise HTTPException(status_code=422, detail="calendar required")
    positions = body.get("positions") or []
    fwd_history = body.get("fwd_history") or {}
    try:
        x_pct = float(body.get("x_pct") or 5)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="x_pct must be a number")

    def work():
        stock = str(_WS / "codebase" / "modules" / "stock_analyser")
        if stock not in sys.path:
            sys.path.append(stock)
        from modules.stock_analyser.research.replay_engine import replay_export
        symbols = {str(p.get("symbol") or "").upper() for p in positions}
        symbols |= {str(i.get("symbol") or "").upper()
                    for items in fwd_history.values() for i in (items or [])}
        con = _bhav_ro()
        try:
            bars = {}
            for sym in symbols:
                bars[sym] = [
                    {"date": str(r[0])[:10], "open": r[1], "high": r[2], "low": r[3],
                     "close": r[4], "qty": r[5], "turnover": r[6], "delivery": r[7]}
                    for r in con.execute(
                        "SELECT date,open,high,low,close,qty,turnover_lacs,deliv_per"
                        " FROM bhav_eq WHERE series='EQ' AND symbol=? ORDER BY date", (sym,))]
        finally:
            con.close()
        payload = replay_export(
            positions, body.get("booked") or {}, bars, fwd_history, calendar,
            from_session, to_session, body.get("patterns") or [], universe,
            include_ohlcv=bool(body.get("include_ohlcv")), x_pct=x_pct)
        if fmt == "toon":
            import toon_format
            text = toon_format.dumps(payload)
        elif fmt == "hde":
            from agent_core.server.hde import encode
            text = encode(payload)
        else:
            text = json.dumps(payload, separators=(",", ":"))
        return {"ok": True, "format": fmt, "text": text,
                "n_trades": len(payload["trades"]), "window": payload["window"]}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/hde")
async def paper_manual_hde(body: Dict[str, Any] = Body(...),
                           user: dict = Depends(require_auth)):
    """Encode a JSON payload as HDE (schema-first tables) for the replay export."""
    def work():
        from agent_core.server.hde import encode
        return {"ok": True, "hde": encode(body.get("data") or {})}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/toon")
async def paper_manual_toon(body: Dict[str, Any] = Body(...),
                            user: dict = Depends(require_auth)):
    """Encode a JSON payload as TOON for the replay export (token-efficient)."""
    def work():
        import toon_format
        return {"ok": True, "toon": toon_format.dumps(body.get("data"))}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/forward-winners")
async def paper_manual_forward_winners(body: Dict[str, Any] = Body(...),
                                       user: dict = Depends(require_auth)):
    """LOOKAHEAD research list: candidates at cursor_date that reached x% in the next N sessions."""
    import re as _re
    cursor_date = str(body.get("cursor_date") or "")[:10]
    if not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", cursor_date):
        raise HTTPException(status_code=422, detail="cursor_date=YYYY-MM-DD required")
    try:
        x_pct = float(body.get("x_pct"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="x_pct must be a number")
    if not (0 < x_pct <= 100):
        raise HTTPException(status_code=422, detail="x_pct must be in (0, 100]")
    sessions = max(1, min(int(body.get("sessions") or 5), 30))
    universe = str(body.get("universe") or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    enabled = {_pattern_token(p) for p in (body.get("enabled_patterns") or [])}
    held = {str(s).upper() for s in (body.get("held") or [])}

    def work():
        n500 = _n500_symbols() if universe == "n500" else None
        jpath = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                                    str(_WS / "data" / "pattern_timeline.json")))
        hit = _timeline_lazy_query(jpath, cursor_date)
        if hit is None:
            hit = _timeline_query_db(_timeline_db_path(jpath), jpath, cursor_date)
        if hit is None:
            return {"items": [], "universe": universe, "x_pct": x_pct,
                    "sessions": sessions, "lookahead": True, "note": "no timeline for date"}
        pool = [e for e in hit["events"]
                if e.get("state") == "triggered"
                and _pattern_token(e.get("pattern")) in enabled
                and str(e.get("symbol") or "").upper() not in held
                and (n500 is None or str(e.get("symbol") or "").upper() in n500)]
        con = _bhav_ro()
        items = []
        try:
            for e in pool:
                sym = str(e.get("symbol") or "").upper()
                bars = con.execute(
                    "SELECT date,open,high FROM bhav_eq WHERE series='EQ' AND symbol=?"
                    " AND date>? ORDER BY date LIMIT ?", (sym, cursor_date, sessions)).fetchall()
                if not bars:
                    continue
                entry = float(bars[0][1] or 0)
                if entry <= 0:
                    continue
                peak = max(float(b[2] or 0) for b in bars)
                gain = (peak / entry - 1) * 100
                if gain >= x_pct:
                    items.append({"symbol": sym, "pattern": e.get("pattern"),
                                  "trigger_date": str(e.get("date"))[:10],
                                  "trigger_date": str(e.get("date"))[:10],
                                  "entry_date": str(bars[0][0])[:10], "entry": round(entry, 2),
                                  "peak": round(peak, 2), "gain_pct": round(gain, 2),
                                  "target_pct": e.get("target_pct")})
        finally:
            con.close()
        items.sort(key=lambda r: -r["gain_pct"])
        by_pattern: dict[str, list] = {}
        for it in items:
            by_pattern.setdefault(_pattern_token(it.get("pattern")), []).append(it)
        return {"items": items, "by_pattern": by_pattern,
                "universe": universe, "x_pct": x_pct,
                "sessions": sessions, "lookahead": True, "total": len(pool),
                "pool": {"merged": len(hit["events"]), "after_filters": len(pool)}}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/replay-window")
async def paper_manual_replay_window(body: Dict[str, Any] = Body(...),
                                     user: dict = Depends(require_auth)):
    """Replay a session window server-side with the selected patterns.

    Uses the recorded manual-strategy rules (timeline triggered + filter PASS +
    target >=8% + max 3 thirds + no_fill/corp_action guards) via
    scripts/dev/strategy_month_run.py --json-out. Reads the full timeline
    artifact, so it can differ from the lazy UI stream until that is regenerated.
    """
    try:
        start = int(body.get("start_session"))
        end = int(body.get("end_session"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="start_session/end_session required")
    if start < 1 or end < start:
        raise HTTPException(status_code=422, detail="need 1 <= start_session <= end_session")
    selected = {str(p).strip().upper() for p in (body.get("patterns") or []) if str(p).strip()}
    if not selected:
        raise HTTPException(status_code=422, detail="patterns must be non-empty")
    universe = str(body.get("universe") or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    try:
        seed = int(body.get("seed") or 20261222)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="seed must be an integer")

    def work():
        import subprocess
        import tempfile
        known = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9",
                 "P10", "P11", "P12", "P13"]
        exclude = ",".join(p for p in known if p not in selected)
        with tempfile.NamedTemporaryFile("r", suffix=".json", delete=False) as tf:
            tmp = tf.name
        cmd = [sys.executable, str(_WS / "scripts/dev/strategy_month_run.py"),
               "--start-session", str(start), "--duration", str(end - start + 1),
               "--universe", universe, "--exclude-patterns", exclude,
               "--seed", str(seed), "--no-record", "--no-trades-out",
               "--json-out", tmp, "--timeline-source", "lazy",
               "--bhav", str(_WS / "data/bhav_copy.db"),
               "--timeline-db", str(_WS / "data/pattern_timeline.db")]
        proc = subprocess.run(cmd, cwd=str(_WS), capture_output=True, text=True,
                              timeout=300)
        if proc.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"replay failed: {(proc.stderr or proc.stdout)[-400:]}")
        try:
            data = json.loads(Path(tmp).read_text(encoding="utf-8"))
        finally:
            Path(tmp).unlink(missing_ok=True)
        return {"ok": True, "start_session": start, "end_session": end,
                "patterns": sorted(selected), "universe": universe, "seed": seed,
                "window": data.get("window"), "strategy": data.get("strategy"),
                "positions": data.get("positions") or [],
                "skipped": data.get("skipped") or {},
                "capital": {k: data.get(k) for k in
                            ("capital_start", "capital_realized",
                             "capital_end_marked", "benchmark_capital_equal_weight")}}
    return await run_in_threadpool(work)


@app.get("/api/paper/manual/replay")
async def paper_manual_replay(user: dict = Depends(require_auth)):
    """Replay session (positions + entry rules) for the Manual tab stepper."""
    path = Path(os.environ.get("PIE_MANUAL_REPLAY_JSON",
                               str(_WS / "data" / "manual_replay.json")))
    if not path.is_file():
        return {"positions": [], "note": "no replay session — generate "
                "data/manual_replay.json from manual_screen candidates"}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise HTTPException(status_code=500,
                            detail=f"replay file unreadable: {e}")


_TIMELINE_CACHE = {"mtime": 0.0, "events": [], "max_to": ""}


def _timeline_db_path(json_path: Path) -> Path:
    return Path(os.environ.get("PIE_PATTERN_TIMELINE_DB", str(json_path.with_suffix(".db"))))


_TIMELINE_DROP_FIELDS = frozenset(
    ("filter_verdict", "filter_reasons", "filter_metrics", "filter_actual"))
RECENT_SESSIONS = 4  # rolling consideration window (mirrors the pattern boxes)


def _public_timeline_events(events: list[dict]) -> list[dict]:
    """Strip precomputed filter verdict payloads from frontend timeline events."""
    return [{k: v for k, v in event.items() if k not in _TIMELINE_DROP_FIELDS}
            for event in events]


_TIMELINE_LAZY_LOCK = threading.Lock()


def _timeline_lazy_query(json_path: Path, date: str):
    """Lazy chunked timeline (primary source); None disables or falls back."""
    if os.environ.get("PIE_TIMELINE_LAZY", "1") == "0":
        return None
    stock = str(_WS / "codebase" / "modules" / "stock_analyser")
    if stock not in sys.path:  # research/data are top-level packages under it
        sys.path.append(stock)
    try:
        from modules.stock_analyser.research.pattern_timeline_lazy import get_chunk_events
    except Exception:
        return None
    bhav = Path(os.environ.get("PIE_BHAV_DB", str(_WS / "data" / "bhav_copy.db")))
    chunks_db = Path(os.environ.get("PIE_TIMELINE_CHUNKS_DB",
                                   str(_WS / "data" / "pattern_timeline_chunks.db")))
    if not bhav.exists():
        return None
    try:
        with _TIMELINE_LAZY_LOCK:
            out = get_chunk_events(str(bhav), str(chunks_db), date)
    except Exception:  # compute error -> let DB/JSON/screener fallback serve
        return None
    if out is None:
        return None
    events, generated_to, chunk_start, chunk_end = out
    return {"date": date, "events": _public_timeline_events(events),
            "generated_to": generated_to, "lazy_chunk": [chunk_start, chunk_end]}


_TIMELINE_FULL_LOCK = threading.Lock()
_TIMELINE_FULL_JOB = {"running": False, "started_at": None, "finished_at": None,
                     "error": None, "result": None}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _timeline_full_status(json_path: Path, db_path: Path) -> dict:
    """Cheap status (no 117 MB JSON load): presence, mtimes, DB meta max_to."""
    with _TIMELINE_FULL_LOCK:
        job = dict(_TIMELINE_FULL_JOB)
    json_present, db_present = json_path.is_file(), db_path.is_file()
    stale = False
    if json_present and db_present:
        try:
            stale = db_path.stat().st_mtime < json_path.stat().st_mtime
        except OSError:
            stale = False
    generated_to = None
    if db_present:
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                row = con.execute("SELECT value FROM meta WHERE key='max_to'").fetchone()
                generated_to = row[0] if row else None
            finally:
                con.close()
        except (sqlite3.Error, OSError, ValueError):
            generated_to = None
    if generated_to is None and _TIMELINE_CACHE.get("mtime"):
        generated_to = _TIMELINE_CACHE.get("max_to") or None
    return {"lazy": True, "generating": job["running"],
            "started_at": job["started_at"], "finished_at": job["finished_at"],
            "error": job["error"], "result": job["result"],
            "full_json_present": json_present, "full_db_present": db_present,
            "full_stale": stale, "generated_to": generated_to}


def _run_full_generation(json_path: Path, db_path: Path) -> None:
    """Background full precompute -> temp siblings -> atomic replace."""
    error = result = None
    tmp_json = json_path.with_suffix(".full.json.tmp")
    tmp_db = db_path.with_suffix(".full.db.tmp")
    try:
        from modules.stock_analyser.research.pattern_timeline import main as tl_main
        json_path.parent.mkdir(parents=True, exist_ok=True)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        rc = tl_main(["--out", str(tmp_json), "--index-out", str(tmp_db),
                      "--symbols-file", "ALL"])
        os.replace(tmp_json, json_path)
        os.replace(tmp_db, db_path)
        _TIMELINE_CACHE["mtime"] = 0.0  # next JSON scan reloads
        result = {"returncode": rc}
    except Exception as e:  # noqa: BLE001 - recorded for the status endpoint
        error = str(e)[:500]
        for tmp in (tmp_json, tmp_db):
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
    finally:
        with _TIMELINE_FULL_LOCK:
            _TIMELINE_FULL_JOB.update(running=False, finished_at=_now_iso(),
                                      error=error, result=result)


def _timeline_query_db(db_path: Path, json_path: Path, date: str):
    """DB-accelerated window query; None when absent, stale vs JSON, or unreadable."""
    try:
        if not db_path.exists():
            return None
        if json_path.exists() and db_path.stat().st_mtime < json_path.stat().st_mtime:
            return None
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            row = con.execute("SELECT value FROM meta WHERE key='max_to'").fetchone()
            if row is None or date > row[0]:
                return None
            events = [json.loads(r[0]) for r in con.execute(
                "SELECT payload_json FROM events WHERE from_date<=? AND to_date>=? "
                "ORDER BY date,symbol,pattern,state", (date, date))]
            return {"date": date, "events": _public_timeline_events(events),
                    "generated_to": row[0]}
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError):
        return None


def _filter_analytics(trig: list[dict]) -> dict:
    total = len(trig)
    passed = sum(1 for e in trig if e.get("filter_verdict") == "PASS")
    by_pattern: Dict[str, dict] = {}
    reasons: Dict[str, int] = {}
    for event in trig:
        pattern = str(event.get("pattern") or "")
        bucket = by_pattern.setdefault(pattern, {"triggered": 0, "pass": 0, "reject": 0})
        bucket["triggered"] += 1
        if event.get("filter_verdict") == "PASS":
            bucket["pass"] += 1
        else:
            bucket["reject"] += 1
            for reason in event.get("filter_reasons") or []:
                reasons[str(reason)] = reasons.get(str(reason), 0) + 1
    for bucket in by_pattern.values():
        bucket["pass_rate"] = round(bucket["pass"] / bucket["triggered"], 4) if bucket["triggered"] else 0.0
    return {
        "total_triggered": total, "pass": passed, "reject": total - passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "by_pattern": dict(sorted(by_pattern.items())),
        "reasons": dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0]))),
        "note": "trigger-close basis; actual-entry verdicts differ (see D6 dump)",
    }


def _load_timeline(path: Path):
    mtime = path.stat().st_mtime
    if _TIMELINE_CACHE["mtime"] != mtime:
        events = json.loads(path.read_text(encoding="utf-8"))
        _TIMELINE_CACHE.update(
            mtime=mtime, events=events,
            max_to=max((e.get("to_date", "") for e in events), default=""))
    return _TIMELINE_CACHE["events"], _TIMELINE_CACHE["max_to"]


@app.get("/api/paper/manual/timeline")
async def paper_manual_timeline(date: str = "", source: str = "lazy",
                                universe: str = "all",
                                user: dict = Depends(require_auth)):
    """Pattern events visible at `date` (triggered ≤3 sessions + forming).

    source=lazy (default): on-the-fly 60-session chunks cached on disk, then
    the precomputed DB/JSON, then an on-demand screener run for dates beyond
    the precomputed range. source=full: precomputed DB/JSON only (no lazy, no
    screener); an empty ``full_missing`` payload tells the UI to generate.
    """
    import re as _re
    if not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", date or ""):
        raise HTTPException(status_code=422, detail="date=YYYY-MM-DD required")
    if source not in ("lazy", "full"):
        raise HTTPException(status_code=422, detail="source must be lazy|full")
    universe = str(universe or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    path = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                               str(_WS / "data" / "pattern_timeline.json")))

    def _work():
        if source == "full":
            hit_db = _timeline_query_db(_timeline_db_path(path), path, date)
            if hit_db is not None:
                return hit_db
            if path.is_file():
                events, max_to = _load_timeline(path)
                if date <= max_to:
                    hit = [e for e in events
                           if e.get("from_date", "") <= date <= e.get("to_date", "")]
                    return {"date": date, "events": _public_timeline_events(hit),
                            "generated_to": max_to}
            status = _timeline_full_status(path, _timeline_db_path(path))
            return {"date": date, "events": [], "full_missing": True,
                    "generating": status["generating"],
                    "generated_to": status["generated_to"] or ""}
        hit_lazy = _timeline_lazy_query(path, date)
        if hit_lazy is not None:
            return hit_lazy
        hit_db = _timeline_query_db(_timeline_db_path(path), path, date)
        if hit_db is not None:
            return hit_db
        if path.is_file():
            events, max_to = _load_timeline(path)
            if date <= max_to:
                hit = [e for e in events
                       if e.get("from_date", "") <= date <= e.get("to_date", "")]
                return {"date": date, "events": _public_timeline_events(hit),
                        "generated_to": max_to}
        # On-demand fallback: dates beyond precomputed range.
        if not _SCREEN_LOCK.acquire(blocking=False):
            return {"date": date, "events": [], "note": "screen already running"}
        try:
            import tempfile
            n200 = set()
            lst = _WS / "data" / "nifty200_review.txt"
            if lst.is_file():
                n200 = {ln.strip() for ln in lst.read_text().splitlines()
                        if ln.strip() and not ln.startswith("#")}
            with tempfile.NamedTemporaryFile(
                    "r", suffix=".json", delete=False) as tf:
                tmp_json = tf.name
            env = {**os.environ,
                   "PYTHONPATH": str(_WS / "codebase/modules/stock_analyser")}
            cmd = [sys.executable, "-m", "research.manual_screen",
                   "--db", str(_WS / "data/bhav_copy.db"),
                   "--asof", date, "--universe", "all",
                   "--json-out", tmp_json]
            proc = subprocess.run(
                cmd, cwd=str(_WS / "codebase/modules/stock_analyser"),
                env=env, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0:
                raise HTTPException(
                    status_code=500,
                    detail=f"on-demand screen failed: {(proc.stderr or proc.stdout)[-300:]}")
            items = json.loads(Path(tmp_json).read_text(encoding="utf-8"))
            Path(tmp_json).unlink(missing_ok=True)
            events = []
            for it in items:
                if n200 and it.get("symbol") not in n200:
                    continue
                pat = str(it.get("pattern", ""))
                events.append({
                    "symbol": it.get("symbol"), "pattern": pat,
                    "state": "forming" if it.get("breakout_confirmed") is False else "triggered",
                    "date": it.get("trigger_date"),
                    "from_date": it.get("trigger_date"), "to_date": date,
                    "close": it.get("close"), "level": it.get("level"),
                    "invalidation": it.get("invalidation"),
                    "target": it.get("target"), "target_pct": it.get("target_pct"),
                    "breakout_confirmed": it.get("breakout_confirmed"),
                    "quality_score": it.get("quality_score"),
                    "rs_pct20": it.get("rs_pct20"), "weekly_pass": it.get("weekly_pass")})
            return {"date": date, "events": events, "on_demand": True}
        finally:
            _SCREEN_LOCK.release()

    def work():
        res = _work()
        if universe == "n500" and isinstance(res, dict) and res.get("events"):
            n500 = _n500_symbols()
            res["events"] = [e for e in res["events"]
                             if str(e.get("symbol") or "").upper() in n500]
        res["universe"] = universe
        return res

    return await run_in_threadpool(work)


@app.get("/api/paper/manual/timeline/status")
async def paper_manual_timeline_status(user: dict = Depends(require_auth)):
    """Full-timeline availability / background job status (cheap, no JSON load)."""
    path = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                               str(_WS / "data" / "pattern_timeline.json")))
    return await run_in_threadpool(
        lambda: _timeline_full_status(path, _timeline_db_path(path)))


@app.post("/api/paper/manual/timeline/generate-full")
async def paper_manual_timeline_generate_full(user: dict = Depends(require_auth)):
    """Start (or report) the background full-timeline precompute."""
    path = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                               str(_WS / "data" / "pattern_timeline.json")))
    db_path = _timeline_db_path(path)
    with _TIMELINE_FULL_LOCK:  # set running BEFORE returning (double-start guard)
        already = _TIMELINE_FULL_JOB["running"]
        if not already:
            _TIMELINE_FULL_JOB.update(running=True, started_at=_now_iso(),
                                      finished_at=None, error=None, result=None)
    if already:
        return {"started": False, "already_running": True,
                **_timeline_full_status(path, db_path)}
    threading.Thread(target=_run_full_generation, args=(path, db_path),
                     daemon=True).start()
    return {"started": True, **_timeline_full_status(path, db_path)}


@app.get("/api/paper/manual/filter-analytics")
async def paper_manual_filter_analytics(user: dict = Depends(require_auth)):
    """Filter v1/v2 census over precomputed timeline (DB-accelerated when present)."""
    path = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                               str(_WS / "data" / "pattern_timeline.json")))

    def work():
        db_path = _timeline_db_path(path)
        try:
            if db_path.exists() and (not path.exists()
                                     or db_path.stat().st_mtime >= path.stat().st_mtime):
                con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                try:
                    max_to = (con.execute(
                        "SELECT value FROM meta WHERE key='max_to'").fetchone() or [""])[0]
                    rows = con.execute("SELECT pattern, verdict, reasons_json FROM events "
                                       "WHERE state='triggered'").fetchall()
                finally:
                    con.close()
                trig = [{"pattern": r[0], "filter_verdict": r[1],
                         "filter_reasons": json.loads(r[2] or "[]")} for r in rows]
                return {"generated_to": max_to, **_filter_analytics(trig)}
        except (sqlite3.Error, OSError, ValueError):
            pass
        events, max_to = _load_timeline(path)
        trig = [e for e in events if e.get("state") == "triggered"]
        return {"generated_to": max_to, **_filter_analytics(trig)}

    return await run_in_threadpool(work)


@app.post("/api/paper/manual/journal")
async def paper_manual_journal(body: Dict[str, Any] = Body(...),
                               user: dict = Depends(require_auth)):
    """Append one manual-trading journal row (take/reject decision)."""
    sym = str(body.get("symbol") or "").strip().upper()
    pattern = str(body.get("pattern") or "").strip()
    decision = str(body.get("decision") or "").strip().lower()
    if not sym or pattern not in ("P1", "P2", "P3", "P4", "P5") \
            or decision not in ("take", "reject"):
        raise HTTPException(status_code=422,
                            detail="symbol, pattern P1-P5, decision take/reject required")
    def _num(k):
        try:
            return float(body.get(k))
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail=f"{k} must be a number")
    row = {f: "" for f in _JOURNAL_FIELDS}
    run_id = str(body.get("run_id") or "")[:40]
    thesis = str(body.get("thesis") or "")[:500]
    if run_id:
        thesis = f"{thesis} [run:{run_id}]"
    row.update(recorded_at=datetime.now(timezone.utc).isoformat(),
               symbol=sym, pattern=pattern, decision=decision,
               entry=_num("entry"), invalidation=_num("invalidation"),
               target=_num("target"), size_shares=_num("size_shares"),
               risk_inr=_num("risk_inr"),
               thesis=thesis,
               event_note=str(body.get("event_note") or "")[:200],
               screen_date=str(body.get("screen_date") or "")[:10],
               label=str(body.get("label") or "")[:40],
               reason=str(body.get("reason") or "")[:200],
               seed=str(body.get("seed") or "")[:40],
               engine_version=str(body.get("engine_version") or "manual-journal-v2")[:40])
    # Labels are a blind audit trail: only POST /manual/label writes them to
    # manual_labels.jsonl; the journal never accepts one.
    if row["label"]:
        raise HTTPException(status_code=422,
                            detail="labels go to /api/paper/manual/label")
    # DS03: enforce the ≤1%-of-base risk rule server-side (base ₹50,000
    # mirrors capital.yaml; 5% tolerance for rounding). Reject rows exempt.
    if decision == "take" and row["entry"] > row["invalidation"] > 0:
        risk_calc = row["size_shares"] * (row["entry"] - row["invalidation"])
        if risk_calc > 50000 * 0.01 * 1.05:
            raise HTTPException(
                status_code=422,
                detail=f"risk ₹{risk_calc:,.0f} exceeds 1% of ₹50,000 base "
                       f"(₹525 tolerance) — reduce size or widen invalidation")
    def work():
        with _JOURNAL_LOCK:
            fields = list(_JOURNAL_FIELDS)
            rows = []
            if _MANUAL_JOURNAL.exists():
                with _MANUAL_JOURNAL.open(newline="", encoding="utf-8") as fh:
                    reader = csv.DictReader(fh)
                    old_fields = list(reader.fieldnames or [])
                    rows = list(reader)
                # header migration: union old+new fields, rewrite whole file
                fields = old_fields + [f for f in fields if f not in old_fields]
            key = (row["symbol"], row["pattern"], row["decision"], str(row["entry"]),
                   str(row["invalidation"]), str(row["target"]), row["thesis"])
            for existing in rows:
                ekey = (existing.get("symbol"), existing.get("pattern"), existing.get("decision"),
                        str(existing.get("entry")), str(existing.get("invalidation")),
                        str(existing.get("target")), existing.get("thesis"))
                if ekey == key:
                    return {"ok": True, "deduped": True, "rows": len(rows),
                            "path": "data/manual_journal.csv", "row": existing,
                            "recorded_at": existing.get("recorded_at")}
            rows.append(row)
            tmp = _MANUAL_JOURNAL.with_suffix(".csv.tmp")
            with tmp.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=fields)
                w.writeheader(); w.writerows(rows)
            tmp.replace(_MANUAL_JOURNAL)
            n = len(rows)
        return {"ok": True, "path": "data/manual_journal.csv", "rows": n,
                "recorded_at": row["recorded_at"], "row": row}
    return await run_in_threadpool(work)


_SCREEN_LOCK = threading.Lock()


@app.get("/api/paper/manual/journal")
async def paper_manual_journal_list(user: dict = Depends(require_auth)):
    """All manual journal rows (take/reject + exits when recorded)."""
    if not _MANUAL_JOURNAL.is_file():
        return {"rows": []}
    def work():
        with _MANUAL_JOURNAL.open(newline="", encoding="utf-8") as fh:
            return {"rows": list(csv.DictReader(fh))}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/filter-dump")
async def paper_manual_filter_dump(body: Dict[str, Any] = Body(...),
                                   user: dict = Depends(require_auth)):
    """Append one D6 filter verdict row to the markdown dump (inspectable)."""
    sym = str(body.get("symbol") or "").strip().upper()
    verdict = str(body.get("verdict") or "").strip().upper()
    if not sym or verdict not in ("PASS", "REJECT"):
        raise HTTPException(status_code=422, detail="symbol and verdict PASS|REJECT required")

    def _num(key):
        try:
            return float(body.get(key))
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail=f"{key} must be a number")

    row = {field: "" for field in _FILTER_DUMP_FIELDS}
    run_id = str(body.get("run_id") or "")[:40]
    row.update(
        recorded_at=datetime.now(timezone.utc).isoformat(),
        cursor_date=str(body.get("cursor_date") or "")[:10],
        symbol=sym, pattern=str(body.get("pattern") or "")[:4], verdict=verdict,
        reasons=";".join(str(r) for r in (body.get("reasons") or []))[:500],
        entry=_num("entry"), invalidation=_num("invalidation"), target=_num("target"),
        slot_replaces=((run_id + " ") if run_id else "") + str(body.get("slot_replaces") or "")[:120])
    rows = await run_in_threadpool(_filter_dump_append, row)
    return {"ok": True, "rows": rows, "path": "data/filter_verdicts_dump.md"}


@app.post("/api/paper/manual/filter-dump/batch")
async def paper_manual_filter_dump_batch(body: Dict[str, Any] = Body(...),
                                        user: dict = Depends(require_auth)):
    """Append a whole D6 scan's verdicts (one POST per exit-scan step)."""
    items = body.get("verdicts") if isinstance(body, dict) else None
    if not isinstance(items, list) or not items or len(items) > 500:
        raise HTTPException(status_code=422, detail="verdicts: non-empty list (max 500) required")

    def _num_for(it, key):
        try:
            return float(it.get(key))
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail=f"{key} must be a number")

    rows_in = []
    for it in items:
        if not isinstance(it, dict):
            continue
        sym = str(it.get("symbol") or "").strip().upper()
        verdict = str(it.get("verdict") or "").strip().upper()
        if not sym or verdict not in ("PASS", "REJECT"):
            continue
        run_id = str(it.get("run_id") or "")[:40]
        rows_in.append({field: "" for field in _FILTER_DUMP_FIELDS} | {
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "cursor_date": str(it.get("cursor_date") or "")[:10], "symbol": sym,
            "pattern": str(it.get("pattern") or "")[:4], "verdict": verdict,
            "reasons": ";".join(str(r) for r in (it.get("reasons") or []))[:500],
            "entry": _num_for(it, "entry"), "invalidation": _num_for(it, "invalidation"),
            "target": _num_for(it, "target"),
            "slot_replaces": ((run_id + " ") if run_id else "") + str(it.get("slot_replaces") or "")[:120]})
    if not rows_in:
        raise HTTPException(status_code=422, detail="no valid verdict rows")

    def work():
        n = 0
        for row in rows_in:
            n = _filter_dump_append(row)
        return {"ok": True, "appended_or_deduped": len(rows_in), "rows": n,
                "path": "data/filter_verdicts_dump.md"}

    return await run_in_threadpool(work)


@app.post("/api/paper/manual/filter-dump/clear")
async def paper_manual_filter_dump_clear(user: dict = Depends(require_auth)):
    """Remove the markdown dump (recreated with its header on the next verdict)."""
    await run_in_threadpool(_filter_dump_clear)
    return {"ok": True, "path": "data/filter_verdicts_dump.md"}


@app.get("/api/paper/manual/filter-dump/file")
async def paper_manual_filter_dump_file(user: dict = Depends(require_auth)):
    """Download the markdown dump for inspection."""
    path = _filter_dump_path()
    if not path.is_file():
        raise HTTPException(status_code=404, detail="no filter dump yet")
    text = path.read_text(encoding="utf-8", errors="replace")
    return PlainTextResponse(
        text, media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=filter_verdicts_dump.md"})


@app.post("/api/paper/manual/journal/close")
async def paper_manual_journal_close(body: Dict[str, Any] = Body(...),
                                     user: dict = Depends(require_auth)):
    """Record exit on a journal row (matched by recorded_at + symbol)."""
    rec_at = str(body.get("recorded_at") or "")
    sym = str(body.get("symbol") or "").strip().upper()
    try:
        exit_price = float(body.get("exit_price"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="exit_price must be a number")
    exit_date = str(body.get("exit_date") or "")[:10]
    exit_reason = str(body.get("exit_reason") or "manual")[:60]
    if not rec_at or not sym or not exit_date:
        raise HTTPException(status_code=422,
                            detail="recorded_at, symbol, exit_date required")
    def work():
        with _JOURNAL_LOCK:
            if not _MANUAL_JOURNAL.is_file():
                raise HTTPException(status_code=404, detail="journal empty")
            with _MANUAL_JOURNAL.open(newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                fields = list(reader.fieldnames or [])
                rows = list(reader)
            for col in ("exit_date", "exit_price", "exit_reason"):
                if col not in fields:
                    fields.append(col)
            hit = None
            for r in rows:
                if r.get("recorded_at") == rec_at and \
                        (r.get("symbol") or "").upper() == sym:
                    r.update(exit_date=exit_date, exit_price=exit_price,
                             exit_reason=exit_reason)
                    hit = r
                    break
            if hit is None:
                raise HTTPException(status_code=404, detail="journal row not found")
            tmp = _MANUAL_JOURNAL.with_suffix(".csv.tmp")
            with tmp.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=fields)
                w.writeheader(); w.writerows(rows)
            tmp.replace(_MANUAL_JOURNAL)
            return {"ok": True, "row": hit, "rows": len(rows)}
    return await run_in_threadpool(work)


@app.post("/api/paper/manual/screen")
async def paper_manual_screen(body: Dict[str, Any] = Body(...),
                              user: dict = Depends(require_auth)):
    """Run manual screener server-side (single-flight), refresh candidates JSON."""
    import re as _re
    asof = str((body or {}).get("asof") or "").strip()
    universe = str((body or {}).get("universe") or "n500").strip()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
    if asof and not _re.fullmatch(r"\d{4}-\d{2}-\d{2}", asof):
        raise HTTPException(status_code=422, detail="asof must be YYYY-MM-DD")
    if not _SCREEN_LOCK.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="screen already running")
    def work():
        try:
            env = {**os.environ,
                   "PYTHONPATH": str(_WS / "codebase/modules/stock_analyser")}
            cmd = [sys.executable, "-m", "research.manual_screen",
                   "--db", str(_WS / "data/bhav_copy.db"),
                   "--universe", universe,
                   "--json-out", str(_MANUAL_CANDIDATES)]
            if asof:
                cmd += ["--asof", asof]
            proc = subprocess.run(cmd, cwd=str(_WS / "codebase/modules/stock_analyser"),
                                  env=env, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0:
                raise HTTPException(status_code=500,
                                    detail=f"screener failed: {(proc.stderr or proc.stdout)[-400:]}")
            summary = None
            for line in reversed(proc.stdout.splitlines()):
                line = line.strip()
                if line.startswith('{"asof"'):
                    try:
                        summary = json.loads(line)
                    except Exception:
                        pass
                    break
            items = []
            if _MANUAL_CANDIDATES.is_file():
                items = json.loads(_MANUAL_CANDIDATES.read_text(encoding="utf-8"))
            manifest = _write_screen_manifest(
                items, str((summary or {}).get("asof") or asof or ""), universe) if items else None
            return {"ok": True, "summary": summary,
                    "items": _blind_items(items), "manifest": manifest}
        finally:
            _SCREEN_LOCK.release()
    return await run_in_threadpool(work)


@app.get("/api/paper/datasets/bhav/oi")
async def paper_bhav_oi(date: Optional[str] = None,
                        user: dict = Depends(require_auth)):
    """Participant-wise F&O open interest for a date (defaults to latest)."""
    def work():
        con = _bhav_ro()
        try:
            day = date or con.execute("SELECT MAX(date) FROM part_oi").fetchone()[0]
            rows = con.execute(
                "SELECT client,field,value FROM part_oi WHERE date=?"
                " ORDER BY client,field LIMIT 200", (day,)).fetchall()
            return {"date": day,
                    "rows": [{"client": r[0], "field": r[1], "value": r[2]} for r in rows]}
        finally:
            con.close()

    return await run_in_threadpool(work)
