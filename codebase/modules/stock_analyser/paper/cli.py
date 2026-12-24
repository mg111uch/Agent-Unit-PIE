"""User CLI for the paper league. Run from the workspace root (`$PIE_ROOT`):

  conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py trees
  conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py portfolio [--tree T1/batch3]
  conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py backfill [--universe MY_UNIVERSE_200]
  conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py next
   conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py promote --run <rid> --policy <name>
   conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py launch --run <rid> --policy <name>  # staggered cohort (keeps other ACTIVE trees)
  conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py migrate --from A --to B

trees: list policy trees (ACTIVE/DEMOTING; DEAD hidden). portfolio: one tree's
subtrees (default: newest non-DEAD). next: step non-DEAD trees. promote: new
tree from a COMPLETE run's top-3 PAPER_READY (run-gated).
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

WS = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(WS / "codebase"))
sys.path.insert(0, str(WS))

LEAGUE = ["ml_ridge_rel_t5~top_n8",
          "ml_ridge_rel_t3~hold12~features13~hold12",
          "ml_ridge_rel_t3~hold12~features13",
          "ml_ridge_rel_t3~hold12~features13~hold12~top_n4"]


def _pct(x: float, base: float) -> str:
    return f"{100 * x / base:+.2f}%" if base else "+0.00%"


def _hold_days(t_in: str, as_of: str) -> str:
    """Calendar days held: as_of - t_in (YYYY-MM-DD). '-' when unparseable."""
    try:
        from datetime import date
        d0 = date.fromisoformat((t_in or "")[:10])
        d1 = date.fromisoformat((as_of or "")[:10])
        return str(max(0, (d1 - d0).days))
    except Exception:
        return "-"


def _closes(symbols: List[str], db_path: str | None, n: int = 2) -> Dict[str, list]:
    from modules.stock_analyser.data.store import query_equity
    out = {}
    for s in symbols:
        rows = query_equity(f"NSE:{s}", "1D", db_path=db_path)
        if rows:
            out[s] = rows[-n:]
    return out


def cmp_price_guard(cmp_px, last_close, max_dev: float = 0.15) -> bool:
    """True when a CMP mark is too far from the last closed bar to trust.

    Guards against stale/adjusted/mismapped live prices overriding history;
    guarded marks are recorded as stale-guarded and never count as live.
    """
    try:
        cmp_px, last_close = float(cmp_px), float(last_close)
    except (TypeError, ValueError):
        return True
    if not last_close or not cmp_px:
        return True
    return abs(cmp_px / last_close - 1) > max_dev


def portfolio(trees: List[str], db_path: str | None = None,
              use_live: bool = False, tree_id: str | None = None,
              offline: bool = False) -> Dict[str, Any]:
    from modules.stock_analyser.data.store import connect, ensure_schema
    from modules.stock_analyser.config import load_capital
    ensure_schema(db_path)
    cap = load_capital()
    base = float(cap.get("capital", 50000))
    con = connect(db_path)
    try:
        syms = {r[0] for r in con.execute(
            "SELECT DISTINCT symbol FROM paper_trades WHERE strategy IN (%s)"
            % ",".join("?" * len(trees)), trees).fetchall()}
        if syms and not use_live and not offline:
            try:  # default: refresh stale bars so portfolio is never CMP-cache-stale
                from datetime import date as _d
                from modules.stock_analyser.data.store import query_equity as _q
                stale = True
                for _s in sorted(syms):
                    _rows = _q(f"NSE:{_s}", "1D", db_path=db_path)
                    if _rows and _rows[-1]["ts"][:10] >= _d.today().isoformat():
                        continue
                    stale = True
                    break
                else:
                    stale = False
                if stale:
                    from modules.stock_analyser.data.recorder import fetch_daily_history
                    fetch_daily_history(sorted(syms), span="1mo", timeframe="1D",
                                        db_path=db_path)
            except Exception:
                pass
        if use_live and syms:
            try:  # --live tops up daily bars so as_of advances (best-effort)
                from modules.stock_analyser.data.recorder import fetch_daily_history
                fetch_daily_history(sorted(syms), span="1mo", timeframe="1D",
                                    db_path=db_path)
            except Exception:
                pass
        px = _closes(sorted(syms), db_path)
        cmp_src: Dict[str, str] = {}
        applied: list[str] = []
        live_mode = "closed"
        try:
            from modules.stock_analyser.config import load_capital as _cap
            if bool(_cap().get("paper_use_cmp", True)) and syms:
                from modules.stock_analyser.data.live import get_cmps, save_cmps, load_cmps
                if offline:
                    fresh = load_cmps(sorted(syms), db_path)
                else:
                    fresh = get_cmps(sorted(syms))  # always try fresh first
                    if fresh:
                        save_cmps(fresh, db_path)
                    else:
                        fresh = load_cmps(sorted(syms), db_path)  # offline fallback
                for s, q in fresh.items():
                    if px.get(s) and q.get("px", 0) > 0:
                        bar_ts = str(px[s][-1].get("ts", ""))[:10]
                        q_ts = str(q.get("ts", ""))[:10]
                        # stale cache must never override fresher closed bars
                        if "cache" in str(q.get("source", "")) and q_ts and bar_ts \
                                and q_ts < bar_ts:
                            continue
                        last_close = float(px[s][-1].get("close") or 0)
                        if cmp_price_guard(q["px"], last_close):
                            cmp_src[s] = "stale-guarded"
                            continue
                        px[s][-1] = dict(px[s][-1], close=float(q["px"]))
                        cmp_src[s] = str(q.get("source", "?"))
                        applied.append(str(q.get("source", "")))
                live_mode = ("live" if any("cache" not in src for src in applied)
                             else "cache") if applied else "closed"
        except Exception:
            pass
        today = max((b[-1]["ts"][:10] for b in px.values()), default="")
        if not today:
            from modules.stock_analyser.data.store import connect as _c
            _con = _c(db_path)
            try:
                today = (_con.execute("SELECT MAX(ts) FROM equity_bars").fetchone()[0]
                         or "?")[:10]
            finally:
                _con.close()
        out = {"as_of": today, "trees": [], "cmp": cmp_src, "price_mode": live_mode,
               "tree_id": tree_id}
        for t in trees:
            t_out: Dict[str, Any] = {"strategy": t, "modes": {}}
            for mode in ("PAPER", "LIVE"):
                opened = con.execute(
                    "SELECT symbol,qty,px_in,t_in FROM paper_trades WHERE strategy=?"
                    " AND mode=? AND status='OPEN'", (t, mode)).fetchall()
                closed = con.execute(
                    "SELECT symbol,qty,px_in,px_out,net,t_in,t_out FROM paper_trades"
                    " WHERE strategy=? AND mode=? AND status='CLOSED'", (t, mode)).fetchall()
                pos, unreal, holding_tot = [], 0.0, 0.0
                for sym, qty, px_in, t_in in opened:
                    bars = px.get(sym, [])
                    last = bars[-1]["close"] if bars else px_in
                    u = qty * (last - px_in)
                    prev = bars[-2]["close"] if len(bars) > 1 else px_in
                    hold = qty * last
                    pos.append({"symbol": sym, "qty": int(qty), "entry": px_in,
                                "t_in": (t_in or "")[:10], "live": round(last, 1),
                                "hold_days": _hold_days(t_in, today),
                                "unreal": round(u, 1), "unreal_pct": _pct(u, qty * px_in),
                                "holding": round(hold, 0), "status": "OPEN"})
                    unreal += u
                    holding_tot += hold
                for sym, qty, px_in, px_out, net, t_in, tout in closed:
                    pos.append({"symbol": sym, "qty": int(qty), "entry": px_in,
                                "t_in": (t_in or "")[:10], "live": round(px_out or 0, 1),
                                "hold_days": _hold_days(t_in, tout),
                                "unreal": round(net or 0, 1),
                                "unreal_pct": _pct(net or 0, qty * px_in),
                                "holding": 0, "status": f"CLOSED@{(tout or '')[:10]}"})
                day = sum(r[4] for r in closed if (r[6] or "")[:10] == today)
                for sym, qty, px_in, t_in in opened:
                    bars = px.get(sym, [])
                    last = bars[-1]["close"] if bars else px_in
                    prev = bars[-2]["close"] if len(bars) > 1 else px_in
                    prev_ts = bars[-2]["ts"] if len(bars) > 1 else ""
                    # same-day buy: day move is (CMP - entry), not (CMP - prev close)
                    day_base = px_in if (prev_ts and (t_in or "")[:10] >= prev_ts[:10]) else prev
                    day += qty * (last - day_base)
                real = sum(r[4] or 0 for r in closed)
                tot = real + unreal
                from modules.stock_analyser.paper.trader import _settled_cash
                settled = _settled_cash(con, t, base,
                                        str(cap.get("settlement_mode", "T1_EPI")))
                t_out["modes"][mode] = {"positions": pos, "open": len(opened),
                    "closed_n": len(closed), "realized": round(real, 1),
                    "unrealized": round(unreal, 1), "holding": round(holding_tot, 0),
                    "settled": round(settled, 0),
                    "day_pnl": round(day, 1), "day_pct": _pct(day, base),
                    "overall": round(tot, 1), "overall_pct": _pct(tot, base)}
            out["trees"].append(t_out)
        rank = sorted(out["trees"],
                      key=lambda t: t["modes"]["PAPER"]["overall"]
                      + t["modes"]["LIVE"]["overall"], reverse=True)
        out["leader"] = rank[0]["strategy"] if rank else None
        return out
    finally:
        con.close()


def _table(rows: List[List[str]]) -> List[str]:
    """Minimal ASCII table, stdlib only. First row = header."""
    if not rows:
        return []
    w = [0] * len(rows[0])
    for r in rows:
        for i, c in enumerate(r):
            w[i] = max(w[i], len(c))
    sep = "+" + "+".join("-" * (x + 2) for x in w) + "+"
    out = [sep]
    for ri, r in enumerate(rows):
        out.append("| " + " | ".join(c.ljust(w[i]) for i, c in enumerate(r)) + " |")
        if ri == 0:
            out.append(sep)
    out.append(sep)
    return out


def print_portfolio(p: Dict[str, Any]) -> None:
    cmp = p.get("cmp") or {}
    mode = p.get("price_mode", "closed")
    tag = (f" +CMP({len(cmp)} live)" if mode == "live"
           else f" +CMP-cache({len(cmp)})" if mode == "cache"
           else " (closed bars)")
    print(f"PORTFOLIO as of {p['as_of']}{tag} (base Rs50000/tree)")
    if p.get("tree_id"):
        print(f"TREE {p['tree_id']}")
    for t in p["trees"]:
        print(f"== {t['strategy']}")
        for mode, m in t["modes"].items():
            if mode == "LIVE" and not m["open"] and not m["closed_n"]:
                continue  # live twin exists only for the promoted tree(s)
            print(f"  [{mode}] day {m['day_pnl']:+.0f} ({m['day_pct']})"
                  f"  holding Rs{m['holding']:.0f} [{m['unrealized']:+.0f} ({m['overall_pct']})]"
                  f"  realized {m['realized']:+.0f} unreal {m['unrealized']:+.0f}"
                  f"  settled cash Rs{m['settled']:.0f}")
            if not m["positions"]:
                print("    (no open positions)")
                continue
            rows = [["Symbol", "Qty", "Entry", "Since", "Hold Days", "Live", "Unreal", "Holding", "Status"]]
            for q in m["positions"]:
                rows.append([str(q["symbol"]), str(q["qty"]), f"{q['entry']:.2f}",
                             str(q["t_in"]), str(q.get("hold_days", "-")), f"{q['live']:.1f}",
                             f"{q['unreal']:+.0f} ({q['unreal_pct']})",
                             f"{q['holding']:.0f}", str(q["status"])])
            for line in _table(rows):
                print(f"    {line}")
    print(f"LEADER: {p.get('leader')}")


def migrate(from_tree: str, to_tree: str, db_path: str | None = None) -> Dict[str, Any]:
    """Rotation plan: sell old OPEN at CMP (EPI → proceeds today, T1 → tomorrow),
    release new-tree PENDING against settled cash. Read-only."""
    from modules.stock_analyser.data.store import connect, ensure_schema
    from modules.stock_analyser.config import load_capital
    from modules.stock_analyser.paper.trader import report
    ensure_schema(db_path)
    cap = load_capital()
    epi = str(cap.get("settlement_mode", "T1_EPI")) == "T1_EPI"
    con = connect(db_path)
    try:
        old = con.execute("SELECT symbol,qty,px_in FROM paper_trades WHERE strategy=?"
                          " AND status='OPEN'", (from_tree,)).fetchall()
        new = con.execute("SELECT symbol,signal_ts FROM paper_orders WHERE strategy=?"
                          " AND status='PENDING'", (to_tree,)).fetchall()
    finally:
        con.close()
    syms = sorted({r[0] for r in old} | {r[0] for r in new})
    cmps: Dict[str, Dict] = {}
    try:
        from modules.stock_analyser.data.live import get_cmps, load_cmps
        cmps = get_cmps(syms) or load_cmps(syms, db_path)
    except Exception:
        cmps = {}
    sells, proceeds = [], 0.0
    for sym, qty, px_in in old:
        px = (cmps.get(sym) or {}).get("px", px_in)
        sells.append({"symbol": sym, "qty": int(qty), "px": round(px, 1),
                      "proceeds": round(qty * px, 0),
                      "avail": "today (EPI)" if epi else "T+1"})
        proceeds += qty * px
    rep = report(to_tree, db_path=db_path)
    rows = [["Symbol", "Qty", "Sell@CMP", "Proceeds", "Avail"]]
    for s in sells:
        rows.append([s["symbol"], str(s["qty"]), f"{s['px']:.1f}",
                     f"{s['proceeds']:.0f}", s["avail"]])
    print(f"MIGRATE {from_tree} -> {to_tree} ({cap.get('settlement_mode')})")
    for line in _table(rows):
        print(f"  {line}")
    print(f"  sell proceeds Rs{proceeds:.0f} | {to_tree} settled cash Rs{rep.get('settled_cash')}"
          f" | pending: {', '.join(r[0] for r in new) or '—'}")
    return {"from": from_tree, "to": to_tree, "sells": sells,
            "proceeds": round(proceeds, 0), "new_settled": rep.get("settled_cash"),
            "new_pending": [r[0] for r in new]}


def cmd_trees(db_path: str | None = None) -> None:
    from modules.stock_analyser.paper.trees import list_trees, members
    from modules.stock_analyser.data.store import connect
    trees = list_trees(db_path)
    if not trees:
        print("(no trees — using legacy flat league)")
        return
    rows = [["Tree", "Policy", "Run", "Status", "Subtrees", "Open", "Holding", "Age(d)"]]
    con = connect(db_path)
    try:
        from datetime import date as _dd
        for t in trees:
            syms = members(t["tree_id"], db_path)
            n_open, hold = 0, 0.0
            if syms:
                q = ",".join("?" * len(syms))
                for sym, qty, px_in in con.execute(
                        f"SELECT symbol,qty,px_in FROM paper_trades WHERE strategy IN ({q})"
                        " AND status='OPEN'", syms).fetchall():
                    n_open += 1
                    hold += (qty or 0) * (px_in or 0)
            rows.append([t["tree_id"], t["policy"] or "-", (t["run_id"] or "-")[:18],
                         t["status"], str(len(syms)), str(n_open), f"{hold:.0f}",
                         _hold_days(t["created_at"] or "", _dd.today().isoformat())])
    finally:
        con.close()
    for line in _table(rows):
        print(line)


def cmd_promote(run_id: str, policy: str, db_path: str | None = None) -> Dict[str, Any]:
    """Run-gated promotion: COMPLETE run -> new tree of top-3 PAPER_READY by oos_net."""
    import json
    from modules.stock_analyser.data.store import connect, ensure_schema
    from modules.stock_analyser.paper.trees import create_tree
    ensure_schema(db_path)
    con = connect(db_path)
    try:
        r = con.execute("SELECT status FROM research_runs WHERE id=?", (run_id,)).fetchone()
        if not r:
            print(f"REFUSE unknown run {run_id}")
            return {"error": "unknown run"}
        if r[0] != "COMPLETE":
            print(f"REFUSE run {run_id} status {r[0]} (need COMPLETE)")
            return {"error": f"run {r[0]}"}
        rows = con.execute("SELECT strategy_json,oos_net,avg_net FROM research_candidates"
                           " WHERE run_id=? AND verdict='PAPER_READY'", (run_id,)).fetchall()
    finally:
        con.close()
    cands = []
    for sj, oos, avg in rows:
        try:
            cands.append((json.loads(sj).get("name", "?"), oos, avg))
        except Exception:
            continue
    cands.sort(key=lambda c: ((c[1] if c[1] is not None else -1e18),
                              (c[2] if c[2] is not None else -1e18)), reverse=True)
    top = [c[0] for c in cands[:3]]
    if not top:
        print(f"REFUSE run {run_id} has no PAPER_READY")
        return {"error": "no paper_ready"}
    out = create_tree(policy, run_id, top, db_path)
    print(f"NEW TREE {out['tree_id']} from {run_id}: {', '.join(top)}")
    return out


def cmd_launch(run_id: str, policy: str, db_path: str | None = None) -> Dict[str, Any]:
    """Staggered cohort: COMPLETE run -> new ACTIVE tree of top 1-3 PAPER_READY
    by oos_net, WITHOUT demoting other ACTIVE trees. Refuses when the top
    picks are already live (ledger is keyed by strategy name)."""
    import json
    from modules.stock_analyser.data.store import connect, ensure_schema
    from modules.stock_analyser.paper.trees import launch_cohort
    ensure_schema(db_path)
    con = connect(db_path)
    try:
        r = con.execute("SELECT status FROM research_runs WHERE id=?", (run_id,)).fetchone()
        if not r:
            print(f"REFUSE unknown run {run_id}")
            return {"error": "unknown run"}
        if r[0] != "COMPLETE":
            print(f"REFUSE run {run_id} status {r[0]} (need COMPLETE)")
            return {"error": f"run {r[0]}"}
        rows = con.execute("SELECT strategy_json,oos_net,avg_net FROM research_candidates"
                           " WHERE run_id=? AND verdict='PAPER_READY'", (run_id,)).fetchall()
    finally:
        con.close()
    cands = []
    for sj, oos, avg in rows:
        try:
            cands.append((json.loads(sj).get("name", "?"), oos, avg))
        except Exception:
            continue
    cands.sort(key=lambda c: ((c[1] if c[1] is not None else -1e18),
                              (c[2] if c[2] is not None else -1e18)), reverse=True)
    top = [c[0] for c in cands[:3]]
    if not top:
        print(f"REFUSE run {run_id} has no PAPER_READY")
        return {"error": "no paper_ready"}
    out = launch_cohort(policy, run_id, top, db_path)
    if "error" in out:
        print(f"REFUSE {out['error']}")
    else:
        print(f"NEW COHORT {out['tree_id']} from {run_id}: {', '.join(top)}")
    return out


def resolve_tree(sel: str | None, db_path: str | None = None) -> tuple:
    """Tree selector -> (tree_id, member strategies). Default: newest non-DEAD."""
    from modules.stock_analyser.paper.trees import default_tree, members, list_trees
    if sel:
        for t in list_trees(db_path, include_dead=True):
            if t["tree_id"] == sel or t["tree_id"].endswith(f"/{sel}"):
                return t["tree_id"], members(t["tree_id"], db_path)
        print(f"WARN unknown tree {sel}")
        return sel, []
    d = default_tree(db_path)
    if d:
        return d["tree_id"], members(d["tree_id"], db_path)
    return None, list(LEAGUE)  # pre-bootstrap fallback


def next_day(trees: List[str] | None = None, db_path: str | None = None) -> Dict[str, Any]:
    """Step non-DEAD trees; sweep DEMOTING-flat trees to DEAD."""
    import json
    import sqlite3
    from modules.stock_analyser.data.universe import resolve_universe
    from modules.stock_analyser.paper.league import step_all
    from modules.stock_analyser.paper.trees import live_strategies, sweep_dead
    if not trees:
        trees = live_strategies(db_path) or list(LEAGUE)
    db = sqlite3.connect("data/market.db")
    strats = []
    for n in trees:
        row = db.execute("select strategy_json from research_candidates"
                         " where json_extract(strategy_json,'$.name')=?", (n,)).fetchone()
        if not row:
            print(f"WARN unknown tree {n}")
            continue
        d = json.loads(row[0])
        d.get("meta", {}).pop("reject_reason", None)
        d.get("meta", {}).pop("oos_seal", None)
        strats.append(d)
    db.close()
    out = step_all(strats, resolve_universe("MY_UNIVERSE_200"), db_path=db_path)
    for name, r in out["trees"].items():
        print(f"== {name}: {r.get('status')}")
        for a in r.get("actions", []):
            if a.startswith(("SIGNAL", "FILL", "CLOSE", "RETIRED", "SKIP")):
                print(f"   {a}")
    try:  # staggered cohorts: 21-day clock -> DEMOTING (exit-only)
        from modules.stock_analyser.config import load_capital as _ccap
        from modules.stock_analyser.paper.trees import retire_expired
        window = int((_ccap().get("cohort_window_days", 21)))
        for tid in retire_expired(window, db_path):
            print(f"RETIRED {tid} (window {window}d over — exit-only)")
    except Exception:
        pass
    for tid in sweep_dead(db_path):
        print(f"DEAD {tid} (flat — hidden from portfolio)")
    return out


def cmd_backfill(universe: str | None = None, symbols: List[str] | None = None,
                 span: str = "1mo", timeframe: str = "1D",
                 db_path: str | None = None) -> Dict[str, Any]:
    """Backfill daily bars (split-adjusted Yahoo, idempotent). Defaults to MY_UNIVERSE_200."""
    from modules.stock_analyser.data.universe import resolve_universe
    from modules.stock_analyser.data.recorder import fetch_daily_history
    if symbols:
        syms = sorted({s.strip().upper() for s in symbols if s and s.strip()})
        src = "symbols"
    else:
        name = universe or "MY_UNIVERSE_200"
        syms = resolve_universe(name, db_path)
        src = f"universe {name}"
    if not syms:
        print(f"BACKFILL {src}: no symbols resolved")
        return {"symbols": 0, "new_rows": 0}
    out = fetch_daily_history(syms, span=span, timeframe=timeframe, db_path=db_path)
    print(f"BACKFILL {src}: {len(syms)} symbols span={span} new_rows={out.get('new_rows', 0)}")
    errs = {s: v for s, v in (out.get("per_symbol") or {}).items() if isinstance(v, str)}
    if errs:
        sample = ", ".join(f"{s}({v[:40]})" for s, v in list(errs.items())[:5])
        print(f"  errors {len(errs)}: {sample}")
    return {"src": src, "symbols": len(syms), "new_rows": out.get("new_rows", 0),
            "errors": len(errs)}


def main(argv: List[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="paper.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("portfolio", help="one tree's subtree positions")
    p1.add_argument("--trees", nargs="*", default=None)
    p1.add_argument("--tree", default=None, help="tree id (see trees cmd)")
    p1.add_argument("--db", default=None)
    p1.add_argument("--live", action="store_true",
                    help="legacy: refresh is now default; kept for compat")
    p1.add_argument("--cached", action="store_true",
                    help="offline: use closed bars + cached CMP only, no network")
    p2 = sub.add_parser("next", help="step non-DEAD trees")
    p2.add_argument("--trees", nargs="*", default=None)
    p2.add_argument("--db", default=None)
    p3 = sub.add_parser("migrate", help="rotation plan old tree -> new tree")
    p3.add_argument("--from", dest="from_tree", required=True)
    p3.add_argument("--to", dest="to_tree", required=True)
    p3.add_argument("--db", default=None)
    p4 = sub.add_parser("trees", help="list policy trees")
    p4.add_argument("--db", default=None)
    p5 = sub.add_parser("promote", help="new tree from a COMPLETE run's top-3")
    p5.add_argument("--run", required=True)
    p5.add_argument("--policy", required=True)
    p5.add_argument("--db", default=None)
    p7 = sub.add_parser("launch", help="staggered cohort: new ACTIVE tree, keep others")
    p7.add_argument("--run", required=True)
    p7.add_argument("--policy", required=True)
    p7.add_argument("--db", default=None)
    p8 = sub.add_parser("retire", help="retire ACTIVE trees past window to exit-only")
    p8.add_argument("--window-days", type=int, default=21)
    p8.add_argument("--db", default=None)
    p9 = sub.add_parser("shadow", help="forward-OOS read of shadow picks ledger")
    p9.add_argument("--horizon", type=int, default=21)
    p9.add_argument("--db", default=None)
    p6 = sub.add_parser("backfill", help="backfill daily bars for a universe/symbols")
    p6.add_argument("--universe", default="MY_UNIVERSE_200")
    p6.add_argument("--symbols", nargs="*", default=None)
    p6.add_argument("--span", default="1mo", help="yahoo range: 5d/1mo/1y (1y = first fill)")
    p6.add_argument("--timeframe", default="1D")
    p6.add_argument("--db", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "portfolio":
        if a.trees:
            print_portfolio(portfolio(a.trees, db_path=a.db, use_live=bool(a.live),
                                      offline=bool(a.cached)))
        else:
            tid, syms = resolve_tree(a.tree, db_path=a.db)
            print_portfolio(portfolio(syms, db_path=a.db,
                                      use_live=bool(a.live), tree_id=tid,
                                      offline=bool(a.cached)))
    elif a.cmd == "migrate":
        migrate(a.from_tree, a.to_tree, db_path=a.db)
    elif a.cmd == "trees":
        cmd_trees(db_path=a.db)
    elif a.cmd == "promote":
        cmd_promote(a.run, a.policy, db_path=a.db)
    elif a.cmd == "launch":
        cmd_launch(a.run, a.policy, db_path=a.db)
    elif a.cmd == "retire":
        from modules.stock_analyser.paper.trees import retire_expired
        for tid in retire_expired(a.window_days, db_path=a.db):
            print(f"RETIRED {tid} (window {a.window_days}d over — exit-only)")
    elif a.cmd == "shadow":
        from modules.stock_analyser.paper.league import shadow_eval, shadow_ic
        import json as _js
        print(_js.dumps({"picks": shadow_eval(db_path=a.db, horizon=a.horizon),
                         "ic": shadow_ic(db_path=a.db, horizon=a.horizon)}, indent=1))
    elif a.cmd == "backfill":
        cmd_backfill(a.universe, a.symbols, span=a.span,
                     timeframe=a.timeframe, db_path=a.db)
    else:
        next_day(a.trees, db_path=a.db)


if __name__ == "__main__":
    main()
