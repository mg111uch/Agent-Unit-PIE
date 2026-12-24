"""Lazy chunked pattern timeline: compute 60-session chunks on demand.

The full timeline (``research.pattern_timeline.build_timeline``) rescans every
symbol over all history. For replay only the first months matter, so this module
computes one 60-trading-session chunk at a time from a bhav panel truncated at
``chunk_end + 65`` sessions (enough forward buffer for every event whose
from_date is in the chunk: P3 forming resolves up to +60, triggered visibility
+2), enriches kept events EXACTLY like ``build_timeline`` and caches the chunk
payload in a small SQLite file.

No lookahead is introduced by truncation: ``rs_at`` only reads rows <= day,
weekly structure at a served day uses complete weeks, quality windows end at
the event bar, and ``evaluate_filter`` slices to asof internally.

Env-aware paths stay in the server: this module always takes explicit paths.
Detector/threshold changes are NOT auto-invalidated -- bump ``CACHE_VERSION``.
"""

from __future__ import annotations

import bisect
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.filter_v1 import evaluate_filter
from research.manual_screen import quality_score
from research.pattern_timeline import (
    PATTERNS,
    _actual_filter,
    _d,
    _weekly_at,
    _weekly_lookup,
    scan_symbol,
)

CHUNK_SESSIONS = 60
BUFFER_SESSIONS = 65
# 2026-12-22 (O2 audit): P2 detector semantics reviewed (manual_screen
# breakout_confirmed); pattern_timeline._scan_p2 already gates triggers on a
# real breakout, so only the cache is invalidated here.
CACHE_VERSION = "lazy-" + "-".join(PATTERNS)  # derived: adding a pattern invalidates chunks (no full regen)

_CAL_CACHE: dict[tuple[str, float], list[str]] = {}
_CAL_LOCK = threading.Lock()
_COMPUTE_LOCK = threading.Lock()


def trading_calendar(db_path) -> list[str]:
    """Distinct EQ session dates, ascending; cached per (path, mtime)."""
    path = Path(db_path)
    key = (str(path), path.stat().st_mtime)
    with _CAL_LOCK:
        hit = _CAL_CACHE.get(key)
        if hit is not None:
            return hit
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            try:
                rows = con.execute(
                    "SELECT DISTINCT date FROM bhav_eq WHERE series='EQ' ORDER BY date").fetchall()
            except sqlite3.OperationalError:  # table without a series column
                rows = con.execute("SELECT DISTINCT date FROM bhav_eq ORDER BY date").fetchall()
        finally:
            con.close()
        cal = [str(r[0])[:10] for r in rows if r[0]]
        if len(_CAL_CACHE) > 8:  # bounded: replay touches few DBs
            _CAL_CACHE.clear()
        _CAL_CACHE[key] = cal
        return cal


def chunk_bounds(calendar: list[str], date_str: str):
    """(chunk_start, chunk_end, start_idx, end_idx, scan_end_date) for a date."""
    if not calendar:
        raise ValueError("empty trading calendar")
    idx = bisect.bisect_right(calendar, date_str) - 1
    idx = max(0, min(len(calendar) - 1, idx))
    start_idx = (idx // CHUNK_SESSIONS) * CHUNK_SESSIONS
    end_idx = min(start_idx + CHUNK_SESSIONS - 1, len(calendar) - 1)
    scan_end_idx = min(end_idx + BUFFER_SESSIONS, len(calendar) - 1)
    return (calendar[start_idx], calendar[end_idx], start_idx, end_idx,
            calendar[scan_end_idx])


def _load_panel_upto(db_path, scan_end_date: str) -> pd.DataFrame:
    """EQ rows with date <= scan_end_date plus a per-symbol tail buffer.

    Episodes resolve at most BUFFER_SESSIONS *symbol rows* after their start
    row, and suspended/illiquid symbols can span years per row -- a market-date
    cut alone would clip them (SUPREMEINF 2020-03 forming resolved 2021-11).
    The tail keeps the next BUFFER_SESSIONS rows per symbol so every event
    starting on/before scan_end resolves exactly like the full scan; served
    dates still stop at the chunk (no lookahead in enrichment).
    """
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(bhav_eq)")}
        series = " AND series='EQ'" if "series" in cols else ""
        panel = pd.read_sql_query(
            f"SELECT * FROM bhav_eq WHERE date<=?{series}", con,
            params=(scan_end_date,), parse_dates=["date"])
        frames = [panel]
        symbols = panel["symbol"].dropna().unique() if "symbol" in panel else []
        for symbol in symbols:
            frames.append(pd.read_sql_query(
                f"SELECT * FROM bhav_eq WHERE symbol=?{series} AND date>? "
                "ORDER BY date LIMIT ?", con,
                params=(symbol, scan_end_date, BUFFER_SESSIONS),
                parse_dates=["date"]))
        panel = pd.concat(frames, ignore_index=True) if len(frames) > 1 else panel
    finally:
        con.close()
    return panel


def _rs_context(panel: pd.DataFrame):
    """rs_at(day) closure identical to build_timeline's (no lookahead)."""
    pivot = panel.pivot_table(index="date", columns="symbol", values="close", aggfunc="last")
    ret20 = pivot / pivot.shift(20) - 1
    cache: dict[str, dict] = {}

    def rs_at(day: str):
        if day not in cache:
            ts = pd.to_datetime(day)
            row = (ret20.loc[:ts].iloc[-1].dropna()
                   if (ret20.index <= ts).any() else pd.Series(dtype=float))
            cache[day] = (row.rank(pct=True) * 100).round(4).to_dict()
        return cache[day]

    return rs_at


_METRIC_KEYS = ("locks_in_10", "gain10_pct", "gain20_pct", "up_streak",
                "vol_ratio", "median_turnover_lacs", "net_rr", "fraction_along",
                "breakout_clearance_pct", "delivery_trigger_pct", "close_location")


def _enrich(raw: dict, group: pd.DataFrame, idx: int, rs_at,
            weekly: pd.Series, weekly_sma: pd.Series) -> dict:
    """Field-for-field same enrichment as build_timeline (mutates raw)."""
    day = raw["date"]
    window = group.iloc[max(0, idx - 249):idx + 1]
    rs = rs_at(day).get(raw["symbol"])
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
            "filter_metrics": {k: fv["metrics"].get(k) for k in _METRIC_KEYS},
        })
        raw["filter_actual"] = _actual_filter(group, raw, idx)
    return raw


