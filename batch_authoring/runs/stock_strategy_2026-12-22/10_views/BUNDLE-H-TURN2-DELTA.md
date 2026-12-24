# H turn 2 delta attachments — stock strategy

COMMON_INSTRUCTION, the turn-1 context pack and H_OUTPUT.md are already in this chat. QUESTION2.md is pasted in the chat input.

## Source: `scripts/dev/fetch_daily_deals.py` (sha256:05f2c2f2e360, 231 lines)

<!-- BEGIN scripts/dev/fetch_daily_deals.py -->
#!/usr/bin/env python3
"""Forward accumulator for NSE bulk/block deal snapshots (stdlib fetch).

    python scripts/dev/fetch_daily_deals.py [--out-dir data/raw_nse_events] [--force] [--dry-run]
    python scripts/dev/fetch_daily_deals.py --preregister

The historical archives are unreachable (verified 2026-12-20), but the two
nsearchives CSVs return the current trading day. Each run archives the raw
bytes under the CONTENT date ({bulk,block}_YYYYMMDD.csv), keeps an ingest
ledger, and prints a directional summary via research.event_prep.net_bulk_deals.
No DB writes: raw CSV archive + JSON ledger only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase" / "modules" / "stock_analyser"))

URLS = {
    "bulk": "https://nsearchives.nseindia.com/content/equities/bulk.csv",
    "block": "https://nsearchives.nseindia.com/content/equities/block.csv",
}
UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Accept": "*/*",
}
DEFAULT_OUT = ROOT / "data" / "raw_nse_events"
LEDGER_NAME = "ingest.json"
PREREG_PATH = ROOT / "codebase/modules/stock_analyser/research/bulk_trial_prereg.json"


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def expected_session(today: date | None = None) -> str:
    d = today or date.today()
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.isoformat()


def _read_csv(text: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(text)))


def snapshot_date(text: str) -> str | None:
    """ISO date from the first data row's Date column (DD-MMM-YYYY)."""
    for row in _read_csv(text):
        raw = (row.get("Date") or "").strip()
        if not raw:
            continue
        try:
            return datetime.strptime(raw, "%d-%b-%Y").date().isoformat()
        except ValueError:
            return None
    return None


def parse_deals(text: str) -> list[dict]:
    """Map NSE deal columns to the event_prep schema."""
    out = []
    for row in _read_csv(text):
        try:
            out.append({
                "symbol": str(row.get("Symbol") or "").strip(),
                "date": str(row.get("Date") or "").strip(),
                "client": str(row.get("Client Name") or "").strip(),
                "side": str(row.get("Buy/Sell") or "").strip(),
                "qty": float(str(row.get("Quantity Traded") or "0").replace(",", "")),
            })
        except ValueError:
            continue
    return [r for r in out if r["symbol"] and r["client"] and r["side"]]


def _directional(rows: list[dict]) -> tuple[int, int]:
    if not rows:
        return 0, 0
    import pandas as pd
    from research.event_prep import net_bulk_deals

    df = pd.DataFrame(rows)[["symbol", "date", "client", "side", "qty"]]
    events = net_bulk_deals(df)
    return int((events["side"] > 0).sum()), int((events["side"] < 0).sum())


def _read_ledger(out: Path) -> dict:
    try:
        return json.loads((out / LEDGER_NAME).read_text())
    except (OSError, ValueError):
        return {}


def _summarize(out: Path, day: str, ledger: dict) -> dict:
    rows = []
    counts = {}
    for kind in URLS:
        path = out / f"{kind}_{day.replace('-', '')}.csv"
        if path.exists():
            parsed = parse_deals(path.read_text(errors="replace"))
            counts[kind] = len(parsed)
            rows.extend(parsed)
        else:
            counts[kind] = int(ledger.get(day, {}).get(kind, {}).get("rows", 0))
    buys, sells = _directional(rows)
    return {"ok": True, "date": day, "bulk_rows": counts.get("bulk", 0),
            "block_rows": counts.get("block", 0), "net_buy_clients": buys,
            "net_sell_clients": sells, "archived": [], "skipped": sorted(URLS),
            "mismatch": False}


def archive_day(out_dir: str | Path = DEFAULT_OUT, force: bool = False, dry: bool = False,
                fetcher=None, today: date | None = None) -> dict:
    out = Path(out_dir)
    fetcher = fetcher or fetch
    ledger = _read_ledger(out)
    session = expected_session(today)
    cached = ledger.get(session, {})
    if not force and not dry and all(cached.get(k, {}).get("rows", 0) > 0 for k in URLS):
        summary = _summarize(out, session, ledger)
        summary["skipped"] = sorted(URLS)
        return summary

    summary = {"ok": True, "date": None, "bulk_rows": 0, "block_rows": 0,
               "net_buy_clients": 0, "net_sell_clients": 0,
               "archived": [], "skipped": [], "mismatch": False, "errors": []}
    dates, all_rows = {}, []
    for kind, url in URLS.items():
        try:
            raw = fetcher(url)
            text = raw.decode("utf-8", "replace")
            day = snapshot_date(text)
            rows = parse_deals(text)
            if not day:
                if rows:  # deals present but no parseable Date: a real format error
                    raise ValueError("no Date column in snapshot")
                # Empty/header-only/NO-RECORDS feed = a valid zero-deal day. It has
                # no date of its own: use the sibling feed's content date, else the
                # expected session, and archive the empty snapshot for the record.
                day = dates.get("bulk") or dates.get("block") or session
        except Exception as exc:  # noqa: BLE001 - report, never write a partial entry
            summary["ok"] = False
            summary["errors"].append(f"{kind}: {type(exc).__name__}: {exc}")
            continue
        dates[kind] = day
        summary[f"{kind}_rows"] = len(rows)
        all_rows.extend(rows)
        entry = ledger.setdefault(day, {})
        if entry.get(kind, {}).get("rows", 0) > 0 and not force:
            summary["skipped"].append(kind)
            continue
        if dry:
            summary["archived"].append(kind)
            continue
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{kind}_{day.replace('-', '')}.csv").write_bytes(raw)
        entry[kind] = {"rows": len(rows), "fetched_at": datetime.now().isoformat(timespec="seconds")}
        (out / LEDGER_NAME).write_text(json.dumps(ledger, indent=1, sort_keys=True))
        summary["archived"].append(kind)

    summary["date"] = max(dates.values()) if dates else None
    summary["mismatch"] = len(set(dates.values())) > 1
    summary["net_buy_clients"], summary["net_sell_clients"] = _directional(all_rows)
    summary["skipped"].sort()
    return summary


def prereg_doc(registered_at: str) -> dict:
    return {
        "hypothesis": "Net directional bulk/block BUY clients (net_bulk_deals min_directional=0.5) earn positive excess vs placebo over 40 sessions, entry next session after deal date, exit h40 close, costs 46bps round-trip (itemised book_cost in study).",
        "universe": "symbols present in bhav_copy.db panel at event time (all-EQ); report N500-restricted variant secondary",
        "entry_lag_sessions": 1,
        "horizons_primary": 40,
        "horizons_secondary": [5, 20, 60],
        "placebo": "existing events.event_study placebo_k=5 same-symbol random dates, monthly t-test",
        "pass_rule": {
            "min_events": 300, "min_excess_vs_placebo_bps_h40": 150,
            "min_monthly_t": 3.0, "min_positive_years_frac": 0.7,
            "robust_ex_top5pct": True,
            "robust_ex_mar_jun_2020": "n/a forward-only sample (accumulation starts 2026-12-22)",
        },
        "accumulation_start": "2026-12-22",
        "source_urls": [URLS["bulk"], URLS["block"]],
        "registered_at": registered_at,
    }


