"""Paper-league API for the browser sidepanel.

Thin wrapper over ``modules.stock_analyser.paper.cli``: its commands already
return plain dicts, so no finance logic is duplicated here. Read endpoints are
open; mutating endpoints need a human JWT (or dev skip-auth), like economy.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Body, Depends, HTTPException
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
                " ORDER BY symbol LIMIT ?", (f"{q.strip().upper()}%", min(200, max(1, limit))))]}
        finally:
            con.close()

    return await run_in_threadpool(work)


@app.get("/api/paper/datasets/bhav/series")
async def paper_bhav_series(symbol: str, days: int = 60,
                            user: dict = Depends(require_auth)):
    """Most recent daily OHLCV + delivery rows for one symbol (max 250)."""
    sym = symbol.strip().upper()
    if not sym:
        raise HTTPException(status_code=400, detail="symbol is required")

    def work():
        con = _bhav_ro()
        try:
            rows = con.execute(
                "SELECT date,open,high,low,close,qty,deliv_per,turnover_lacs FROM bhav_eq"
                " WHERE series='EQ' AND symbol=? ORDER BY date DESC LIMIT ?",
                (sym, min(250, max(1, days)))).fetchall()
            return {"symbol": sym,
                    "rows": [dict(zip(_BHAV_COLS, r)) for r in reversed(rows)]}
        finally:
            con.close()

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
