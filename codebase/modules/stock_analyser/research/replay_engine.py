"""Server-side replay engine (phase 1): pure ports of the JS replay math.

Single source of truth for position state, charges and sizing. The frontend
renders these results; it must not recompute them. Mirrors
codebase/frontend/stock_paper/paper_replay.js exactly (fixtures in
tests/test_replay_engine.py lock the behaviour).
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

REPLAY_BASE = 50000.0
REPLAY_SLEEVES = 3
TIME_STOP_SESSIONS = 15
TARIFF_PCT = 0.46


def _num(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def roundtrip_cost(notional) -> float:
    """STT 20 + stamp 1.5 + exchange 0.65 + SEBI 0.01 + slippage 5 bps
    + impact 8bps*(0.5+0.5*sqrt(n/1e7)) + flat DP 15."""
    n = _num(notional) or 0.0
    if n <= 0:
        return 0.0
    cost = (n * 20 / 10000 + n * 1.5 / 10000 + n * 0.65 / 10000
            + n * 0.01 / 10000 + n * 5 / 10000
            + n * 8 / 10000 * (0.5 + 0.5 * math.sqrt(n / 1e7)) + 15)
    return round(cost, 2)


def risk_capped_qty(sleeve, entry, invalidation,
                    base: float = REPLAY_BASE) -> int:
    """1%-risk cap (MANUAL_STRATEGY §3); whole shares."""
    entry_n = _num(entry)
    stop = (entry_n - (_num(invalidation) or 0)) if entry_n is not None else 0
    sleeve_qty = math.floor((_num(sleeve) or 0) / entry_n) if entry_n and entry_n > 0 else 0
    risk_budget = 0.01 * base
    risk_qty = math.floor(risk_budget / stop) if stop and stop > 0 else sleeve_qty
    return max(0, min(sleeve_qty, risk_qty))


def _pending() -> dict:
    return {"status": "PENDING_ENTRY", "now_date": None, "now_price": None,
            "gross": None, "net": None, "dist_inv": None, "dist_target": None,
            "exit": None, "sessions_held": 0}


def replay_actions(positions: list[dict], booked: dict, bars_by_symbol: dict,
                   cursor_date, calendar: list[str],
                   replaced_for=(), replace_retry: dict | None = None,
                   sleeves: int = REPLAY_SLEEVES,
                   base: float = REPLAY_BASE) -> dict:
    """Decide which closed positions to replace and which free slots to fill.

    Mirrors the JS maybebReplace/maybeAutoEnter rules: one retry on the session
    after an exit, no retry once a newer position occupies the slot, slots
    capped at ``sleeves``. The frontend only executes the returned actions.
    """
    cursor = str(cursor_date or "")[:10]
    cursor_idx = calendar.index(cursor) if calendar and cursor in calendar else -1
    alloc = base / sleeves
    replaced = set(replaced_for or [])
    retry = dict(replace_retry or {})
    closed_list = ["TARGET_HIT", "INVALIDATED", "TIME_STOP", "BOOKED"]
    views = []
    for p in positions:
        sym = str(p.get("symbol") or "").upper()
        res = compute_position(p, bars_by_symbol.get(sym) or [], cursor)
        book = (booked or {}).get(p.get("symbol")) or (booked or {}).get(sym)
        booked_active = bool(book and cursor >= str(book.get("date") or "")[:10])
        status = "BOOKED" if booked_active else res["status"]
        exit_price = (_num(book.get("price")) if booked_active
                      else (res["exit"]["price"] if res["exit"] else res["now_price"]))
        exit_date = str(book.get("date") if booked_active
                        else (res["exit"]["date"] if res["exit"] else cursor))[:10]
        views.append({"p": p, "status": status, "exit_date": exit_date,
                      "exit_price": exit_price, "res": res})
    closed = []
    for v in views:
        if v["status"] not in closed_list:
            continue
        p = v["p"]
        key = f"{p.get('_slot', 0)}|{p.get('symbol')}|{v['exit_date']}"
        retry_flag = False
        if key in replaced:
            tries = int(retry.get(key, 0) or 0)
            exit_idx = calendar.index(v["exit_date"]) if v["exit_date"] in calendar else -1
            newer = any(x is not p and (x.get("_slot") or 0) == (p.get("_slot") or 0)
                        and ((x.get("_takenAtIdx") if x.get("_takenAtIdx") is not None else -1)
                             >= exit_idx)
                        for x in positions)
            if tries >= 1 or exit_idx < 0 or cursor_idx <= exit_idx or newer:
                continue
            retry[key] = tries + 1
            retry_flag = True
        old_entry = _num(p.get("entry_price")) or 0.0
        old_qty = int(_num(p.get("_qty")) or (math.floor(alloc / old_entry) if old_entry else 0))
        realized = ((old_qty * (v["exit_price"] - old_entry)
                     - roundtrip_cost(old_qty * old_entry))
                    if v["exit_price"] is not None and old_entry else 0.0)
        closed.append({"index": positions.index(p), "slot": p.get("_slot") or 0,
                       "symbol": p.get("symbol"), "exit_date": v["exit_date"],
                       "exit_price": v["exit_price"], "status": v["status"],
                       "sleeve": round(max(0.0, (_num(p.get("_sleeve")) or alloc) + realized), 2),
                       "key": key, "retry": retry_flag})
    active_slots = sorted({(v["p"].get("_slot") or 0) for v in views
                           if v["status"] not in closed_list})
    pending = {a["slot"] for a in closed}
    free = [s for s in range(sleeves) if s not in active_slots and s not in pending]
    return {"closed": closed, "free_slots": free, "active_slots": active_slots,
            "alloc": round(alloc, 2),
            "replaced_for": sorted(replaced), "replace_retry": retry}


def _trading_days(entry_day, end_day, calendar) -> int | None:
    if not calendar or not entry_day or not end_day:
        return None
    try:
        a = calendar.index(str(entry_day)[:10])
        b = calendar.index(str(end_day)[:10])
    except ValueError:
        return None
    return max(0, b - a)


def replay_view(positions: list[dict], booked: dict, bars_by_symbol: dict,
                cursor_date, calendar: list[str] | None = None,
                base: float = REPLAY_BASE, sleeves: int = REPLAY_SLEEVES) -> dict:
    """Whole-cursor view model: table rows, outcomes, charges/MTM, capital.

    The frontend paints this result; it must not recompute any of it.
    """
    rows: list[dict] = []
    outcomes: dict[str, int] = {}
    charges_total = 0.0
    mtm_total = 0.0
    alloc = base / sleeves
    for p in positions:
        sym = str(p.get("symbol") or "").upper()
        res = compute_position(p, bars_by_symbol.get(sym) or [], cursor_date)
        book = (booked or {}).get(p.get("symbol")) or (booked or {}).get(sym)
        status = "BOOKED" if book else res["status"]
        outcomes[status] = outcomes.get(status, 0) + 1
        entry = _num(p.get("entry_price")) or 0.0
        inv = _num(p.get("invalidation")) or 0.0
        target = _num(p.get("target")) or 0.0
        mark = _num(book.get("price")) if book else res["now_price"]
        entered = bool(cursor_date) and str(p.get("entry_date") or "")[:10] <= str(cursor_date)[:10]
        qty = int(_num(p.get("_qty")) or 0)
        if not qty and entered and entry > 0:
            qty = risk_capped_qty(_num(p.get("_sleeve")) or alloc, entry, inv)
        gross = ((mark / entry - 1) * 100 if book and entry and mark else res["gross"])
        net = None if gross is None else gross - TARIFF_PCT
        charges = roundtrip_cost(qty * entry) if entered and qty and entry else 0.0
        if status != "PENDING_ENTRY":
            charges_total += charges
            if qty and mark:
                mtm_total += qty * (mark - entry)
        if status == "TARGET_HIT":
            pct_target = 100.0
        elif status == "INVALIDATED":
            pct_target = 0.0
        elif mark and target > entry:
            pct_target = max(0.0, min(100.0, (mark - entry) / (target - entry) * 100))
        else:
            pct_target = 0.0
        end_day = (book.get("date") if book
                   else (res["exit"]["date"] if res["exit"] else cursor_date))
        rows.append({
            "symbol": p.get("symbol"), "pattern": p.get("pattern"),
            "entry_date": p.get("entry_date"), "entry_price": p.get("entry_price"),
            "status": status, "now_date": (book.get("date") if book else res["now_date"]),
            "now_price": mark, "gross": gross, "net": net,
            "dist_inv": res["dist_inv"], "dist_target": res["dist_target"],
            "days": _trading_days(p.get("entry_date"), end_day, calendar),
            "qty": qty, "value_now": round(qty * mark, 2) if qty and mark else 0.0,
            "charges": charges, "pct_target": round(pct_target, 1),
            "can_book": status == "OPEN" and not book,
        })
    return {"rows": rows, "outcomes": outcomes,
            "charges_total": round(charges_total, 2), "mtm_total": round(mtm_total, 2),
            "capital_now": round(base + mtm_total - charges_total, 2),
            "cursor": str(cursor_date or "")[:10]}


def compute_position(pos: dict, bars: list[dict], cursor_date) -> dict:
    """Position state at a cursor date, mirroring manual_journal exits."""
    cursor = str(cursor_date or "")[:10]
    entry_date = str(pos.get("entry_date") or "")[:10]
    entry = _num(pos.get("entry_price"))
    inv = _num(pos.get("invalidation"))
    target = _num(pos.get("target"))
    if not cursor or not entry_date or entry is None or entry <= 0:
        return _pending()
    upto = [b for b in (bars or []) if str(b.get("date") or "")[:10] <= cursor]
    if not upto or cursor < entry_date:
        return _pending()
    entry_idx = next((i for i, b in enumerate(upto)
                      if str(b.get("date") or "")[:10] == entry_date), -1)
    if entry_idx < 0:
        return _pending()
    exit_: dict | None = None
    for i in range(entry_idx, len(upto)):
        bar = upto[i]
        held = i - entry_idx + 1
        open_n, high_n, close_n = (_num(bar.get("open")), _num(bar.get("high")),
                                  _num(bar.get("close")))
        if inv is not None and open_n is not None and open_n < inv:
            exit_ = {"date": bar.get("date"), "price": open_n, "reason": "gap_invalidation"}
        elif target is not None and open_n is not None and open_n >= target:
            exit_ = {"date": bar.get("date"), "price": open_n, "reason": "gap_target"}
        elif target is not None and high_n is not None and high_n >= target:
            exit_ = {"date": bar.get("date"), "price": target, "reason": "target"}
        elif inv is not None and close_n is not None and close_n < inv:
            exit_ = {"date": bar.get("date"), "price": close_n, "reason": "invalidation"}
        elif held >= TIME_STOP_SESSIONS:
            exit_ = {"date": bar.get("date"), "price": close_n, "reason": "time_stop"}
        if exit_:
            break
    last = upto[-1]
    price = _num(exit_["price"]) if exit_ else _num(last.get("close"))
    if exit_:
        reason = exit_["reason"]
        status = ("TARGET_HIT" if reason in ("target", "gap_target")
                  else "TIME_STOP" if reason == "time_stop" else "INVALIDATED")
    else:
        status = "OPEN"
    gross = (price / entry - 1) * 100 if price else None
    return {
        "status": status,
        "now_date": str(exit_["date"] if exit_ else last.get("date"))[:10],
        "now_price": price,
        "gross": gross,
        "net": None if gross is None else gross - TARIFF_PCT,
        "dist_inv": (price - inv) / price * 100 if price and inv is not None else None,
        "dist_target": (target - price) / price * 100 if price and target is not None else None,
        "exit": exit_,
        "sessions_held": len(upto) - entry_idx,
    }


def _pattern_token(value) -> str:
    token = str(value or "").split("_")[0].strip().upper()
    return token if token.startswith("P") and token[1:].isdigit() else ""


def replay_export(positions: list[dict], booked: dict, bars_by_symbol: dict,
                  fwd_history: dict, calendar: list[str],
                  from_session: int, to_session: int, patterns,
                  universe: str = "all", include_ohlcv: bool = False,
                  x_pct: float = 5.0, base: float = REPLAY_BASE,
                  sleeves: int = REPLAY_SLEEVES,
                  generated_at: str | None = None) -> dict:
    """The replay export payload (JSON-able); the frontend only downloads it."""
    enabled = sorted({t for t in (_pattern_token(p) for p in (patterns or [])) if t})
    window = list(calendar[max(0, int(from_session) - 1):max(0, int(to_session))])
    start_date = window[0] if window else ""
    end_date = window[-1] if window else ""
    alloc = base / sleeves
    trades = []
    for p in positions:
        day = str(p.get("entry_date") or "")[:10]
        if not (start_date and start_date <= day <= end_date):
            continue
        if enabled and _pattern_token(p.get("pattern")) not in enabled:
            continue
        sym = str(p.get("symbol") or "").upper()
        res = compute_position(p, bars_by_symbol.get(sym) or [], end_date)
        book = (booked or {}).get(p.get("symbol")) or (booked or {}).get(sym)
        booked_active = bool(book and end_date >= str(book.get("date") or "")[:10])
        exit_price = (_num(book.get("price")) if booked_active
                      else (res["exit"]["price"] if res["exit"] else res["now_price"]))
        exit_date = (str(book.get("date"))[:10] if booked_active
                     else (str(res["exit"]["date"])[:10] if res["exit"] else None))
        entry = _num(p.get("entry_price")) or 0.0
        qty = int(_num(p.get("_qty")) or 0)
        if not qty and entry > 0 and day <= end_date:
            qty = risk_capped_qty(_num(p.get("_sleeve")) or alloc, entry,
                                  _num(p.get("invalidation")) or 0)
        pnl = (round(qty * (exit_price - entry) - roundtrip_cost(qty * entry))
               if qty and exit_price is not None and entry else None)
        trades.append({
            "symbol": p.get("symbol"), "pattern": p.get("pattern"),
            "trigger_date": str(p.get("trigger_date") or "")[:10],
            "entry_date": day, "entry_price": p.get("entry_price"),
            "status": "BOOKED" if booked_active else res["status"],
            "exit_date": exit_date,
            "exit_reason": ("booked" if booked_active
                            else (res["exit"]["reason"] if res["exit"] else "")),
            "exit_price": exit_price, "pnl": pnl})
    la_meta, steps = [], []
    for day in window:
        items = []
        for i in (fwd_history or {}).get(day, []):
            trig = str(i.get("trigger_date") or "")[:10]
            la_meta.append((str(i.get("symbol") or "").upper(), trig))
            items.append({"symbol": i.get("symbol"), "gain_pct": i.get("gain_pct")})
        steps.append({"session": calendar.index(day) + 1, "date": day,
                      "lookahead": items})
    payload = {
        "generated_at": generated_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": {"start": start_date, "end": end_date,
                   "from_session": int(from_session), "to_session": int(to_session)},
        "patterns": enabled, "universe": universe,
        "definitions": {
            "lookahead": ("A deliberately forward-looking research list: for each step, the "
                          "candidates that, in hindsight, reached X% within 5 sessions. It must "
                          "never drive entries."),
            "relationship": ("Per step: lookahead lists the hindsight winners with gain/entry "
                             "details. It is recomputed per step as the cursor moves."),
            "ohlcv": ("Raw bhav OHLCV. lookahead_bars groups bars under each ticker; each bars "
                      "table holds the previous 4 sessions plus the trigger session, ascending by "
                      "date (positional, no date column), with turnover and delivery. LOOKAHEAD "
                      "research only, never for entries."),
        },
        "trades": trades, "steps": steps,
    }
    if include_ohlcv:
        grouped: dict[str, dict[str, dict]] = {}
        for sym, trig in la_meta:
            rows = bars_by_symbol.get(sym) or []
            idx = next((k for k, b in enumerate(rows)
                        if str(b.get("date") or "")[:10] >= trig), -1)
            if idx < 0:
                continue
            bucket = grouped.setdefault(sym, {})
            for b in rows[max(0, idx - 4):idx + 1]:
                bucket[str(b.get("date"))[:10]] = {
                    "open": b.get("open"), "high": b.get("high"), "low": b.get("low"),
                    "close": b.get("close"), "qty": b.get("qty"),
                    "turnover": b.get("turnover"), "delivery": b.get("delivery")}
        payload["lookahead_bars"] = [
            {"symbol": sym, "bars": [v for _, v in sorted(days.items())]}
            for sym, days in sorted(grouped.items())]
    return payload
