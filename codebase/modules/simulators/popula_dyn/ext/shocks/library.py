"""Empirical shock episodes from the H19 country accounts (H25 task 1).

Rule (stated once, used everywhere): for each country the annual log growth of
constant-price GDP is computed from consecutive non-null years. A **recession**
is a maximal run of at least one year with growth at or below
`RECESSION_THRESHOLD` (-1%/yr). A recession is a **crisis** when its cumulative
log output loss (depth) reaches `CRISIS_DEPTH` (5%). A **global-sync** year is
one in which at least half of the reporting countries contract; a global-sync
episode whose trough falls in `PANDEMIC_YEARS` is labelled **pandemic**. The
label comes from output co-movement only; it is then *checked* against the
crude death rate in the same accounts (a population-weighted 5% rise over the
2015-19 mean confirms it), so the mortality series supports the label rather
than defining it.

Frequency and severity are reported by income group and region. Calibration
distributions are estimated on the train country fold only, so G10 can score
held-out countries without re-using the data that set the shock library.

    from modules.simulators.popula_dyn.ext.shocks import library
    doc = library.report()
"""
from __future__ import annotations

import math
import sqlite3
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext.earth import accounts

VERSION = "h25-v1"
INDICATOR = "gdp_constant"
RECESSION_THRESHOLD = -0.01
CRISIS_DEPTH = 0.05
GLOBAL_SYNC_SHARE = 0.5
GLOBAL_MIN_COUNTRIES = 40
PANDEMIC_YEARS = (2020, 2021)
MORTALITY_BASELINE = (2015, 2019)
MORTALITY_SPIKE = 0.05
MORTALITY_INDICATOR = "death_rate"
MIN_GROWTH_YEARS = 20
QUANTILES = (10, 50, 90)
UNSOURCED = {
    "energy_price": ("commodity and energy price episodes are unsourced: no "
                     "energy or commodity price series is in the vault"),
    "conflict": "conflict shocks are unsourced: no fetched conflict series",
    "disaster": "disaster shocks are unsourced: no fetched disaster series",
}


def growth_series(series: Mapping[str, Mapping[int, Any]],
                  *, min_years: int = MIN_GROWTH_YEARS
                  ) -> Dict[str, Dict[int, float]]:
    """Annual log growth on consecutive positive years, per country."""
    out: Dict[str, Dict[int, float]] = {}
    for code, by_year in series.items():
        points = sorted((int(y), float(v)) for y, v in by_year.items()
                        if v is not None and float(v) > 0)
        growth: Dict[int, float] = {}
        for (year0, value0), (year1, value1) in zip(points, points[1:]):
            if year1 == year0 + 1:
                growth[year1] = math.log(value1 / value0)
        if len(growth) >= min_years:
            out[str(code)] = growth
    return out


def _runs(growth: Mapping[int, float]) -> List[List[int]]:
    runs, current, prev = [], [], None
    for year in sorted(growth):
        if growth[year] > RECESSION_THRESHOLD:
            if current:
                runs.append(current)
            current = []
        elif prev is not None and year != prev + 1:
            if current:
                runs.append(current)
            current = [year]
        else:
            current.append(year)
        prev = year
    if current:
        runs.append(current)
    return runs


def global_years(growth: Mapping[str, Mapping[int, float]]) -> List[int]:
    """Years in which at least half of the reporting countries contract."""
    out = []
    years = sorted({y for points in growth.values() for y in points})
    for year in years:
        reporting = [p for p in growth.values() if year in p]
        if len(reporting) < GLOBAL_MIN_COUNTRIES:
            continue
        hits = sum(1 for p in reporting if p[year] <= RECESSION_THRESHOLD)
        if hits / len(reporting) >= GLOBAL_SYNC_SHARE:
            out.append(int(year))
    return out


def episodes(growth: Mapping[str, Dict[int, float]], *,
             sync_years: Optional[Sequence[int]] = None
             ) -> List[Dict[str, Any]]:
    """Detect recession/crisis episodes; global and pandemic labels added."""
    global_set = set(int(y) for y in (sync_years or []))
    rows: List[Dict[str, Any]] = []
    for code, points in sorted(growth.items()):
        for run in _runs(points):
            losses = [-points[y] for y in run]
            depth = float(sum(losses))
            trough = min(run, key=lambda y: points[y])
            is_global = any(y in global_set for y in run)
            rows.append({
                "code": code, "start": int(run[0]), "end": int(run[-1]),
                "trough": int(trough), "duration": len(run),
                "depth": round(depth, 6),
                "worst_growth": round(float(-max(losses)), 6),
                "class": "crisis" if depth >= CRISIS_DEPTH else "recession",
                "global_sync": is_global,
                "pandemic": bool(is_global and trough in PANDEMIC_YEARS),
            })
    return rows


