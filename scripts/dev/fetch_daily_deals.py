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
