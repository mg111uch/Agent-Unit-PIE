"""Growth accounting from the PWT panel and from engine runs (H22 task 1).

Output growth is split into the contributions of capital, labour, human capital
and total factor productivity with the standard Cobb-Douglas identity

    d ln Y = alpha * d ln K + (1 - alpha) * (d ln L + d ln h) + d ln A

where `alpha = 1 - labsh` is the observed capital share and the TFP term is the
residual. `d` is a log difference divided by the number of years, so every
contribution is an average annual growth rate. Shares are contributions divided
by output growth and are only reported when output growth is not ~0.

The same function is fed with country series and with engine trajectories, so a
model run and a country are decomposed by one method. PWT `rtfpna` is reported
next to the residual as a cross-check, not used to compute it.

Nothing here is a fitted parameter: the accounting is an identity on fetched
data and on model output.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import numpy as np

VERSION = "h22-v1"
CITY = "delhi_ua"
COUNTRY = "IND"
#: gate-safe window: after this are the H18 PWT sourcing years (2015-2023)
GATE_PERIOD = (1990, 2014)
DESCRIPTIVE_PERIOD = (1960, 1990)
VARIABLES = ("rgdpna", "rnna", "emp", "hc", "labsh", "rtfpna", "pop",
             "delta", "csh_i")
SERIES_KEYS = ("output", "capital", "labor", "human", "labor_share")
DEPRECIATION_FALLBACK = 0.05


def _pwt_path() -> Path:
    from modules.data_vault.store import VaultStore
    entry = VaultStore().source("pwt_110")
    if not entry:
        raise FileNotFoundError("pwt_110 is not in the vault manifest")
    return VaultStore().root / entry["raw_path"]


def panel(path: Optional[str | Path] = None) -> Dict[str, Any]:
    """`{variable: {country: {year: value}}}` from the PWT Data sheet."""
    from modules.data_vault.fetchers import pwt
    data = pwt.load(path or _pwt_path(), VARIABLES)
    return {"variables": data["variables"], "names": data["names"],
            "source_id": "pwt_110", "path": str(path or _pwt_path())}


def _series_by_code(panel_doc: Mapping[str, Any]) -> Dict[tuple, Dict[str, Dict[int, float]]]:
    v = panel_doc["variables"]
    return {
        "output": v["rgdpna"], "capital": v["rnna"], "labor": v["emp"],
        "human": v["hc"], "labor_share": v["labsh"],
        "reported_tfp": v.get("rtfpna", {}),
    }


def _annual_log(a: Optional[float], b: Optional[float], years: int) -> Optional[float]:
    if a is None or b is None or a <= 0 or b <= 0 or years <= 0:
        return None
    return float(np.log(b / a) / years)


def decomposition(series: Mapping[str, Mapping[int, float]], code: str,
                  start: int, end: int) -> Optional[Dict[str, Any]]:
    """One country/period row; `series` maps name -> {country: {year: value}}."""
    if end <= start:
        return None
    values = {name: (series.get(name) or {}).get(code, {}) for name in
              ("output", "capital", "labor", "human", "labor_share",
               "reported_tfp")}
    y = _annual_log(values["output"].get(start), values["output"].get(end),
                    end - start)
    if y is None or abs(y) < 1e-6:
        return None
    k = _annual_log(values["capital"].get(start), values["capital"].get(end),
                    end - start)
    l = _annual_log(values["labor"].get(start), values["labor"].get(end),
                    end - start)
    h = _annual_log(values["human"].get(start), values["human"].get(end),
                    end - start)
    shares = [v for year, v in values["labor_share"].items()
              if start <= year <= end and v is not None]
    if not shares or k is None or l is None or h is None:
        return None
    alpha = float(np.clip(1.0 - np.mean(shares), 0.0, 1.0))
    capital = alpha * k
    labor = (1.0 - alpha) * l
    human = (1.0 - alpha) * h
    tfp = y - capital - labor - human
    tfp_reported = _annual_log(values["reported_tfp"].get(start),
                               values["reported_tfp"].get(end), end - start)
    return {
        "code": code, "start": int(start), "end": int(end),
        "years": int(end - start), "alpha": alpha,
        "output_growth": y, "capital_growth": capital,
        "labor_growth": labor, "human_growth": human, "tfp_growth": tfp,
        "capital_share": capital / y, "labor_share": labor / y,
        "human_share": human / y, "tfp_share": tfp / y,
        "tfp_residual_check": (None if tfp_reported is None
                               else float(tfp_reported - tfp)),
        "reported_tfp_growth": tfp_reported,
    }


def table(panel_doc: Mapping[str, Any], start: int, end: int,
          codes: Optional[Iterable[str]] = None) -> List[Dict[str, Any]]:
    series = _series_by_code(panel_doc)
    names = sorted(codes or series["output"])
    rows: List[Dict[str, Any]] = []
    for code in names:
        row = decomposition(series, code, start, end)
        if row is not None:
            row["name"] = panel_doc["names"].get(code, code)
            rows.append(row)
    return rows


def sustained_tfp(panel_doc: Mapping[str, Any],
                  horizon: int = 50) -> List[float]:
    """Best `horizon`-year TFP CAGR per country over rolling windows."""
    tfp = panel_doc["variables"].get("rtfpna") or {}
    out: List[float] = []
    for by_year in tfp.values():
        years = sorted(y for y, v in by_year.items() if v and v > 0)
        best = None
        for start in years:
            end = start + horizon
            if end not in by_year or by_year[end] <= 0:
                continue
            rate = float(np.log(by_year[end] / by_year[start]) / horizon)
            best = rate if best is None else max(best, rate)
        if best is not None:
            out.append(best)
    return out


def engine_series(result: Mapping[str, Any]) -> Dict[str, Dict[int, float]]:
    """Trajectories of a run, keyed by year, ready for `decomposition`."""
    years = [int(y) for y in result["record_years"]]
    output = np.asarray(result.get("output_trajectory",
                                   result.get("multiple_trajectory")))
    states = result.get("state_trajectory") or {}
    capital = np.asarray(states.get("capital", np.ones_like(output)))
    labor = np.asarray(result.get("labor_trajectory",
                                  result.get("population_trajectory")))
    human = np.asarray(result.get("human_trajectory", np.ones_like(output)))
    share = np.asarray(result.get("labor_share_trajectory",
                                  np.full_like(output, 0.5)))
    out = {name: {"engine": {}} for name in
           ("output", "capital", "labor", "human", "labor_share",
            "reported_tfp")}
    for i, year in enumerate(years):
        out["output"]["engine"][year] = float(np.mean(output[0][i]))
        out["capital"]["engine"][year] = float(np.mean(capital[0][i]))
        out["labor"]["engine"][year] = float(np.mean(labor[0][i]))
        out["human"]["engine"][year] = float(np.mean(human[0][i]))
        out["labor_share"]["engine"][year] = float(np.mean(share[0][i]))
    return out


def engine_decomposition(result: Mapping[str, Any], horizon: int) -> Dict[str, Any]:
    series = engine_series(result)
    years = sorted(series["output"]["engine"])
    start, end = years[0], years[min(len(years) - 1, horizon)]
    row = decomposition(series, "engine", start, end)
    if row is None:
        return {"status": "unavailable",
                "detail": "run has no positive output trajectory"}
    row.update({"code": "engine", "name": "engine", "horizon": int(end - start)})
    return row


def quantiles(rows: Sequence[Mapping[str, Any]], key: str,
              q: Sequence[float] = (0.1, 0.5, 0.9)) -> Dict[str, Any]:
    values = [float(r[key]) for r in rows if r.get(key) is not None
              and np.isfinite(r[key])]
    if len(values) < 2:
        return {"n": len(values)}
    p = np.percentile(values, [100.0 * x for x in q])
    return {"n": len(values), "p10": float(p[0]), "median": float(p[1]),
            "p90": float(p[2])}


def to_csv(rows: Sequence[Mapping[str, Any]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = ["code", "name", "start", "end", "years", "alpha",
              "output_growth", "capital_growth", "labor_growth",
              "human_growth", "tfp_growth", "capital_share", "labor_share",
              "human_share", "tfp_share", "reported_tfp_growth",
              "tfp_residual_check"]
    with target.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return target


def register(csv_path: str | Path, *, retrieval_date: str = "2026-11-18",
             source_id: str = "h22_growth_accounting") -> Dict[str, Any]:
    """Register the derived table in the vault and return its manifest entry."""
    from modules.data_vault.store import VaultStore
    store = VaultStore()
    entry = store.register_raw(
        source_id, csv_path, retrieval_date=retrieval_date,
        filename=Path(csv_path).name, license="derived from PWT 11.0 (CC BY 4.0)",
        units="annual log growth and shares", geography_level="country",
        kind="derived_table",
        notes=("H22 growth accounting: d ln Y = alpha d ln K + (1-alpha) "
               "(d ln L + d ln h) + d ln A from pwt_110 (sha256 recorded in "
               "the manifest); key = country code and period."))
    return dict(entry)


def report(csv_path: Optional[str | Path] = None,
           *, start: Optional[int] = None, end: Optional[int] = None,
           write: bool = True) -> Dict[str, Any]:
    """Country table plus distribution and the manifest citation."""
    doc = panel()
    start = GATE_PERIOD[0] if start is None else int(start)
    end = GATE_PERIOD[1] if end is None else int(end)
    rows = table(doc, start, end)
    target = Path(csv_path or "data/reports/growth_accounting.csv")
    written = to_csv(rows, target) if write else target
    entry = register(written) if write else {}
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "period": [start, end], "countries": len(rows),
        "source_ids": ["pwt_110"], "manifest_sha256": entry.get("sha256"),
        "derived_source_id": entry.get("source_id"),
        "derived_path": entry.get("raw_path"),
        "distribution": {k: quantiles(rows, k) for k in
                         ("output_growth", "tfp_growth", "capital_share",
                          "tfp_share")},
        "rows": rows,
        "note": ("identity on fetched data, not a fitted model; the TFP term "
                 "is the residual and `reported_tfp_growth` is the PWT series "
                 "shown as a cross-check"),
    }


__all__ = ["CITY", "COUNTRY", "DEPRECIATION_FALLBACK", "DESCRIPTIVE_PERIOD",
           "GATE_PERIOD", "SERIES_KEYS", "VARIABLES", "VERSION", "decomposition",
           "engine_decomposition", "engine_series", "panel", "quantiles",
           "sustained_tfp",
           "register", "report", "table", "to_csv"]