def _quantiles(values: Iterable[float]) -> Dict[str, Any]:
    values = np.asarray(list(values), dtype=float)
    if not values.size:
        return {"n": 0, "p10": None, "median": None, "p90": None}
    q = np.percentile(values, QUANTILES)
    return {"n": int(values.size), "p10": round(float(q[0]), 6),
            "median": round(float(q[1]), 6), "p90": round(float(q[2]), 6)}


def _summary(rows: Sequence[Mapping[str, Any]], country_years: int,
             countries: int) -> Dict[str, Any]:
    return {
        "episodes": len(rows), "countries": int(countries),
        "country_years": int(country_years),
        "rate": round(len(rows) / country_years, 6) if country_years else None,
        "depth": _quantiles(r["depth"] for r in rows),
        "duration": _quantiles(r["duration"] for r in rows),
        "crisis_share": round(float(np.mean([r["class"] == "crisis"
                                             for r in rows])), 4)
        if rows else None,
        "global_share": round(float(np.mean([r["global_sync"] for r in rows])), 4)
        if rows else None,
        "pandemic_episodes": sum(1 for r in rows if r["pandemic"]),
    }


def _metadata(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
    return {str(r["code"]): {"income": r["income"], "region": r["region"]}
            for r in conn.execute("SELECT code, income, region FROM country")}


def _group(rows: Sequence[Mapping[str, Any]], meta: Mapping[str, Any],
           key: str, years: Mapping[str, int]) -> Dict[str, Any]:
    groups: Dict[str, List[Mapping[str, Any]]] = {}
    for row in rows:
        label = (meta.get(row["code"]) or {}).get(key) or "unknown"
        groups.setdefault(label, []).append(row)
    return {label: _summary(items,
                            sum(years.get(code, 0)
                                for code in {r["code"] for r in items}),
                            len({r["code"] for r in items}))
            for label, items in sorted(groups.items())}


def _calibration(rows: Sequence[Mapping[str, Any]], years: Mapping[str, int],
                 regime: str) -> Dict[str, Any]:
    if regime == "crisis":
        chosen = [r for r in rows if r["class"] == "crisis"]
    elif regime == "global":
        chosen = [r for r in rows if r["global_sync"]]
    else:
        chosen = list(rows)
    total_years = sum(years.values())
    return {
        "regime": regime, "episodes": len(chosen),
        "country_years": int(total_years),
        "rate": round(len(chosen) / total_years, 6) if total_years else 0.0,
        "depths": [float(r["depth"]) for r in chosen],
        "durations": [int(r["duration"]) for r in chosen],
        "class_mix": {k: sum(1 for r in chosen if r["class"] == k)
                      for k in ("recession", "crisis")},
        "global_share": round(float(np.mean([r["global_sync"]
                                             for r in chosen])), 4)
        if chosen else 0.0,
    }


def mortality_evidence(series: Mapping[str, Mapping[int, Any]],
                       population: Mapping[str, Mapping[int, Any]],
                       years: Sequence[int] = PANDEMIC_YEARS
                       ) -> Dict[str, Any]:
    """Population-weighted crude death rate against its 2015-19 mean."""
    weighted: Dict[int, Any] = {}
    for year in range(MORTALITY_BASELINE[0], max(years) + 1):
        total = weight = 0.0
        for code, by_year in series.items():
            rate = by_year.get(year)
            pop = (population.get(code) or {}).get(year)
            if rate is None or pop is None or pop <= 0:
                continue
            total += float(rate) * float(pop)
            weight += float(pop)
        weighted[year] = (total / weight) if weight else None
    base = [weighted[y] for y in range(*[MORTALITY_BASELINE[0],
                                         MORTALITY_BASELINE[1] + 1])
            if weighted.get(y) is not None]
    baseline = float(np.mean(base)) if base else None
    out: Dict[str, Any] = {
        "indicator": MORTALITY_INDICATOR,
        "baseline_years": list(MORTALITY_BASELINE),
        "baseline_rate": round(baseline, 4) if baseline else None,
        "spike_threshold": MORTALITY_SPIKE, "years": {},
    }
    if not baseline:
        out["detail"] = "no usable crude death rate in the accounts"
        return out
    for year in years:
        rate = weighted.get(int(year))
        if rate is None:
            continue
        up = 0
        seen = 0
        for code, by_year in series.items():
            now, before = by_year.get(int(year)), [
                by_year.get(y) for y in range(*[MORTALITY_BASELINE[0],
                                                MORTALITY_BASELINE[1] + 1])]
            before = [b for b in before if b is not None]
            if now is None or not before:
                continue
            seen += 1
            up += float(now) > 1.1 * float(np.mean(before))
        out["years"][str(int(year))] = {
            "weighted_rate": round(float(rate), 4),
            "ratio_to_baseline": round(float(rate) / baseline, 4),
            "countries_up_10pct": int(up), "countries_reporting": int(seen),
        }
    out["confirmed"] = all(
        row["ratio_to_baseline"] >= 1.0 + MORTALITY_SPIKE
        for row in out["years"].values()) if out["years"] else None
    out["note"] = ("the pandemic label is set by output co-movement; this block "
                   "only confirms it with the fetched death rate")
    return out


def report(conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    # imported here so `schedule` (and therefore `aggregate`) can be imported
    # without executing the gates package, which imports the engine back
    from modules.simulators.popula_dyn.ext.gates import splits

    own = conn is None
    conn = conn or accounts.connect(accounts.db_path())
    try:
        series = accounts.series(conn, INDICATOR)
        meta = _metadata(conn)
        deaths = accounts.series(conn, MORTALITY_INDICATOR)
        population = accounts.series(conn, "population")
    finally:
        if own:
            conn.close()
    growth = growth_series(series)
    if not growth:
        return {"version": VERSION, "status": "unavailable",
                "detail": "no country has a usable constant-price GDP series",
                "unsourced": UNSOURCED}
    years = {code: len(points) for code, points in growth.items()}
    global_years_found = global_years(growth)
    rows = episodes(growth, sync_years=global_years_found)
    split = splits.country_split(growth)
    for row in rows:
        row["fold"] = ("test" if splits.fold(row["code"]) == splits.TEST_FOLD
                       else "train")
    train = [r for r in rows if r["fold"] == "train"]
    train_years = {c: y for c, y in years.items() if c in set(split["train"])}
    return {
        "version": VERSION, "status": "ok", "indicator": INDICATOR,
        "rule": {"recession_threshold": RECESSION_THRESHOLD,
                 "crisis_depth": CRISIS_DEPTH,
                 "global_sync_share": GLOBAL_SYNC_SHARE,
                 "global_min_countries": GLOBAL_MIN_COUNTRIES,
                 "pandemic_years": list(PANDEMIC_YEARS),
                 "min_growth_years": MIN_GROWTH_YEARS},
        "countries": len(growth), "country_years": sum(years.values()),
        "episodes": len(rows),
        "global_years": global_years_found,
        "all": _summary(rows, sum(years.values()), len(growth)),
        "by_income": _group(rows, meta, "income", years),
        "by_region": _group(rows, meta, "region", years),
        "split": {"by": "country_hash", "salt": split["salt"],
                  "test_fold": split["test_fold"],
                  "n_test": len(split["test"]), "n_train": len(split["train"]),
                  "episodes_test": len(rows) - len(train),
                  "episodes_train": len(train)},
        "calibration": {regime: _calibration(train, train_years, regime)
                        for regime in ("recession", "crisis", "global")},
        "mortality": mortality_evidence(deaths, population),
        "episode_rows": rows,
        "unsourced": UNSOURCED,
    }


__all__ = ["CRISIS_DEPTH", "GLOBAL_SYNC_SHARE", "MIN_GROWTH_YEARS",
           "MORTALITY_BASELINE", "MORTALITY_INDICATOR", "MORTALITY_SPIKE",
           "PANDEMIC_YEARS", "RECESSION_THRESHOLD", "UNSOURCED", "VERSION",
           "episodes", "global_years", "growth_series", "mortality_evidence",
           "report"]