def compute_chunk(db_path, chunk_start: str, chunk_end: str) -> list[dict]:
    """Enriched events whose visibility window intersects [chunk_start, chunk_end]."""
    calendar = trading_calendar(db_path)
    if not calendar:
        return []
    _, _, _, _, scan_end = chunk_bounds(calendar, chunk_end)
    panel = _load_panel_upto(db_path, scan_end)
    if panel.empty:
        return []
    rs_at = _rs_context(panel)
    events: list[dict] = []
    for _, group in panel.groupby("symbol", sort=True):
        group = group.sort_values("date").reset_index(drop=True)
        weekly, weekly_sma = _weekly_lookup(group)
        day_index = {_d(v): i for i, v in enumerate(group["date"])}
        for raw in scan_symbol(group):
            if not (raw["from_date"] <= chunk_end and raw["to_date"] >= chunk_start):
                continue
            idx = day_index.get(raw["date"])
            if idx is None:
                continue
            events.append(_enrich(raw, group, idx, rs_at, weekly, weekly_sma))
    events.sort(key=lambda e: (e["date"], e["symbol"], e["pattern"], e["state"]))
    return events


# --- chunk cache ------------------------------------------------------
_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS chunks(start_date TEXT, end_date TEXT, version TEXT,
  payload_json TEXT, computed_at TEXT, PRIMARY KEY(start_date,end_date,version));
"""


def _cache_get(chunks_db, chunk_start: str, chunk_end: str, version: str):
    path = Path(chunks_db)
    if not path.is_file():
        return None
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            row = con.execute(
                "SELECT payload_json FROM chunks WHERE start_date=? AND end_date=? AND version=?",
                (chunk_start, chunk_end, version)).fetchone()
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        return None
    if row is None:
        return None
    try:
        return json.loads(row[0])
    except (TypeError, ValueError):
        return None


def _cache_put(chunks_db, chunk_start: str, chunk_end: str, version: str,
               events: list[dict]) -> None:
    path = Path(chunks_db)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(events, separators=(",", ":"))
    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(path)
    try:
        con.executescript(_SCHEMA)
        con.execute("INSERT OR REPLACE INTO meta VALUES('version',?)", (version,))
        con.execute("INSERT OR REPLACE INTO chunks VALUES(?,?,?,?,?)",
                    (chunk_start, chunk_end, version, payload, now))
        con.commit()
    finally:
        con.close()


def get_chunk_events(db_path, chunks_db_path, date_str: str,
                     version: str = CACHE_VERSION):
    """(events visible at date, generated_to, chunk_start, chunk_end) or None.

    ``generated_to`` is the calendar's last date (data-through contract used by
    the timeline endpoint); the chunk bounds travel separately.
    """
    calendar = trading_calendar(db_path)
    if not calendar or date_str < calendar[0] or date_str > calendar[-1]:
        return None
    chunk_start, chunk_end, _, _, _ = chunk_bounds(calendar, date_str)
    events = _cache_get(chunks_db_path, chunk_start, chunk_end, version)
    if events is None:
        with _COMPUTE_LOCK:  # double-checked: no duplicate parallel compute
            events = _cache_get(chunks_db_path, chunk_start, chunk_end, version)
            if events is None:
                events = compute_chunk(db_path, chunk_start, chunk_end)
                _cache_put(chunks_db_path, chunk_start, chunk_end, version, events)
    visible = [e for e in events
               if e.get("from_date", "") <= date_str <= e.get("to_date", "")]
    return visible, calendar[-1], chunk_start, chunk_end