def write_or_verify_prereg(path: Path = PREREG_PATH, today: date | None = None) -> dict:
    stamp = (today or date.today()).isoformat()
    if path.exists():
        old = json.loads(path.read_text())
        stamp = old.get("registered_at", stamp)
        doc = prereg_doc(stamp)
        if doc != old:
            raise SystemExit("bulk trial preregistration exists with different content — refusing overwrite")
        return {"ok": True, "path": str(path), "note": "already registered (unchanged)"}
    doc = prereg_doc(stamp)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2))
    return {"ok": True, "path": str(path), "registered_at": stamp}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Archive daily NSE bulk/block deal snapshots (no DB writes).")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--preregister", action="store_true")
    args = parser.parse_args(argv)
    if args.preregister:
        print(json.dumps(write_or_verify_prereg(), indent=2))
        return 0
    summary = archive_day(args.out_dir, force=args.force, dry=args.dry_run)
    print(json.dumps(summary))
    return 0 if summary["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())

<!-- END scripts/dev/fetch_daily_deals.py -->

## Source: `codebase/agent_core/server/paper_routes.py` (sha256:22d87dcfc51a, 1231 lines)

<!-- BEGIN codebase/agent_core/server/paper_routes.py -->
"""Paper-league API for the browser sidepanel.

Thin wrapper over ``modules.stock_analyser.paper.cli``: its commands already
return plain dicts, so no finance logic is duplicated here. Read endpoints are
open; mutating endpoints need a human JWT (or dev skip-auth), like economy.
"""
from __future__ import annotations

import csv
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
    enabled = {str(p)[:2].upper() for p in (body.get("enabled_patterns") or [])}
    held = {str(s).upper() for s in (body.get("held") or [])}
    run_id = str(body.get("run_id") or "")[:40]
    slot_replaces = str(body.get("slot_replaces") or "")[:120]
    universe = str(body.get("universe") or "all").strip().lower()
    if universe not in ("n500", "all"):
        raise HTTPException(status_code=422, detail="universe must be n500|all")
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
        hit = _timeline_lazy_query(
            Path(os.environ.get("PIE_PATTERN_TIMELINE",
                                str(_WS / "data" / "pattern_timeline.json"))), cursor_date)
        if hit is None:
            jpath = Path(os.environ.get("PIE_PATTERN_TIMELINE",
                                        str(_WS / "data" / "pattern_timeline.json")))
            hit = _timeline_query_db(_timeline_db_path(jpath), jpath, cursor_date)
        if hit is None:
            return {"found": False, "funnel": {"total": 0, "band_fail": 0, "evaluated": 0,
                                                "rejected": 0, "reasons": {}, "pass_floor": None}}
        pool = [e for e in hit["events"]
                if e.get("state") == "triggered"
                and str(e.get("pattern") or "")[:2].upper() in enabled
                and str(e.get("symbol") or "").upper() not in held
                and (n500 is None or str(e.get("symbol") or "").upper() in n500)]
        pool.sort(key=lambda e: -(float(e.get("quality_score") or 0)))
        con = _bhav_ro()
        funnel = {"total": len(pool), "band_fail": 0, "evaluated": 0, "rejected": 0,
                  "reasons": {}, "pass_floor": None, "universe": universe}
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
                    fv = _ev(frame, cand, asof=cursor_date, entry_price=entry, gates="v3")
                    if fv["verdict"] != "PASS":
                        if floor == 8:
                            funnel["rejected"] += 1
                            for reason in fv["reasons"] or ["insufficient-bars"]:
                                funnel["reasons"][reason] = funnel["reasons"].get(reason, 0) + 1
                            verdict_rows.append({
                                "cursor_date": cursor_date, "symbol": sym,
                                "pattern": str(e.get("pattern") or "")[:2], "verdict": "REJECT",
                                "reasons": fv["reasons"] or ["insufficient-bars"],
                                "entry": entry, "invalidation": inv, "target": tgt,
                                "slot_replaces": slot_replaces, "run_id": run_id})
                        continue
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
                    winner = {"found": True, "floor": floor, "rank": rank, "symbol": sym,
                              "pattern": e.get("pattern"), "entry": entry,
                              "entry_date": str(ndate)[:10], "invalidation": inv,
                              "target": tgt, "target_pct": e.get("target_pct"),
                              "quality_score": e.get("quality_score"), "qty": qty,
                              "risk_inr": round(qty * (entry - inv))}
                    funnel["pass_floor"] = floor
                    verdict_rows.append({
                        "cursor_date": cursor_date, "symbol": sym,
                        "pattern": str(e.get("pattern") or "")[:2], "verdict": "PASS",
                        "reasons": [], "entry": entry, "invalidation": inv, "target": tgt,
                        "slot_replaces": slot_replaces, "run_id": run_id})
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
    return {"items": items if isinstance(items, list) else [],
            "source": str(path)}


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
                    "state": "triggered", "date": it.get("trigger_date"),
                    "from_date": it.get("trigger_date"), "to_date": date,
                    "close": it.get("close"), "invalidation": it.get("invalidation"),
                    "target": it.get("target"), "target_pct": it.get("target_pct"),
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
    # O7 (2026-12-22): auto-replace rows (run_id) are machine actions; they may
    # never carry a human label, so a label can only come from the manual form.
    if run_id and row["label"]:
        raise HTTPException(status_code=422,
                            detail="auto-replace rows cannot carry a human label")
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
            return {"ok": True, "summary": summary, "items": items}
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

<!-- END codebase/agent_core/server/paper_routes.py -->

## Source: `codebase/modules/stock_analyser/research/pattern_timeline.py` (sha256:9b74388beafb, 557 lines)

<!-- BEGIN codebase/modules/stock_analyser/research/pattern_timeline.py -->
"""Pattern timeline: per-symbol episode scan emitting forming/triggered events.

Reuses threshold constants from ``research.manual_screen`` (P1 base/volume,
P2 flag, P3 low tolerance, P4 support, P5 gap). Where the screener detectors
are asof-shaped, episodes are re-scanned locally with IDENTICAL thresholds:
no deviations are intended. Reused logic rather than imported functions:
- weekly structure: same ISO-week last-close + 20-week SMA as
  ``manual_screen.weekly_pass``, precomputed per symbol for no-lookahead
  lookup at an event date.
- quality score: ``manual_screen.quality_score`` called on a <=250-bar slice
  ending at the event date (no lookahead).

Output events: {symbol, pattern, state, date, from_date, to_date, close,
invalidation, target, target_pct, rs_pct20, weekly_pass, quality_score}.
Read-only on bhav_copy.db.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

from data.nse_bhav import load_bhav
from research.filter_v1 import evaluate_filter

INDEX_SCHEMA_VERSION = "2"
from research.manual_screen import (
    BASE_SESSIONS, GAP_HOLD_FRACTION, GAP_MIN_PCT, MAX_BASE_RANGE, P2_FLAG_FLOOR,
    P2_FLAG_MAX_BARS, P2_FLAG_MIN_BARS, P2_FLAG_RANGE, P2_IMPULSE_PCT, P3_LOW_TOL,
    P4_BASE_RANGE, P4_SUPPORT_TOL, VOL_LOOKBACK, VOL_MULTIPLE, quality_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
PATTERNS = ("P1", "P2", "P3", "P4", "P5")


def _d(value) -> str:
    return str(value)[:10]


def _emit(symbol, pattern, state, i, dates, close, invalidation, target, from_i, to_i, level=None):
    return {
        "symbol": symbol, "pattern": pattern, "state": state, "date": _d(dates[i]),
        "from_date": _d(dates[from_i]), "to_date": _d(dates[to_i]),
        "close": round(float(close[i]), 4),
        "invalidation": round(float(invalidation), 4),
        "target": round(float(target), 4),
        "level": round(float(level), 4) if level is not None else None,
    }


def _scan_p1(symbol, dates, o, h, l, c, q):
    """P1: triggers and forming episodes are decoupled so an early episode
    cannot consume a later valid base (INFY 2020-06-26 regression)."""
    n = len(c)
    events = []
    if n < BASE_SESSIONS + 2:
        return events
    cprev = pd.Series(c).shift(1)
    bh = pd.Series(h).rolling(BASE_SESSIONS).max().shift(1)
    bl = pd.Series(l).rolling(BASE_SESSIONS).min().shift(1)
    qavg = pd.Series(q).rolling(VOL_LOOKBACK).mean().shift(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        base_ok = (cprev > 0) & np.isfinite(bh) & ((bh - bl) / cprev <= MAX_BASE_RANGE)
    trigger_mask = base_ok & (c > bh) & (qavg > 0) & (q >= VOL_MULTIPLE * qavg)

    # Trigger pass: one triggered per episode (suppress inside the 15-session horizon).
    last_trigger = -10**9
    for t in np.flatnonzero(trigger_mask):
        if t - last_trigger <= 15:
            continue
        events.append(_emit(symbol, "P1", "triggered", t, dates, c,
                            bh[t], c[t] + (bh[t] - bl[t]), t, min(t + 2, n - 1),
                            level=float(bh[t])))
        last_trigger = t

    # Forming pass: one forming per overlapping episode chain.
    i = 0
    last_end = -1
    while i < n:
        if i < BASE_SESSIONS or not base_ok[i] or i <= last_end:
            i += 1
            continue
        base_high, base_low = float(bh[i]), float(bl[i])
        if not (c[i] < base_high and base_high <= c[i] * 1.02):
            i += 1
            continue
        events.append(_emit(symbol, "P1", "forming", i, dates, c,
                            base_high, c[i] + (base_high - base_low), i, i))
        end = i
        for j in range(i + 1, min(n, i + 16)):
            end = j
            if c[j] > base_high and qavg[j] > 0 and q[j] >= VOL_MULTIPLE * qavg[j]:
                break
            if c[j] < base_high * 0.94:
                break
        events[-1]["to_date"] = _d(dates[end])
        last_end = end
        i = end + 1
    events.sort(key=lambda e: (e["date"], 0 if e["state"] == "forming" else 1))
    return events


def _scan_p2(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    t0 = 10
    while t0 < n:
        if c[t0] < c[t0 - 10] * (1 + P2_IMPULSE_PCT):
            t0 += 1
            continue
        impulse_high = float(c[t0])
        impulse_low = float(l[max(0, t0 - 9):t0 + 1].min())
        forming = None
        triggered = False
        end = t0
        for j in range(t0 + 1, min(n, t0 + P2_FLAG_MAX_BARS + 1)):
            end = j
            flag_c = c[t0 + 1:j + 1]
            flag_low = float(l[t0 + 1:j + 1].min())
            flag_high = float(h[t0 + 1:j].max()) if j > t0 + 1 else float(h[t0 + 1])
            if flag_c.min() < impulse_high * P2_FLAG_FLOOR:
                break
            if (flag_c.max() - flag_c.min()) / impulse_high > P2_FLAG_RANGE:
                break
            if j - t0 == P2_FLAG_MIN_BARS and forming is None:
                forming = _emit(symbol, "P2", "forming", j, dates, c, flag_low,
                                c[j] + (impulse_high - impulse_low), j, j)
                events.append(forming)
            if c[j] > flag_high:
                events.append(_emit(symbol, "P2", "triggered", j, dates, c, flag_low,
                                    c[j] + (impulse_high - impulse_low), j, min(j + 2, n - 1),
                                    level=flag_high))
                if forming is not None:
                    forming["to_date"] = _d(dates[j])
                triggered = True
                end = j
                break
        if forming is not None and not triggered:
            forming["to_date"] = _d(dates[end])
        t0 = end + 1  # consume the episode: no overlapping forming duplicates
    return events


def _scan_p3(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    l1 = None
    i = 0
    while i < n:
        if l1 is None or l[i] < l[l1]:
            l1 = i
        if l1 is not None and i >= l1 + 10 and l[l1] * (1 - P3_LOW_TOL) <= l[i] <= l[l1] * (1 + P3_LOW_TOL):
            l2 = i
            low1, low2 = float(l[l1]), float(l[l2])
            neckline = float(c[l1:l2 + 1].max())
            floor = min(low1, low2)
            forming = _emit(symbol, "P3", "forming", l2, dates, c, floor * 0.99,
                            neckline + (neckline - floor), l2, l2)
            events.append(forming)
            ended = min(n, l2 + 60)
            for j in range(l2 + 1, ended):
                if c[j] > neckline:
                    events.append(_emit(symbol, "P3", "triggered", j, dates, c, floor * 0.99,
                                        neckline + (neckline - floor), j, min(j + 2, n - 1),
                                        level=neckline))
                    forming["to_date"] = _d(dates[j])
                    i = j
                    break
                if c[j] < floor * 0.99:
                    forming["to_date"] = _d(dates[j])
                    i = j
                    break
            else:
                forming["to_date"] = _d(dates[ended - 1])
                i = ended
            l1 = None
            i += 1
            continue
        i += 1
    return events


def _scan_p4(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    if n < 51:
        return events
    t = 50
    cooldown_until = -1
    while t < n:
        if t <= cooldown_until:  # one episode per support visit
            t += 1
            continue
        close_t = float(c[t])
        swing = float(l[t - 50:t - 9].min())
        sma = float(c[t - 49:t + 1].mean())
        near = [v for v in (swing, sma) if v > 0 and 0 <= close_t / v - 1 <= P4_SUPPORT_TOL]
        base = h[t - 20:t]
        base_range = (float(base.max()) - float(l[t - 20:t].min())) / close_t if close_t else 1
        if not near or base_range > P4_BASE_RANGE:
            t += 1
            continue
        support = min(near, key=lambda v: abs(v - close_t))
        forming = _emit(symbol, "P4", "forming", t, dates, c, support * 0.99,
                        float(h[t - 50:t + 1].max()), t, t)
        events.append(forming)
        episode_end = min(n - 1, t + 9)
        for j in range(t, min(n, t + 10)):
            o_j, c_j, h_j, l_j = float(o[j]), float(c[j]), float(h[j]), float(l[j])
            engulf = c_j > o_j and c_j > float(o[j - 1]) and o_j < float(c[j - 1])
            body = abs(c_j - o_j)
            hammer = (min(o_j, c_j) - l_j >= 2 * body
                      and c_j >= l_j + 0.75 * (h_j - l_j))
            if engulf or hammer:
                events.append(_emit(symbol, "P4", "triggered", j, dates, c, support * 0.99,
                                    float(h[t - 50:t + 1].max()), j, min(j + 2, n - 1)))
                forming["to_date"] = _d(dates[j])
                episode_end = j
                break
            if c_j < support * 0.99:
                forming["to_date"] = _d(dates[j])
                episode_end = j
                break
        else:
            forming["to_date"] = _d(dates[episode_end])
        cooldown_until = episode_end + 10
        t = episode_end + 1
    return events


def _scan_p5(symbol, dates, o, h, l, c, q):
    n = len(c)
    events = []
    t = 1
    while t < n - 1:
        ref = float(c[t - 1])
        if ref > 0 and o[t] >= ref * (1 + GAP_MIN_PCT) and c[t] >= o[t] - GAP_HOLD_FRACTION * (o[t] - ref):
            forming = _emit(symbol, "P5", "forming", t, dates, c, ref,
                            float(h[t]) + (float(o[t]) - ref), t, t)
            events.append(forming)
            end = min(n - 1, t + 2)
            if end >= t + 2 and float(l[t:t + 3].min()) > ref:
                events.append(_emit(symbol, "P5", "triggered", t + 2, dates, c, ref,
                                    float(h[t]) + (float(o[t]) - ref), t + 2, min(t + 4, n - 1)))
                forming["to_date"] = _d(dates[t + 2])
                t += 3
                continue
            forming["to_date"] = _d(dates[end])
            t = end + 1
            continue
        t += 1
    return events


SCANNERS = {"P1": _scan_p1, "P2": _scan_p2, "P3": _scan_p3, "P4": _scan_p4, "P5": _scan_p5}


def _dedup_episodes(events: list[dict]) -> list[dict]:
    """Safety net: one forming per overlapping episode chain; unique trigger dates."""
    out = []
    for pattern in PATTERNS:
        pevs = sorted((e for e in events if e["pattern"] == pattern),
                      key=lambda e: (e["date"], e["state"]))
        last_end = None
        seen_triggers = set()
        for ev in pevs:
            if ev["state"] == "forming":
                if last_end is not None and ev["date"] <= last_end:
                    continue
                out.append(ev)
                last_end = ev["to_date"]
            else:
                if ev["date"] in seen_triggers:
                    continue
                seen_triggers.add(ev["date"])
                out.append(ev)
    return out


def scan_symbol(df: pd.DataFrame) -> list[dict]:
    """Raw events (no RS/weekly/quality) for one symbol frame sorted by date."""
    d = df.sort_values("date")
    symbol = str(d["symbol"].iloc[0]) if "symbol" in d.columns and len(d) else ""
    dates = d["date"].dt.strftime("%Y-%m-%d").to_numpy()
    o, h, l, c, q = (d[k].astype(float).to_numpy() for k in ("open", "high", "low", "close", "qty"))
    out = []
    for name in PATTERNS:
        out.extend(SCANNERS[name](symbol, dates, o, h, l, c, q))
    return _dedup_episodes(out)


# --- enrichment -------------------------------------------------------
def _weekly_lookup(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    d = df.sort_values("date")
    iso = d["date"].dt.isocalendar()
    grouped = d.groupby([iso["year"], iso["week"]]).agg(date=("date", "last"), close=("close", "last"))
    weekly = pd.Series(grouped["close"].to_numpy(),
                       index=pd.to_datetime(grouped["date"]).dt.strftime("%Y-%m-%d"))
    sma = weekly.rolling(20).mean()
    return weekly, sma


def _weekly_at(weekly: pd.Series, sma: pd.Series, day: str):
    upto = weekly[weekly.index <= day]
    if len(upto) < 20:
        return False, None
    key = upto.index[-1]
    value = sma.loc[key]
    if pd.isna(value):
        return False, None
    return bool(upto.iloc[-1] > value), round(float(value), 4)


def _load_symbols(path: str) -> list[str]:
    """Accept one-per-line lists AND CSV with a Symbol header column."""
    lines = Path(path).read_text().splitlines()
    first = next((ln for ln in lines
                  if ln.strip() and not ln.strip().startswith(("#", ";"))), "")
    if "symbol" in first.lower():
        import csv
        import io
        out = []
        for row in csv.DictReader(io.StringIO("\n".join(lines))):
            col = next((k for k in (row or {}) if str(k).strip().lower() == "symbol"), None)
            if col and str(row[col] or "").strip():
                out.append(str(row[col]).strip().upper())
        return out
    out = []
    for line in lines:
        line = line.split("#", 1)[0].split(";", 1)[0].strip()
        if line:
            out.append(line.split()[0].upper())
    return out


def _actual_filter(group: pd.DataFrame, event: dict, trig_idx: int):
    """Actual next-open entry verdict for one triggered event (compact form).

    Uses the complete sorted symbol frame; evaluate_filter re-filters at the
    trigger date. Returns None when there is no next bar or its open is invalid.
    """
    if trig_idx < 0 or trig_idx + 1 >= len(group):
        return None
    nxt = group.iloc[trig_idx + 1]
    try:
        next_open = float(nxt["open"])
    except (TypeError, ValueError):
        return None
    if not math.isfinite(next_open) or next_open <= 0:
        return None
    trigger_date = str(event.get("date") or "")[:10]
    candidate = dict(event)  # never mutate the input event
    fv = evaluate_filter(group, candidate, asof=trigger_date, entry_price=next_open)
    return {"verdict": fv["verdict"], "reasons": fv["reasons"],
            "entry_date": pd.Timestamp(nxt["date"]).strftime("%Y-%m-%d"),
            "entry_price": next_open}


def build_timeline(db: str, symbols_file: str) -> list[dict]:
    panel = load_bhav(db)
    panel["date"] = pd.to_datetime(panel["date"])
    if symbols_file != "ALL":  # "ALL" = every symbol in the DB (guard before _load_symbols)
        wanted = set(_load_symbols(symbols_file))
        panel = panel[panel["symbol"].isin(wanted)]
    if panel.empty:
        return []
    pivot = panel.pivot_table(index="date", columns="symbol", values="close", aggfunc="last")
    ret20 = pivot / pivot.shift(20) - 1
    rs_cache: dict[str, dict] = {}

    def rs_at(day: str):
        if day not in rs_cache:
            ts = pd.to_datetime(day)
            row = ret20.loc[:ts].iloc[-1].dropna() if (ret20.index <= ts).any() else pd.Series(dtype=float)
            rs_cache[day] = (row.rank(pct=True) * 100).round(4).to_dict()
        return rs_cache[day]

    events = []
    for symbol, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date").reset_index(drop=True)
        weekly, weekly_sma = _weekly_lookup(group)
        day_index = {_d(v): i for i, v in enumerate(group["date"])}
        for raw in scan_symbol(group):
            day = raw["date"]
            idx = day_index.get(day)
            if idx is None:
                continue
            window = group.iloc[max(0, idx - 249):idx + 1]
            rs = rs_at(day).get(symbol)
            wp, _ = _weekly_at(weekly, weekly_sma, day)
            cand = dict(raw)
            cand["weekly_pass"] = wp
            quality = quality_score(cand, window, rs) if len(window) else None
            close = raw["close"]
            raw.update({
                "target_pct": round((raw["target"] - close) / close * 100, 4) if close else None,
                "rs_pct20": rs, "weekly_pass": wp, "quality_score": quality,
            })
            if raw["state"] == "triggered":
                fv = evaluate_filter(group, raw, asof=day)
                raw.update({
                    "filter_verdict": fv["verdict"],
                    "filter_reasons": fv["reasons"],
                    "filter_metrics": {k: fv["metrics"].get(k) for k in (
                        "locks_in_10", "gain10_pct", "gain20_pct", "up_streak",
                        "vol_ratio", "median_turnover_lacs", "net_rr", "fraction_along",
                        "breakout_clearance_pct", "delivery_trigger_pct", "close_location")},
                })
                raw["filter_actual"] = _actual_filter(group, raw, idx)
            events.append(raw)
    events.sort(key=lambda e: (e["date"], e["symbol"], e["pattern"], e["state"]))
    return events


def _actual_of(event: dict):
    fa = event.get("filter_actual")
    return fa.get("verdict") if isinstance(fa, dict) else None


def _actual_reasons_of(event: dict) -> str:
    fa = event.get("filter_actual")
    return json.dumps(fa.get("reasons") or []) if isinstance(fa, dict) else "[]"


def write_timeline_index(events: list[dict], out_db) -> dict:
    """Write the SQLite sidecar (meta + events + indexes) atomically.

    Built from an existing events list (e.g. the JSON timeline) so the
    expensive detector pass is never repeated just to make the index.
    Schema v2 adds actual_verdict/actual_reasons_json (precomputed
    actual-entry Filter v2 verdicts; NULL on legacy events).
    """
    out = Path(out_db)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".db.tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    try:
        con.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
        con.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, symbol TEXT, pattern TEXT, "
                    "state TEXT, date TEXT, from_date TEXT, to_date TEXT, verdict TEXT, "
                    "reasons_json TEXT, payload_json TEXT, actual_verdict TEXT, "
                    "actual_reasons_json TEXT)")
        rows = [(e.get("symbol"), e.get("pattern"), e.get("state"), e.get("date"),
                 e.get("from_date"), e.get("to_date"), e.get("filter_verdict"),
                 json.dumps(e.get("filter_reasons") or []),
                 json.dumps(e, separators=(",", ":")),
                 _actual_of(e), _actual_reasons_of(e)) for e in events]
        con.executemany(
            "INSERT INTO events(symbol,pattern,state,date,from_date,to_date,verdict,"
            "reasons_json,payload_json,actual_verdict,actual_reasons_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
        max_to = max((e.get("to_date") or "" for e in events), default="")
        con.executemany("INSERT INTO meta VALUES(?,?)",
                        [("max_to", max_to), ("rows", str(len(events))),
                         ("schema_version", INDEX_SCHEMA_VERSION)])
        for ddl in ("CREATE INDEX ix_from ON events(from_date)",
                    "CREATE INDEX ix_to ON events(to_date)",
                    "CREATE INDEX ix_state_pattern ON events(state, pattern)",
                    "CREATE INDEX ix_verdict ON events(verdict)",
                    "CREATE INDEX ix_actual ON events(actual_verdict)"):
            con.execute(ddl)
        con.commit()
    finally:
        con.close()
    tmp.replace(out)
    return {"rows": len(events), "max_to": max_to, "bytes": out.stat().st_size}


def annotate_actual(events: list[dict], bars_by_symbol: dict) -> list[dict]:
    """Fill ``filter_actual`` on triggered events from preloaded bhav bars.

    ``bars_by_symbol`` maps symbol -> DataFrame with date/open/high/low/
    close/qty/turnover_lacs/deliv_per sorted by date. Pure: inputs are
    never mutated; returns new event dicts in the original order.
    Triggered events whose symbol has no frame (or no next bar) get
    ``filter_actual=None``; forming events pass through unchanged.
    """
    import copy as _copy

    prepared: dict[str, tuple[pd.DataFrame, dict[str, int]]] = {}
    for symbol, frame in (bars_by_symbol or {}).items():
        if frame is None or not len(frame):
            continue
        g = frame.copy()
        g["date"] = pd.to_datetime(g["date"])
        g = g.sort_values("date").reset_index(drop=True)
        prepared[str(symbol)] = (g, {_d(v): i for i, v in enumerate(g["date"])})
    out = []
    for event in events:
        ev = _copy.deepcopy(event)
        if ev.get("state") == "triggered":
            entry = prepared.get(str(ev.get("symbol") or ""))
            idx = entry[1].get(str(ev.get("date") or "")[:10]) if entry else None
            ev["filter_actual"] = _actual_filter(entry[0], ev, idx) if entry and idx is not None else None
        out.append(ev)
    return out


def query_timeline_index(out_db, date: str):
    """(events visible at date, max_to) or None when the index is missing/meta-less."""
    path = Path(out_db)
    if not path.exists():
        return None
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            row = con.execute("SELECT value FROM meta WHERE key='max_to'").fetchone()
            if row is None:
                return None
            events = [json.loads(r[0]) for r in con.execute(
                "SELECT payload_json FROM events WHERE from_date<=? AND to_date>=? "
                "ORDER BY date,symbol,pattern,state", (date, date))]
            return events, row[0]
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError):
        return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate the forming/triggered pattern timeline (read-only DB).")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--out", default="data/pattern_timeline.json")
    parser.add_argument("--symbols-file", default="ALL",
                        help="one-per-line/CSV symbol list, or ALL = every symbol in the DB")
    parser.add_argument("--index-out", default=None,
                        help="SQLite sidecar path (default: alongside --out with .db suffix)")
    parser.add_argument("--no-index", action="store_true", help="skip the SQLite sidecar")
    args = parser.parse_args(argv)
    events = build_timeline(args.db, args.symbols_file)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(events))
    counts: dict[str, int] = {}
    for event in events:
        key = f"{event['pattern']}:{event['state']}"
        counts[key] = counts.get(key, 0) + 1
    span = [events[0]["date"], events[-1]["date"]] if events else []
    summary = {"events": len(events), "by_pattern_state": dict(sorted(counts.items())),
               "date_span": span, "file_bytes": out.stat().st_size}
    if not args.no_index:
        index_path = Path(args.index_out) if args.index_out else out.with_suffix(".db")
        summary["index"] = write_timeline_index(events, index_path)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

<!-- END codebase/modules/stock_analyser/research/pattern_timeline.py -->

## Source: `codebase/modules/stock_analyser/research/manual_screen.py` (sha256:641754086bd6, 559 lines)

<!-- BEGIN codebase/modules/stock_analyser/research/manual_screen.py -->
"""Manual-strategy candidate screener: P1-P5 mechanical patterns.

CANDIDATES ONLY. The screener proposes names by exact mechanical rules; a
human confirms or rejects each one on the chart. Nothing here auto-trades,
writes a journal row, or touches the DB: ``bhav_copy.db`` is read via
``nse_bhav.load_bhav`` and never written.

Definitions (daily bars, from MANUAL_STRATEGY.md §2):
- P1 base breakout: >=30-session base ending before the breakout session,
  base range (max high - min low)/close_base_end <= 12%, breakout close above
  the base high, breakout volume >= 1.5x the prior 20-session average.
- P2 bull flag: >=15% impulse over 10 sessions, then a 3-15 bar flag holding
  >=94% of the impulse high, flag close range <=6%, contracting volume.
- P3 double bottom: two lows within 3% (>=10 sessions apart, within the last
  120 sessions), neckline break in the last 3 sessions.
- P4 support bounce: price within 1% of the 50-DMA or a prior swing low,
  bullish engulfing/hammer candle, after a <=15% 20-session base.
- P5 gap continuation: gap-up day t (open[t] >= 1.02 * close[t-1]) within the
  last 5 sessions, gap holds day 1 (close[t] >= open[t] - 0.25*(open[t] -
  close[t-1])), and no fill through asof (min low[t..asof] > close[t-1]).

Prev close for gaps is computed from the close series (``shift(1)``), never
from the ``prev_close`` column: it is not rebased on ex-dates.

Trade guardrails (risk <=1%, R:R >=2:1 net of tariff, >=8% minimum target,
time stop) live in MANUAL_STRATEGY.md and are operator decisions. Each output
carries ``target_pct`` so the operator can apply the >=8% filter manually.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from data.nse_bhav import load_bhav
from research import filter_v1

PROJECT_ROOT = Path(__file__).resolve().parents[4]
N500_PATH = PROJECT_ROOT / "data" / "ind_nifty500list.csv"
# O2 (2026-12-22): detector semantics version. v2 = P2 emits breakout_confirmed
# and freezes a confirmed breakout's target at the trigger. Bump on any detector
# change; it is written into every candidate and into the screen cache key.
DETECTOR_VERSION = "v2"
BASE_SESSIONS = 30
MAX_BASE_RANGE = 0.12
VOL_MULTIPLE = 1.5
VOL_LOOKBACK = 20
GAP_MIN_PCT = 0.02
GAP_HOLD_FRACTION = 0.25
GAP_WINDOW = 5
P2_IMPULSE_PCT = 0.15
P2_IMPULSE_LOOKBACK = 10
P2_FLAG_MAX_BARS = 15
P2_FLAG_MIN_BARS = 3
P2_FLAG_RANGE = 0.06
P2_FLAG_FLOOR = 0.94
P3_LOOKBACK = 120
P3_LOW_TOL = 0.03
P4_SUPPORT_TOL = 0.01
P4_BASE_RANGE = 0.15
RESULT_FIELDS = [
    "symbol", "pattern", "trigger_date", "close", "invalidation", "target", "target_pct",
    "base_high", "base_range_pct", "vol_ratio", "gap_ref", "gap_pct",
    "rs_pct20", "weekly_pass", "weekly_sma20", "quality_score",
    "filter_verdict", "filter_reasons", "level",
    "breakout_confirmed", "detector_version",
]


def _r4(value) -> float:
    return round(float(value), 4)


def _prep(df: pd.DataFrame, asof) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["date"] <= pd.to_datetime(asof)].sort_values("date")
    return d.reset_index(drop=True)


