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

    Apply to a RAW close pivot, never to ``adj_price_wide()`` output: that
    output already neutralises moves above its artifact threshold, so a second
    adjustment double-counts them (use ``adjusted_price_wide()`` instead).
    """
    out = px_wide.copy()
    for row in actions.itertuples(index=False):
        if row.symbol not in out.columns:
            continue
        before = out.index < pd.Timestamp(row.ex_date)
        out.loc[before, row.symbol] = out.loc[before, row.symbol] * float(row.ratio)
    return out


def adjusted_price_wide(bhav: pd.DataFrame, actions: pd.DataFrame | None = None,
                        artifact_thresh: float = 0.20,
                        ffill_limit: int | None = None) -> pd.DataFrame:
    """Split-safe wide price panel in the correct order.

    A verified action table is applied to RAW closes first; the remaining
    action-like days above ``artifact_thresh`` are then neutralised by
    ``adj_price_wide``. Doing it the other way round double-adjusts the
    threshold-masked days.
    """
    raw = (bhav.dropna(subset=["close"]).sort_values(["symbol", "date"])
           .pivot(index="date", columns="symbol", values="close"))
    if actions is not None and len(actions):
        raw = apply_corp_actions(raw, actions)
    long = (raw.rename_axis("date").stack().rename("close").reset_index()
            .sort_values(["symbol", "date"]))
    long["prev_close"] = long.groupby("symbol")["close"].shift(1)
    return adj_price_wide(long, artifact_thresh=artifact_thresh, ffill_limit=ffill_limit)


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
