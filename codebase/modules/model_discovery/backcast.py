"""Rolling-origin backcast of the Delhi series (H12).

The SIM baseline population step is exponential with a constant net rate,
`pop' = pop * (1 + birth - death)`. Backcasting that projection means fitting a
log-linear trend on data up to a cutoff and predicting forward. The same
constant-growth model is applied to per-capita income and NSDP so the report
tests the projection logic rather than inventing a new mechanism.

Rules:

* only values already in the vault are used; a year with no observation is
  never predicted as zero and never interpolated;
* series breaks are explicit -- the 1993-94 and 2011-12 base changes are not
  bridged and the 2012+ population values are official projections (`derived`),
  reported separately from observed census years;
* every cutoff names its training window, so a rolling-origin error can be
  reproduced exactly.

All scores are data validation, not scenario output. No result here becomes an
anchor or an empirical claim.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from modules.data_vault import api
from modules.data_vault.store import VaultStore

VERSION = "backcast-v1"
CITY = "delhi_ua"
WINDOW_REQUESTED = (1976, 2026)
MIN_TRAIN = 3
MAX_CUTOFFS_PER_SEGMENT = 3
FAILURE_MAPE = 0.15
FAILURE_BIAS = 0.10

# field -> (unit, [segment windows]). A segment is scored on its own; a break
# between segments is never crossed by a forward prediction.
SEGMENTS: Dict[str, Tuple[str, Sequence[Tuple[int, int]]]] = {
    "population": ("people", ((1981, 2011), (2012, 2025))),
    "nsdp_per_capita": ("INR/person/year", ((1993, 2002), (2011, 2025))),
    "gdp_nsdp": ("crore INR/year", ((1993, 2002), (2011, 2025))),
    "density": ("people/km2", ((1981, 2011),)),
    "literacy_rate": ("percent", ((1981, 2011),)),
    "sex_ratio": ("females/1000 males", ((1981, 2011),)),
    "sc_share": ("percent", ((1981, 2011),)),
    "workforce_participation_rate": ("percent", ((1981, 2011),)),
}


def _value(row: Dict[str, Any]) -> Optional[float]:
    value = row.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _scope(row: Dict[str, Any]) -> str:
    return str((row.get("provenance") or {}).get("scope") or "")


def series_rows(city: str, field: str, *,
                root: Optional[str] = None,
                scope: str = "state") -> List[Dict[str, Any]]:
    """Vault rows for one field, one value per year.

    The state scope is preferred because the Delhi series is state/UT scope.
    A year present only at another scope keeps that row; duplicate scopes in
    the same year resolve to the preferred one, deterministically by scope order.
    """
    rows = [r for r in api.series(city, field, root=root)
            if r.get("year") is not None and _value(r) is not None]
    by_year: Dict[int, Dict[str, Any]] = {}
    for row in rows:
        year = int(row["year"])
        current = by_year.get(year)
        if current is None or _scope(row) == scope:
            by_year[year] = row
    out = []
    for year in sorted(by_year):
        row = by_year[year]
        out.append({"year": year, "value": _value(row),
                    "truth": str((row.get("provenance") or {}).get("truth")),
                    "scope": _scope(row)})
    return out


def _segment_rows(rows: Sequence[Dict[str, Any]],
                  window: Tuple[int, int]) -> List[Dict[str, Any]]:
    return [r for r in rows if window[0] <= r["year"] <= window[1]]


def _eligible_cutoffs(rows: Sequence[Dict[str, Any]]) -> List[int]:
    years = [r["year"] for r in rows]
    out = []
    for cutoff in years:
        train = [y for y in years if y <= cutoff]
        test = [y for y in years if y > cutoff]
        if len(train) >= MIN_TRAIN and test:
            out.append(cutoff)
    if len(out) <= MAX_CUTOFFS_PER_SEGMENT:
        return out
    picks = np.linspace(0, len(out) - 1, MAX_CUTOFFS_PER_SEGMENT)
    return sorted({out[int(round(i))] for i in picks})


def _fit_log_linear(train: Sequence[Dict[str, Any]]) -> Optional[Dict[str, float]]:
    years = np.asarray([r["year"] for r in train], float)
    values = np.asarray([r["value"] for r in train], float)
    if len(years) < 2 or np.any(values <= 0):
        return None
    slope, intercept = np.polyfit(years, np.log(values), 1)
    return {"intercept": float(intercept), "slope": float(slope),
            "growth_per_year": float(np.expm1(slope))}


def _predict(fit: Optional[Dict[str, float]], year: int,
             fallback: float) -> float:
    if fit is None:
        return float(fallback)
    return float(np.exp(fit["intercept"] + fit["slope"] * year))


def _score(y: Sequence[float], pred: Sequence[float]) -> Dict[str, Any]:
    y = np.asarray(y, float)
    pred = np.asarray(pred, float)
    if not len(y):
        return {"n": 0, "mae": None, "rmse": None, "mape": None, "bias": None}
    floor = max(1e-9, 0.01 * float(np.mean(np.abs(y))))
    ape = np.abs(pred - y) / np.maximum(np.abs(y), floor)
    signed = (pred - y) / np.maximum(np.abs(y), floor)
    return {"n": int(len(y)),
            "mae": round(float(np.mean(np.abs(pred - y))), 6),
            "rmse": round(float(np.sqrt(np.mean((pred - y) ** 2))), 6),
            "mape": round(float(np.mean(ape)), 6),
            "bias": round(float(np.mean(signed)), 6)}


def _cutoff_result(rows: Sequence[Dict[str, Any]], cutoff: int) -> Dict[str, Any]:
    train = [r for r in rows if r["year"] <= cutoff]
    future = [r for r in rows if r["year"] > cutoff]
    fit = _fit_log_linear(train)
    points, ys, ps, ys_b, ps_b = [], [], [], [], []
    for row in future:
        pred = _predict(fit, row["year"], train[-1]["value"])
        persist = float(train[-1]["value"])
        err = abs(pred - row["value"]) / max(abs(row["value"]), 1e-9)
        points.append({"year": row["year"], "truth": row["truth"],
                       "observed": row["value"], "predicted": round(pred, 6),
                       "persistence": persist, "horizon_years": row["year"] - cutoff,
                       "ape": round(float(err), 6)})
        if row["truth"] == "observed":
            ys.append(row["value"]); ps.append(pred)
            ys_b.append(row["value"]); ps_b.append(persist)
    return {"cutoff": cutoff,
            "train_years": [r["year"] for r in train],
            "train_n": len(train),
            "fit": {k: round(v, 8) for k, v in (fit or {}).items()} or None,
            "points": points,
            "observed_error": _score(ys, ps),
            "persistence_error": _score(ys_b, ps_b),
            "all_truth_error": _score([p["observed"] for p in points],
                                      [p["predicted"] for p in points])}


def _aggregate(cutoffs: Sequence[Dict[str, Any]], key: str) -> Dict[str, Any]:
    points = [p for c in cutoffs for p in c["points"]
              if p["truth"] == "observed" and key == "observed_error"]
    if key == "all_truth_error":
        points = [p for c in cutoffs for p in c["points"]]
    if not points:
        return {"n": 0, "mae": None, "rmse": None, "mape": None, "bias": None}
    return _score([p["observed"] for p in points],
                  [p["predicted"] for p in points])


def _verdict(score: Dict[str, Any], truth: str = "observed") -> str:
    if not score.get("n"):
        return "no target years; nothing to score"
    mape = score.get("mape") or 0.0
    bias = score.get("bias") or 0.0
    tag = "" if truth == "observed" else f" against {truth} values"
    if mape >= FAILURE_MAPE or abs(bias) >= FAILURE_BIAS:
        side = "over-predicts" if bias > 0 else "under-predicts"
        return (f"fails: MAPE {mape:.1%}, {side} by {abs(bias):.1%} on "
                f"average{tag}")
    return f"within tolerance: MAPE {mape:.1%}, bias {bias:+.1%}{tag}"


def field_report(city: str, field: str, *,
                 root: Optional[str] = None) -> Dict[str, Any]:
    unit, windows = SEGMENTS[field]
    rows = series_rows(city, field, root=root)
    segments, missing = [], []
    for window in windows:
        chunk = _segment_rows(rows, window)
        if not chunk:
            missing.append({"window": list(window), "reason": "no observations"})
            continue
        cutoffs = [_cutoff_result(chunk, c) for c in _eligible_cutoffs(chunk)]
        observed = _aggregate(cutoffs, "observed_error")
        all_truth = _aggregate(cutoffs, "all_truth_error")
        scored = observed if observed["n"] else all_truth
        scored_truth = "observed" if observed["n"] else (
            "derived" if all_truth["n"] else "none")
        segments.append({
            "window": list(window),
            "years_present": [r["year"] for r in chunk],
            "truth_mix": sorted({r["truth"] for r in chunk}),
            "scopes": sorted({r["scope"] for r in chunk}),
            "cutoffs": cutoffs,
            "observed_error": observed,
            "all_truth_error": all_truth,
            "scored_error": scored,
            "scored_truth": scored_truth,
            "verdict": _verdict(scored, scored_truth),
        })
    first = min((r["year"] for r in rows), default=None)
    last = max((r["year"] for r in rows), default=None)
    return {"field": field, "unit": unit, "window_requested": list(WINDOW_REQUESTED),
            "window_available": [first, last],
            "segments": segments, "missing_windows": missing,
            "notes": _notes(field, rows, segments)}


def _notes(field: str, rows: Sequence[Dict[str, Any]],
           segments: Sequence[Dict[str, Any]]) -> List[str]:
    notes = []
    if field == "population":
        derived = [r["year"] for r in rows if r["truth"] == "derived"]
        if derived:
            notes.append(
                f"{derived[0]}-{derived[-1]} are official NCP projections "
                "(derived), scored separately from census observations")
    if field in ("nsdp_per_capita", "gdp_nsdp"):
        notes.append("1993-2002 and 2011-2025 are different base-year series; "
                     "no prediction crosses the 2003-2010 gap")
    if field == "density":
        notes.append("density is population / area, so its backcast error is "
                     "not independent of the population error")
    for seg in segments:
        years = seg["years_present"]
        gaps = [(a, b) for a, b in zip(years, years[1:]) if b - a > 1]
        if gaps:
            notes.append("missing years kept missing: "
                         + ", ".join(f"{a + 1}-{b - 1}" for a, b in gaps))
    return notes


def run(city: str = CITY, *, store: Optional[VaultStore] = None,
        fields: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    store = store or VaultStore()
    wanted = list(fields) if fields is not None else list(SEGMENTS)
    report = {"version": VERSION, "city": city,
              "window_requested": list(WINDOW_REQUESTED),
              "method": ("constant-growth (SIM baseline-equivalent) log-linear "
                         "fit on each training window; persistence baseline"),
              "min_train": MIN_TRAIN, "failure_thresholds":
              {"mape": FAILURE_MAPE, "abs_bias": FAILURE_BIAS},
              "label": "DATA_VALIDATION", "fields": {}}
    for field in wanted:
        if field not in SEGMENTS:
            raise KeyError(f"unknown backcast field: {field}")
        report["fields"][field] = field_report(city, field, root=str(store.root))
    observed = [seg["observed_error"] for f in report["fields"].values()
                for seg in f["segments"] if seg["observed_error"]["n"]]
    scored = [seg["scored_error"] for f in report["fields"].values()
              for seg in f["segments"] if seg["scored_error"]["n"]]
    report["summary"] = {
        "fields": len(report["fields"]),
        "scored_segments": len(scored),
        "observed_segments": len(observed),
        "failing_segments": sum(
            1 for f in report["fields"].values() for seg in f["segments"]
            if seg["verdict"].startswith("fails")),
        "scored_points": sum(s["n"] for s in scored),
    }
    return report


def failures(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Flatten scored segments that exceeded the failure thresholds."""
    out = []
    for field, body in (report.get("fields") or {}).items():
        for seg in body.get("segments") or []:
            if not str(seg.get("verdict", "")).startswith("fails"):
                continue
            out.append({"field": field, "window": seg["window"],
                        "cutoffs": [c["cutoff"] for c in seg["cutoffs"]],
                        "error": seg["scored_error"],
                        "truth": seg["scored_truth"],
                        "verdict": seg["verdict"],
                        "truth_mix": seg["truth_mix"]})
    return out


__all__ = ["VERSION", "CITY", "WINDOW_REQUESTED", "SEGMENTS", "series_rows",
           "field_report", "run", "failures"]