def _symbol(df: pd.DataFrame) -> str:
    return str(df["symbol"].iloc[0]) if "symbol" in df.columns and len(df) else ""


def detect_p1(df: pd.DataFrame, asof) -> dict | None:
    """P1 base breakout at asof (breakout session within the last 3 sessions)."""
    d = _prep(df, asof)
    if len(d) < BASE_SESSIONS + 1:
        return None
    for i in range(len(d) - 1, len(d) - 4, -1):
        if i < BASE_SESSIONS:
            continue
        base = d.iloc[i - BASE_SESSIONS:i]
        close_base_end = float(d.iloc[i - 1]["close"])
        if not math.isfinite(close_base_end) or close_base_end <= 0:
            continue
        base_high = float(base["high"].max())
        base_low = float(base["low"].min())
        if not (math.isfinite(base_high) and math.isfinite(base_low)):
            continue
        base_range_pct = (base_high - base_low) / close_base_end
        if base_range_pct > MAX_BASE_RANGE:
            continue
        close_i = float(d.iloc[i]["close"])
        if not close_i > base_high:
            continue
        prior_qty = d.iloc[max(0, i - VOL_LOOKBACK):i]["qty"]
        avg_qty = float(prior_qty.mean()) if len(prior_qty) else float("nan")
        if not math.isfinite(avg_qty) or avg_qty <= 0:
            continue
        vol_ratio = float(d.iloc[i]["qty"]) / avg_qty
        if vol_ratio < VOL_MULTIPLE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P1_base_breakout",
            "trigger_date": d.iloc[i]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_i),
            "base_high": _r4(base_high),
            "base_range_pct": _r4(base_range_pct),
            "vol_ratio": _r4(vol_ratio),
            "invalidation": _r4(base_high),
            "level": _r4(base_high),
            "target": _r4(close_i + (base_high - base_low)),
        }
    return None


def detect_p5(df: pd.DataFrame, asof) -> dict | None:
    """P5 gap-up continuation with no fill through asof."""
    d = _prep(df, asof)
    if len(d) < 3:
        return None
    for t in range(len(d) - 1, max(len(d) - 1 - GAP_WINDOW, 0), -1):
        if t < 1:
            continue
        gap_ref = float(d.iloc[t - 1]["close"])
        open_t = float(d.iloc[t]["open"])
        close_t = float(d.iloc[t]["close"])
        high_t = float(d.iloc[t]["high"])
        if not all(math.isfinite(x) for x in (gap_ref, open_t, close_t, high_t)) or gap_ref <= 0:
            continue
        if open_t < gap_ref * (1 + GAP_MIN_PCT):
            continue
        if close_t < open_t - GAP_HOLD_FRACTION * (open_t - gap_ref):
            continue
        if float(d.iloc[t:]["low"].min()) <= gap_ref:  # gap filled
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P5_gap_continuation",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(d.iloc[-1]["close"]),
            "gap_ref": _r4(gap_ref),
            "gap_pct": _r4((open_t - gap_ref) / gap_ref),
            "invalidation": _r4(gap_ref),
            "level": None,
            "target": _r4(high_t + (open_t - gap_ref)),
        }
    return None


def detect_p2(df: pd.DataFrame, asof) -> dict | None:
    """P2 bull flag: >=15% impulse in 10 sessions, then a tight contracting flag."""
    d = _prep(df, asof)
    n = len(d)
    if n < P2_IMPULSE_LOOKBACK + P2_FLAG_MIN_BARS + 1:
        return None
    closes = d["close"].to_numpy(float)
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    qtys = d["qty"].to_numpy(float)
    first = max(P2_IMPULSE_LOOKBACK, n - 1 - (P2_FLAG_MAX_BARS + 3))
    for t0 in range(first, n - 1 - P2_FLAG_MIN_BARS + 1):
        anchor = closes[t0 - P2_IMPULSE_LOOKBACK]
        if not math.isfinite(anchor) or anchor <= 0:
            continue
        if closes[t0] < anchor * (1 + P2_IMPULSE_PCT):
            continue
        impulse_high = float(closes[t0])
        impulse_low = float(lows[max(0, t0 - 9):t0 + 1].min())
        impulse_qty = float(qtys[max(0, t0 - 9):t0 + 1].mean())
        flag_end = min(n - 1, t0 + P2_FLAG_MAX_BARS)
        if flag_end - t0 < P2_FLAG_MIN_BARS:
            continue
        flag = d.iloc[t0 + 1:flag_end + 1]
        flag_closes = flag["close"].to_numpy(float)
        if float(flag_closes.min()) < impulse_high * P2_FLAG_FLOOR:
            continue
        if (float(flag_closes.max()) - float(flag_closes.min())) / impulse_high > P2_FLAG_RANGE:
            continue
        flag_qty = float(flag["qty"].mean())
        if not (math.isfinite(flag_qty) and flag_qty < impulse_qty):
            continue
        flag_high = float(flag["high"].max())
        flag_low = float(flag["low"].min())
        breakout = None
        for k in range(n - 1, max(n - 4, flag_end), -1):
            if closes[k] > flag_high:
                breakout = k
                break
        if n - 1 > flag_end and breakout is None:
            continue
        # O2 (2026-12-22): an unbroken flag (flag_end == n-1) used to emit a
        # trigger with no breakout. Mark it; only a CONFIRMED breakout gets a
        # target frozen at the trigger, the unconfirmed one stays provisional
        # (close-as-of) so locked-trial behaviour is unchanged.
        confirmed = breakout is not None
        trigger = breakout if confirmed else n - 1
        close_asof = float(closes[n - 1])
        target = (float(closes[trigger]) if confirmed else close_asof) + (impulse_high - impulse_low)
        return {
            "symbol": _symbol(d),
            "pattern": "P2_bull_flag",
            "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_asof),
            "base_high": None,
            "gap_ref": None,
            "invalidation": _r4(flag_low),
            "level": _r4(flag_high),
            "target": _r4(target),
            "breakout_confirmed": confirmed,
        }
    return None


def detect_p3(df: pd.DataFrame, asof) -> dict | None:
    """P3 double bottom: two lows within 3%, neckline break in the last 3 sessions."""
    d = _prep(df, asof)
    n = len(d)
    if n < 40:
        return None
    start = max(0, n - P3_LOOKBACK)
    first_end = n - 30
    if first_end <= start:
        return None
    l1 = int(d["low"].iloc[start:first_end + 1].idxmin())
    l2_start = l1 + 10
    if l2_start > n - 3:
        return None
    l2 = int(d["low"].iloc[l2_start:n - 2].idxmin())
    low1 = float(d.iloc[l1]["low"])
    low2 = float(d.iloc[l2]["low"])
    if low1 <= 0 or abs(low2 / low1 - 1) > P3_LOW_TOL:
        return None
    neckline = float(d["close"].iloc[l1:l2 + 1].max())
    trigger = None
    for k in range(n - 3, n):
        if k >= 0 and float(d.iloc[k]["close"]) > neckline:
            trigger = k
            break
    if trigger is None:
        return None
    floor = min(low1, low2)
    return {
        "symbol": _symbol(d),
        "pattern": "P3_double_bottom",
        "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
        "close": _r4(float(d.iloc[n - 1]["close"])),
        "base_high": None,
        "gap_ref": None,
        "invalidation": _r4(floor * 0.99),
        "level": _r4(neckline),
        "target": _r4(neckline + (neckline - floor)),
    }


def detect_p4(df: pd.DataFrame, asof) -> dict | None:
    """P4 support bounce: 50-DMA/swing support + engulfing or hammer after a base."""
    d = _prep(df, asof)
    n = len(d)
    if n < 51:
        return None
    for t in range(n - 1, max(n - 4, 49), -1):
        close_t = float(d.iloc[t]["close"])
        open_t = float(d.iloc[t]["open"])
        high_t = float(d.iloc[t]["high"])
        low_t = float(d.iloc[t]["low"])
        if not math.isfinite(close_t) or close_t <= 0:
            continue
        swing_low = float(d["low"].iloc[t - 50:t - 9].min())
        sma50 = float(d["close"].iloc[t - 49:t + 1].mean())
        support_candidates = [v for v in (swing_low, sma50)
                              if math.isfinite(v) and abs(v / close_t - 1) <= P4_SUPPORT_TOL]
        if not support_candidates:
            continue
        support = min(support_candidates, key=lambda v: abs(v - close_t))
        prev_open = float(d.iloc[t - 1]["open"])
        prev_close = float(d.iloc[t - 1]["close"])
        engulfing = close_t > open_t and close_t > prev_open and open_t < prev_close
        body = abs(close_t - open_t)
        lower_shadow = min(open_t, close_t) - low_t
        hammer = lower_shadow >= 2 * body and close_t >= low_t + 0.75 * (high_t - low_t)
        if not (engulfing or hammer):
            continue
        base = d.iloc[t - 20:t]
        if (float(base["high"].max()) - float(base["low"].min())) / close_t > P4_BASE_RANGE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P4_support_bounce",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_t),
            "base_high": _r4(support),
            "gap_ref": None,
            "invalidation": _r4(support * 0.99),
            "level": None,
            "target": _r4(float(d["high"].iloc[t - 50:t + 1].max())),
        }
    return None


def _n500_symbols() -> set[str]:
    path = N500_PATH if N500_PATH.exists() else Path("data/ind_nifty500list.csv")
    frame = pd.read_csv(path)
    col = next(c for c in frame.columns if c.strip().lower() == "symbol")
    return {str(s).strip() for s in frame[col].dropna()}


def benchmark_series(panel: pd.DataFrame) -> pd.Series:
    """Equal-weight daily benchmark: mean pct change across symbols present, cumulative.

    The panel it receives defines the universe; callers bound compute by passing
    the screen universe's rows (same symbols used for the RS percentile).
    """
    if panel.empty:
        return pd.Series(dtype=float)
    p = panel.dropna(subset=["symbol", "date", "close"]).sort_values(["symbol", "date"])
    pct = p.groupby("symbol")["close"].pct_change()
    daily = pct.groupby(p["date"]).mean().fillna(0.0)
    return (1.0 + daily).cumprod()


def rs_percentile(returns: dict) -> dict:
    """Percentile rank 0-100 of each symbol's return among the universe."""
    clean = {}
    for key, value in returns.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(number):
            clean[key] = number
    if not clean:
        return {}
    ranks = pd.Series(clean).rank(pct=True) * 100
    return {key: round(float(value), 4) for key, value in ranks.items()}


def weekly_pass(df: pd.DataFrame) -> tuple[bool, float | None]:
    """Weekly close above its 20-week SMA (ISO weeks, last close per week)."""
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date")
    iso = d["date"].dt.isocalendar()
    weekly = d.groupby([iso["year"], iso["week"]])["close"].last()
    if len(weekly) < 20:
        return False, None
    sma = float(weekly.rolling(20).mean().iloc[-1])
    return bool(float(weekly.iloc[-1]) > sma), round(sma, 4)


def quality_score(candidate: dict, df: pd.DataFrame, rs_pct: float | None = None) -> float:
    """Deterministic 0-100 review-queue score (PAPER plan §2 item 4).

    P1 = tightness 40*(1-range/0.12) + duration 20*(base 30 sessions) +
    volume 20*min(1,(vol_ratio-1)/1.5) + proximity 20*(1-dist_to_52w_high/0.10).
    P5 = gap 30*(1 if 2%<=gap<=5% else 0.3) + hold 30*(day-1 close>=open) + RS 40*rs/100.
    """
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    high52 = float(d["high"].tail(250).max()) if len(d) else float("nan")
    close = float(candidate.get("close") or 0)
    if candidate.get("pattern") == "P1_base_breakout":
        tight = 40 * max(0.0, 1 - float(candidate.get("base_range_pct") or 0) / 0.12)
        duration = 20.0  # base is always 30 sessions -> the cap term is constant
        volume = 20 * min(1.0, max(0.0, (float(candidate.get("vol_ratio") or 0) - 1) / 1.5))
        dist = (high52 - close) / close if close else 1.0
        proximity = 20 * max(0.0, 1 - dist / 0.10)
        score = tight + duration + volume + proximity
    elif candidate.get("pattern") == "P5_gap_continuation":
        gap = float(candidate.get("gap_pct") or 0)
        gap_quality = 30 * (1.0 if 0.02 <= gap <= 0.05 else 0.3)
        trigger = str(candidate.get("trigger_date") or "")
        row = d[d["date"].dt.strftime("%Y-%m-%d") == trigger]
        hold = 30.0 if len(row) and float(row.iloc[0]["close"]) >= float(row.iloc[0]["open"]) else 0.0
        rs = 40 * (float(rs_pct) if rs_pct is not None else 0) / 100
        score = gap_quality + hold + rs
    else:
        # P2/P3/P4 have no frozen numeric formula. Documented simple mix:
        # 50% RS percentile + 25 if weekly structure passes + 25 scaled by
        # reward:risk to target (capped at 2R) using the candidate's own levels.
        rs = float(rs_pct) if rs_pct is not None else 0.0
        weekly = 25 if candidate.get("weekly_pass") else 0
        risk = close - float(candidate.get("invalidation") or 0)
        reward = float(candidate.get("target") or 0) - close
        rr = 25 * min(1.0, max(0.0, reward / risk / 2)) if risk > 0 and reward > 0 else 0.0
        score = 0.5 * rs + weekly + rr
    return round(max(0.0, min(100.0, score)), 1)


def _screen_frame(df: pd.DataFrame, asof_ts, universe: str, min_avg_turnover_lacs: float) -> tuple[list[dict], int]:
    df = df[df["date"] <= asof_ts]
    frame_max = df["date"].max() if len(df) else None
    symbols = set(df["symbol"].dropna().unique())
    if universe == "n500":
        symbols &= _n500_symbols()
    series = {}
    for symbol in sorted(symbols):
        sdf = df[df["symbol"] == symbol].sort_values("date")
        if len(sdf) < VOL_LOOKBACK:
            continue
        # O3 (2026-12-22): a suspended/delisted name must not look fresh. The
        # frame max date is <= asof, so this also handles non-session asof
        # dates. Dropped symbols are not counted as scanned (the caller's
        # second value is "scanned", not "skipped").
        if frame_max is not None and sdf["date"].iloc[-1] < frame_max:
            continue
        adv = float(sdf["turnover_lacs"].tail(VOL_LOOKBACK).mean())
        if not math.isfinite(adv) or adv < min_avg_turnover_lacs:
            continue
        series[symbol] = sdf
    returns = {}
    for symbol, sdf in series.items():
        closes = sdf["close"].astype(float)
        returns[symbol] = (closes.iloc[-1] / closes.iloc[-21] - 1) if len(closes) >= 21 and closes.iloc[-21] else None
    rs = rs_percentile(returns)
    out: list[dict] = []
    for symbol in sorted(series):
        sdf = series[symbol]
        wp, wsma = weekly_pass(sdf)
        for detect in (detect_p1, detect_p5, detect_p2, detect_p3, detect_p4):
            candidate = detect(sdf, asof_ts)
            if candidate:
                candidate["detector_version"] = DETECTOR_VERSION
                close = candidate["close"]
                candidate["target_pct"] = _r4((candidate["target"] - close) / close * 100) if close else None
                candidate["rs_pct20"] = round(rs[symbol], 1) if symbol in rs else None
                candidate["weekly_pass"] = wp
                candidate["weekly_sma20"] = wsma
                candidate["quality_score"] = quality_score(candidate, sdf, rs.get(symbol))
                candidate["level"] = candidate.get("level")
                candidate["filter_v1"] = filter_v1.evaluate_filter(sdf, candidate, asof=asof_ts)
                candidate["filter_verdict"] = candidate["filter_v1"]["verdict"]
                candidate["filter_reasons"] = ";".join(candidate["filter_v1"]["reasons"])
                out.append(candidate)
    return out, len(series)


def _source_digest(paths) -> str:
    """sha256[:16] over source bytes (missing paths are skipped).

    O4 (2026-12-22): FILTER_VERSION stays "v1" across gate changes, so the
    screen cache key must also cover the detector/filter source (and the
    N500 list when present).
    """
    digest = hashlib.sha256()
    for path in paths:
        p = Path(path)
        if p.is_file():
            digest.update(p.read_bytes())
    return digest.hexdigest()[:16]


def _screen_cached(db: str, asof=None, universe: str = "n500",
                   min_avg_turnover_lacs: float = 500, cache_dir=None):
    """(candidates, scanned, asof_str); opt-in cache keyed by DB mtime/size + args."""
    asof_key = str(asof) if asof else "latest"
    cache_path = None
    if cache_dir:
        try:
            stat = Path(db).stat()
            src_digest = _source_digest(
                [Path(__file__), Path(filter_v1.__file__), N500_PATH])
            key = hashlib.sha256(
                f"{stat.st_mtime:.0f}:{stat.st_size}:{asof_key}:{universe}:{min_avg_turnover_lacs}:"
                f"{filter_v1.FILTER_VERSION}:{DETECTOR_VERSION}:{src_digest}".encode()
            ).hexdigest()
            cache_path = Path(cache_dir) / f"{key}.json"
            if cache_path.exists():
                cached = json.loads(cache_path.read_text())
                if cached.get("asof_key") == asof_key and "candidates" in cached:
                    return cached["candidates"], int(cached.get("scanned", 0)), cached.get("asof", asof_key)
        except (OSError, ValueError):
            cache_path = None
    df = load_bhav(db)
    df["date"] = pd.to_datetime(df["date"])
    asof_ts = pd.to_datetime(asof) if asof else df["date"].max()
    out, scanned = _screen_frame(df, asof_ts, universe, min_avg_turnover_lacs)
    asof_str = asof_ts.strftime("%Y-%m-%d")
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({
            "asof_key": asof_key, "asof": asof_str,
            "universe": universe, "min_avg_turnover_lacs": min_avg_turnover_lacs,
            "scanned": scanned, "candidates": out,
        }))
    return out, scanned, asof_str


def screen(db: str, asof=None, universe: str = "n500", min_avg_turnover_lacs: float = 500,
           cache_dir=None) -> list[dict]:
    """Run P1-P5 over the universe; return candidates sorted by symbol."""
    return _screen_cached(db, asof, universe, min_avg_turnover_lacs, cache_dir)[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="P1-P5 manual-strategy candidate screener (read-only).")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--asof", help="YYYY-MM-DD (default: max date in db)")
    parser.add_argument("--universe", choices=("n500", "all"), default="n500")
    parser.add_argument("--min-avg-turnover-lacs", type=float, default=500)
    parser.add_argument("--out", help="CSV output path")
    parser.add_argument("--json-out", dest="json_out", help="JSON output path (same rows as CSV)")
    parser.add_argument("--cache-dir", dest="cache_dir", help="opt-in query cache directory")
    args = parser.parse_args(argv)

    candidates, scanned, asof = _screen_cached(
        args.db, args.asof, args.universe, args.min_avg_turnover_lacs, args.cache_dir)
    summary = {
        "asof": asof,
        "universe": args.universe,
        "scanned": scanned,
        "candidates": {
            "P1": sum(1 for c in candidates if c["pattern"] == "P1_base_breakout"),
            "P2": sum(1 for c in candidates if c["pattern"] == "P2_bull_flag"),
            "P3": sum(1 for c in candidates if c["pattern"] == "P3_double_bottom"),
            "P4": sum(1 for c in candidates if c["pattern"] == "P4_support_bounce"),
            "P5": sum(1 for c in candidates if c["pattern"] == "P5_gap_continuation"),
        },
        "filter_passed": sum(1 for c in candidates if c.get("filter_verdict") == "PASS"),
        "json_out": args.json_out,
    }
    print(json.dumps(summary))
    if candidates:
        table = pd.DataFrame(candidates)
        print(table[["symbol", "pattern", "trigger_date", "close", "target", "target_pct", "invalidation"]].to_string(index=False))
    else:
        print("no candidates")
    if args.out:
        frame = pd.DataFrame(candidates)
        for col in RESULT_FIELDS:
            if col not in frame:
                frame[col] = None
        frame[RESULT_FIELDS].to_csv(args.out, index=False)
    if args.json_out:
        path = Path(args.json_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(candidates, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

<!-- END codebase/modules/stock_analyser/research/manual_screen.py -->

## Source: `codebase/modules/stock_analyser/research/manual_journal.py` (sha256:d382b4267f7c, 419 lines)

<!-- BEGIN codebase/modules/stock_analyser/research/manual_journal.py -->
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


def simulate_row(con, row: dict, asof: date | None = None,
                 no_fill_guard: bool = False,
                 corp_action_guard: bool = False) -> dict:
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
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        out["dist_to_invalidation_pct"] = (
            _round((last["close"] - invalidation) / last["close"] * 100, 4) if last["close"] else None)
        return out

    hold = bars[entry_idx:exit_idx + 1]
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
                rule = simulate_row(con, row, asof_day)
                hold = simulate_hold(con, row, asof_day)
                if rule["status"] != "CLOSED" or hold["status"] != "CLOSED":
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
                     simulate_rejects: bool = False) -> dict:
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
                                               corp_action_guard=corp_action_guard))
                else:
                    rejected += 1
    finally:
        con.close()
    return {"ok": True, "summary": summarize(trades, taken, rejected), "trades": trades}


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
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument("--out", help="write the formatted payload to this file")
    args = parser.parse_args(argv)

    payload = evaluate_journal(args.journal, args.db, args.asof, args.no_fill_guard,
                               args.corp_action_guard, args.simulate_rejects)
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

<!-- END codebase/modules/stock_analyser/research/manual_journal.py -->

## Source: `codebase/modules/stock_analyser/research/event_prep.py` (sha256:2e3804e4b390, 109 lines)

<!-- BEGIN codebase/modules/stock_analyser/research/event_prep.py -->
"""Event data hygiene: the three places event studies on Indian data usually go wrong.

1. adj_price_wide(): raw bhavcopy CLOSE is not adjusted for splits/bonuses.  PREV_CLOSE is NOT rebased on ex-dates
   (verified 10/04 on bhav_copy.db), so chaining close/prev_close naively would fabricate -50..-90% "returns":
   an action-like day (|close/prev_close-1| > threshold) contributes 0 to the chain and its px is NaN that day.
   VERIFY on a few known splits/bonuses in your data before trusting it (see corp_action_days()).
2. event_date_from_disclosure(): the date information became tradable = the exchange disclosure timestamp, not the
   trade date; after-close or non-trading-day timestamps roll to the next session.  (Insider/PIT filings can be
   disclosed up to ~2 trading days after the trade.)
3. net_bulk_deals(): a bulk-deal row is one leg; the same client buying and selling the same day is an intraday
   round trip, not a view.  Net by (symbol, date, client) and keep only directional clients.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def adj_price_wide(bhav: pd.DataFrame, artifact_thresh: float = 0.20,
                   ffill_limit: int | None = None) -> pd.DataFrame:
    b = bhav.dropna(subset=["close", "prev_close"]).sort_values(["symbol", "date"]).copy()
    b = b[(b["close"] > 0) & (b["prev_close"] > 0)]
    b["ret"] = b["close"] / b["prev_close"] - 1.0
    # VERIFIED 10/04 on bhav_copy.db: PREV_CLOSE is NOT rebased on ex-dates
    # (209 clean 1:2/3/4/5/10 splits + ~400 more action-like days out of 622
    # |ret|>35% flags). Chaining raw would fabricate -50..-90% "returns", so the
    # action day contributes 0 and windows spanning it read ex-action returns.
    bad = b["ret"].abs() > artifact_thresh
    b["px"] = b.groupby("symbol")["ret"].transform(
        lambda s: 100.0 * (1.0 + s.mask(s.abs() > artifact_thresh).fillna(0.0)).cumprod())
    b.loc[bad, "px"] = np.nan
    return b.pivot(index="date", columns="symbol", values="px").sort_index().ffill(limit=ffill_limit)


def artifact_days(bhav: pd.DataFrame, thresh: float = 0.20) -> pd.DataFrame:
    """Days where |close/prev_close-1| is huge even after exchange adjustment -> inspect (illiquid relistings,
    unadjusted actions, circuit-limit-free listings).  Drop or review these before an event study."""
    r = (bhav["close"] / bhav["prev_close"] - 1.0).abs()
    return bhav.loc[r > thresh, ["symbol", "date", "close", "prev_close"]].assign(abs_ret=r[r > thresh])


def corp_action_days(bhav: pd.DataFrame, thresh: float = 0.20) -> pd.DataFrame:
    """Action-like days (|close/prev_close-1| > thresh) to adjust or exclude.

    Not proof of a corporate action: inspects only days with a usable prev_close;
    relistings/circuit jumps look the same. Confirm against the action record.
    """
    b = bhav[["symbol", "date", "close", "prev_close"]].copy()
    b = b[(b["prev_close"] > 0) & (b["close"] > 0)]
    b["abs_ret"] = (b["close"] / b["prev_close"] - 1.0).abs()
    return b[b["abs_ret"] > thresh].sort_values(["symbol", "date"])


def load_corp_actions(path) -> pd.DataFrame:
    """Read a verified corporate-action table CSV: symbol,ex_date,ratio.

    ``ratio`` is the price multiplier applied on the ex-date (new/old): 0.5 for
    a 1:2 split, ~0.67 for a 1:2 bonus. Rows are validated and sorted; a missing
    column or an unparseable row raises ValueError (never silently ignored).
    """
    t = pd.read_csv(path)
    missing = {"symbol", "ex_date", "ratio"} - set(t.columns)
    if missing:
        raise ValueError(f"corp action table missing columns: {sorted(missing)}")
    t = t.copy()
    t["symbol"] = t["symbol"].astype(str).str.strip()
    t["ex_date"] = pd.to_datetime(t["ex_date"], errors="coerce")
    t["ratio"] = pd.to_numeric(t["ratio"], errors="coerce")
    bad = (t["symbol"] == "") | t["ex_date"].isna() | t["ratio"].isna() | ~(t["ratio"] > 0)
    if bad.any():
        raise ValueError(f"corp action table has {int(bad.sum())} invalid rows")
    return t.sort_values(["symbol", "ex_date"]).reset_index(drop=True)


def apply_corp_actions(px_wide: pd.DataFrame, actions: pd.DataFrame) -> pd.DataFrame:
    """Back-adjust a wide price frame with a verified action table.

    Prices strictly before each ex-date are multiplied by ``ratio`` so the
    series is continuous across the action (no fabricated -50% return). Only
    symbols present in the frame are touched; the input is never mutated.
    """
    out = px_wide.copy()
    for row in actions.itertuples(index=False):
        if row.symbol not in out.columns:
            continue
        before = out.index < pd.Timestamp(row.ex_date)
        out.loc[before, row.symbol] = out.loc[before, row.symbol] * float(row.ratio)
    return out


def event_date_from_disclosure(ts: pd.Series, trading_days: pd.DatetimeIndex, cutoff: str = "15:30") -> pd.Series:
    ts = pd.to_datetime(ts)
    td = pd.DatetimeIndex(trading_days).sort_values()
    day = ts.dt.normalize()
    after = ts.dt.strftime("%H:%M") > cutoff
    day = day.where(~after, day + pd.Timedelta(days=1))
    pos = td.searchsorted(day.values, side="left")
    pos = np.minimum(pos, len(td) - 1)
    return pd.Series(td[pos], index=ts.index)


def net_bulk_deals(deals: pd.DataFrame, min_directional: float = 0.5) -> pd.DataFrame:
    """deals: ['symbol','date','client','side' in BUY/SELL,'qty'] -> events ['symbol','date','side','net_qty','client']"""
    d = deals.copy()
    d["sq"] = np.where(d["side"].str.upper().str.startswith("B"), 1.0, -1.0) * d["qty"]
    g = d.groupby(["symbol", "date", "client"]).agg(net_qty=("sq", "sum"), gross=("qty", "sum")).reset_index()
    g = g[(g["net_qty"].abs() / g["gross"]) >= min_directional]
    g["side"] = np.sign(g["net_qty"]).astype(int)
    return g[["symbol", "date", "side", "net_qty", "client"]]

<!-- END codebase/modules/stock_analyser/research/event_prep.py -->

## Source: `system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md` (sha256:9f32f62c0002, 171 lines)

<!-- BEGIN system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md -->
# Stock Analyser — Manual Chart-Pattern Strategy (design, 2026-12-19)

Status: DESIGN + mechanical backtest done (no trades claimed).
Operator decision 2026-12-19: restart stock_analyser work as a MANUAL,
human-in-the-loop chart-pattern strategy. Earlier algorithmic search
is CLOSED per `closure_memo.md` — this does not reopen it.
**Backtest outcome 2026-12-19** (pre-registered, M-reproduced;
see `README.md` manual chart-pattern track): P1 mechanical = falsified
(net46 −54bps, placebo p=1.0); P5 mechanical = timing real
(placebo p≈0.01, gross +42bps) but net46 ≈ −4bps ≈ zero after tariff.
Journal remains the forward discretionary test; variants need new
pre-registered trials, not tweaks.

## 0. Why manual, why patterns — stated honestly

`closure_memo.md` verdict: no validated edge in OHLCV+delivery+OI at
daily bars, long-only, ~46bps retail round-trip tariff; 100+ algo
sweeps falsified (best honest reads net-negative after tariff).
A manual pattern strategy does NOT evade that math by wishing.
It changes three variables the algo search could not:
1. **Selection**: human chart context (multi-month structure, news,
   sector regime) filters the candidate stream a rule would take blind.
2. **Trade count**: few, high-selectivity trades targeting moves
   ≥8–15% — tariff (0.46%) is noise at that target, fatal at 1%.
3. **Exit discretion**: invalidation-based exits instead of fixed holds
   (the falsified search space was fixed-horizon long books).
Claim discipline: patterns are hypotheses from practitioner canon.
NOTHING is claimed to work until the journal (below) accrues ≥30
closed trades with positive net-of-tariff expectancy. Until then this
is a paper/shadow discipline, whatever the operator later decides
about live money (separate permissioned step, roadmap "Live execution:
blocked — human approval boundary").

## 1. Data foundation (backfill first, per operator order)

- `data/bhav_copy.db` `bhav_eq`: daily OHLCV + delivery, whole NSE EQ
  universe, 2020-01-01→2026-10-01 at restart (1,672 dates, 3.1M rows);
  backfill to 2026-12-18 + zip-quarantined 2022-08-08 repair in
  progress 2026-12-19 (`data/nse_bhav.py` `backfill()`, zip fix).
- Universe: `data/ind_nifty500list.csv` (501 names) — liquid names
  only; closure memo warns edge in illiquids was breadth bias +
  survivorship caveat applies (today's list on history).
- Daily bars only (bhav is EOD). Weekly resample derived for structure.
  Intraday patterns are OUT (no intraday data asset; roadmap defers).

## 2. Pattern library v1 (screener-mechanical definition + manual confirm)

Screener proposes candidates by exact mechanical rules; the HUMAN
confirms/rejects on the chart. No candidate auto-trades.

| # | Pattern | Mechanical candidate rule (daily bars) | Manual confirm | Invalidation |
|---|---|---|---|---|
| P1 | Base breakout | ≥30-session base, range ≤12% of price, close breaks base high, volume ≥1.5× 20d avg | prior uptrend context, no earnings within 5 sessions (manual check) | close back below base high |
| P2 | Bull flag | +≥15% in ≤10 sessions, then ≤15-session drift in ≤6% range sloping down slightly, volume contracts | impulse was news-backed, flag tight not messy | close below flag low |
| P3 | Double bottom (W) | two swing lows within 3%, ≥10 sessions apart, neckline = highest close between the two lows, close breaks it within the last 3 sessions | second low holds support + bullish reversal candle | close below second low |
| P4 | Support bounce | price at prior swing low or 50-DMA (±1%), bullish engulfing/hammer day | bounce is FIRST test after ≥4wk base, not ringing down | close below support by >1% |
| P5 | Gap-up continuation | gap ≥2% open, close holds ≥75% of gap range day 1, no fill within 3 sessions | gap on news/breakout proximity, volume ≥1.3× | gap fully filled (low < gap start) |

Minimum pattern targets (measured-move projection from pattern height):
**≥8%** or the trade is skipped — below that, tariff + slippage eat
the thesis (closure-memo arithmetic, applied as a filter).

## 3. Trade construction rules (non-negotiable)

- **Risk per trade ≤1% of trading capital**; size = risk ÷ (entry −
  invalidation). No size without a written invalidation level first.
- **R:R ≥2:1 to first target** net of 46bps tariff both legs.
- **Time stop**: every trade is exited at the close of its 15th session
  (entry bar = session 1), moved or not — the engine applies it
  unconditionally (thesis was momentum/structure, not value).
- Liquid names only (N500 list; rupee-volume ADV check manually —
  share-ADV known-issue in status.md applies).
- No averaging down. No event-day entries without noting it in journal.
- One pattern per name at a time; **max 3 open positions, equal thirds
  of base capital** — from the candidate pool select 3 at random
  (seeded, recorded) rather than taking every candidate: each extra
  position adds round-trip charges + ₹15 DP/scrip (operator rule
  2026-12-20, after the 7-lot manual tree was cut to 3).

### 3.1 Filter v1 (candidate gates, 2026-12-21)

Implemented identically in `research/filter_v1.py` and
`paper_replace.js:evaluateFilterV1` (`FILTER_VERSION = v1`). The screener
attaches it to every candidate (`filter_v1`, `filter_verdict`,
`filter_reasons`); replay auto-buy requires `PASS`. REJECTs stay visible
in D5 with their reason codes.

| Code | Kind | Rule (daily bars) |
|---|---|---|
| N1_LOCK | negation | ≥2 locked sessions (O=H=L=C) in the 10 sessions to trigger, or ANY locked in the last 3 |
| N2_STRETCH | negation | 10-session gain ≥35%, or up-streak ≥6 |
| N3_CHASE | negation | entry >1.05× trigger close, or fraction along inv→target >0.40, or remaining upside <8%, or entry ≥ target / ≤ invalidation |
| N4_ECONOMICS | negation | net R:R = ((target/entry−1)−46bps)/((1−inv/entry)+46bps) < 2.0, or risk ≤0 |
| A1_BASE | affirmation | ≥3 non-locked bars in the prior 9 and 3-session qty mean < prior base qty mean |
| A2_FRESHNESS | affirmation | trigger age ≤1 session |
| A3_MODERATION | affirmation | 20-session gain ≤30%, up-streak ≤4, close ≤1.15× 20-session mean |
| A4_VOLUME_LIQUIDITY | affirmation | vol ratio 1.3–3.0× prior 20-session mean, median turnover ≥₹500 lac |
| N5_MARGINAL | negation | level present: breakout clearance (trigger close/level−1) <3% |
| N6_CHURN | negation | delivery at trigger <30% (skipped when not recorded) |
| N7_GAP_RISK | negation | v3 only: ATR14 at trigger >4% of price, or worst overnight gap in the prior 60 sessions < −5% |
| A5_CLEARANCE | affirmation | level present: clearance ≥3% AND close location ((C−L)/(H−L)) ≥0.70 |

Pattern profiles (`PATTERN_PROFILES`): P1/P2/P3 use the defaults above;
P4 uses vol ratio 1.0–4.0 and skips A1_BASE; P5 uses vol ratio 1.0–4.0,
skips A1_BASE and disables the A5 clearance minimum. The server-side
auto-buy scan evaluates gates `v3` (v2 + N7_GAP_RISK); the screener
attaches the default `v2` verdict.

Verdict: `PASS` iff no negation and all affirmations pass; reasons are
reported in the fixed order above.

Evidence: CGPOWER session-125/126 trap — seven locked sessions,
+51% in 10 sessions, auto-buy filled at 10.75 = 71% along 8.95→11.50
at 0.42R gross. AMBUJACEM P1 2020-07-09: close only +1.53% over the base
high 198.95, delivery 21.6% on the trigger and 20.0% on the fill day,
filled 2020-07-10 @202.2 and invalidated the same day at 197.2 close;
v1 PASSed it (3.87R), v2 rejects it (N5_MARGINAL, N6_CHURN, A5_CLEARANCE).
v2 (2026-12-21): marginal-breakout and delivery-churn gates; still
HYPOTHESIS. Status: implemented, UNVALIDATED hypothesis from one
case; it gates auto-buy only and supports no promotion claim until the
journal reaches ≥30 closed trades (§4 rule).

## 4. Journal (the actual research asset)

Every candidate decision — taken or rejected — gets a journal row
(`research/manual_journal.csv`):
`date, symbol, pattern, source_screen_date, entry, invalidation,
target, size_shares, risk_inr, thesis (1 line), chart_ref (bar-date range +
bhav snapshot), decided: take/reject+reason, exit_date, exit_price,
exit_reason (target/invalidation/time-stop/manual), gross_bps,
tariff_bps, net_bps, R_multiple, review_note`.
Rejected candidates are logged too — the reject log is what stops
hindsight cherry-picking later. Weekly review: expectancy net of
tariff, avg R, hit rate by pattern, biggest leak (early exits vs
invalidation breaches). Promotion rule mirrors status.md scale gates:
**no live-money scaling before ≥10 closed trades; no strategy claims
before ≥30 closed trades with net expectancy >0.**

## 5. Tooling plan (small, in order) — status 2026-12-19

1. `research/manual_screen.py` — DONE: P1–P5 detectors (candidates
   only, RS/weekly/quality columns, `--json-out`); frontend Run-screen
   button posts to `/api/paper/manual/screen`. NO auto orders.
2. Chart rendering — DONE: Paper League frontend (Datasets tab,
   4-panel grid, pattern overlays) renders from bhav_eq directly.
3. Journal — DONE: `research/manual_journal.py` close-out/MTM engine
   (next-open entry, deterministic exits, net46/stress92) + frontend
   journal history/close/stats (`data/manual_journal.csv`).
   Backtester was built anyway under pre-registration discipline
   (`pattern_backtest.py`, §6 of PAPER plan) — falsification only.
Explicitly NOT built: ML anythings, live execution adapter.

## 6. Relationship to the closed programme

- Closure memo stands: algo long-book search stays closed; its
  reopen conditions (§Reopen 1–2) are about validated statistical
  edges, unaffected by this manual track.
- Reused assets: bhav backfill tooling, N500 list, tariff `book_cost`
  arithmetic, price-chain guard (PREV_CLOSE ex-date caution — manual
  charts must use close series consistently; check splits via
  prev_close discontinuities before trusting old chart levels).
- Shadow ridge book continues independently (matures 60+ days).

## 7. First actions on approval
1. Finish bhav backfill to 2026-12-18 + 2022-08-08 zip repair; verify
   counts (see status.md update). DONE 2026-12-19 (1725 dates, 0 holes).
2. Build `manual_screen.py` P1+P5 first (simplest exact rules);
   run over N500 for latest close; operator reviews charts manually.
   DONE (+P2–P4 detectors added same day).
3. Start journal with first candidate batch (accept AND reject rows).
   PENDING operator chart reviews (frontend Manual candidates live).

<!-- END system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md -->

## Source: `batch_authoring/runs/stock_strategy_2026-12-22/00_context/S1_insider_source_check.md` (sha256:22d8be7117ae, 46 lines)

<!-- BEGIN batch_authoring/runs/stock_strategy_2026-12-22/00_context/S1_insider_source_check.md -->
# S1 insider source check (2026-12-22, M-verified by direct fetch)

## Verdict: SOURCE EXISTS — S1 unblocked on availability (detail parsing still to build)

## Endpoint (verified live)

- `GET https://www.nseindia.in/api/corporates-pit-gg?index=equities`
  (the same endpoint the NSE insider-trading page's JS calls; discoverable in
  `dist/js/sections/corporate-filings.js`). Needs a homepage cookie pre-warm
  and a browser UA, like other NSE JSON APIs; `www` page itself is JS-driven.
- Response: `{"data": [...]}` — **4,415 rows** on 2026-12-22, broadcast range
  **2026-05-03 → 2026-12-22** (trailing ~7.5-month window).
- Row fields: `symbol`, `companyName`, `regulation`
  (Regulation 7(2): 4,319 rows; 7(3): 96), `broadcastDateTime`,
  `exchdisstime` (exchange dissemination time — the PIT tradable timestamp),
  `ixbrl` (per-filing HTML URL on nsearchives), `typeOfSubmission`,
  `revisionRemark`, `prevAppId`, `appId`.
- Symbol filter works (`&symbol=ECLERX`); date params
  (`from_date`/`to_date`, DD-MM-YYYY) returned 0 rows for 2025 — **no deep
  history via tested params**. The archive page
  (`corporate-filings-insider-trading-archive-data`) exists but its older-data
  route was not verified.

## Detail layer (not yet parsed)

Transaction detail (insider identity, acquisition/disposal, quantity, price,
market/off-market mode, transaction date) lives in each row's `ixbrl` HTML
filing. Isolating *open-market purchases* per the S1 draft requires parsing
those filings — feasible (structured SEBI iXBRL HTML) but 4,415 fetches for a
full backfill; parse only after universe/mode filtering at study time.

## Forward accumulation design (mirrors bulk S3)

1. Daily snapshot of the endpoint JSON (dedupe by `appId`, honour
   `prevAppId`/revisions) into `data/raw_nse_events_insider/` with an ingest
   ledger — point-in-time `exchdisstime` preserved.
2. Parse iXBRL only for new appIds; map dissemination → first tradable
   session via `event_prep.event_date_from_disclosure`.
3. Freeze the S1 preregistration (draft in `20_opinions/H_OUTPUT.md`) BEFORE
   reading any outcome for the May–Dec 2026 backfill window; that window is
   usable as a secondary sample with the survivorship caveat stated.

## Caveats

Polite daily cadence only (single snapshot/day); cookie pre-warm required;
endpoint window may slide — snapshot today or lose May-2026 rows.

<!-- END batch_authoring/runs/stock_strategy_2026-12-22/00_context/S1_insider_source_check.md -->
