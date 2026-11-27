"""Fertility mechanisms fitted and tested on countries (H28, task 3).

C (demographic transition) is an empirical regularity; A (density stress),
B (role/status scarcity) and D (social withdrawal) are hypotheses (Calhoun's
role scarcity is `disputed`). Each is fitted on the train country fold and
scored by incremental out-of-sample R² on the held-out fold, controlling for
income. Mechanisms that add no held-out explanatory power stay `inactive` and
are documented, never tuned into a pass. City-level fertility is not modelled:
no city fertility series exists in the vault.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext.demography import data

EPS = 1e-12
REPLACEMENT_TFR = 2.1
MECHANISMS: Dict[str, Dict[str, str]] = {
    "demographic_transition": {
        "tag": "empirical_regularity",
        "note": "TFR falls with income and urbanisation on held-out countries"},
    "density_stress": {
        "tag": "hypothesis",
        "note": "high density lowers fertility controlling for income"},
    "role_status": {
        "tag": "disputed",
        "note": "Calhoun role/status scarcity; no clean country counterpart"},
    "social_withdrawal": {
        "tag": "hypothesis",
        "note": "tie loss lowers fertility; no observed country variable"},
}


def validate(selected: Iterable[str]) -> List[str]:
    unknown = [m for m in selected if m not in MECHANISMS]
    if unknown:
        raise KeyError(f"unknown fertility mechanism(s): {unknown}")
    return list(selected)


def _matrix(rows: Sequence[Mapping[str, Any]], keys: Sequence[str]
            ) -> np.ndarray:
    cols = [np.ones(len(rows))]
    for key in keys:
        cols.append(np.asarray([float(r.get(key) or 0.0) for r in rows]))
    return np.column_stack(cols)


def _fit(rows: Sequence[Mapping[str, Any]], keys: Sequence[str]) -> Dict[str, Any]:
    y = np.asarray([np.log(max(float(r.get("tfr") or EPS), EPS))
                    for r in rows])
    x = _matrix(rows, keys)
    if len(rows) <= x.shape[1]:
        return {"n": len(rows), "coef": None, "r2": None}
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    pred = x @ coef
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return {"n": len(rows), "coef": [float(v) for v in coef],
            "r2": 1.0 - ss_res / ss_tot if ss_tot > EPS else None}


def _r2(rows: Sequence[Mapping[str, Any]], keys: Sequence[str],
        coef: Sequence[float] | None) -> float | None:
    if coef is None:
        return None
    y = np.asarray([np.log(max(float(r.get("tfr") or EPS), EPS))
                    for r in rows])
    pred = _matrix(rows, keys) @ np.asarray(coef, dtype=float)
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > EPS else None


BASE_KEYS = ("log_income_pc", "urban")
NULL_KEYS: tuple = ()
MECHANISM_KEYS = {
    "demographic_transition": BASE_KEYS,
    "density_stress": BASE_KEYS + ("log_density",),
    "role_status": BASE_KEYS + ("log_job_ratio",),
    "social_withdrawal": (),  # no observed counterpart
}
#: index of the mechanism's own coefficient in ``coef`` and its expected sign
EXPECTED = {
    "demographic_transition": (1, -1.0),
    "density_stress": (3, -1.0),
    "role_status": (3, -1.0),
}


def fit(train: Sequence[Mapping[str, Any]],
        test: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Fit C and the A/B proxies; return held-out incremental R² per mechanism.

    The reference is an intercept-only model, so C (income + urbanisation) is
    scored against the null and A/B against that same null plus their extra
    control. Incremental R² is the held-out explanatory gain over the null.
    """
    null = _fit(train, NULL_KEYS)
    null_r2 = _r2(test, NULL_KEYS, null["coef"])
    out: Dict[str, Any] = {"null": null, "null_test_r2": null_r2,
                           "mechanisms": {}}
    for name in ("demographic_transition", "density_stress",
                 "role_status", "social_withdrawal"):
        keys = MECHANISM_KEYS[name]
        if name == "social_withdrawal":
            out["mechanisms"][name] = {
                "status": "unavailable", "incremental_test_r2": None,
                "reason": "tie loss has no country series; hypothesis only",
                **MECHANISMS[name]}
            continue
        fitted = _fit(train, keys)
        test_r2 = _r2(test, keys, fitted["coef"])
        delta = None if (null_r2 is None or test_r2 is None) \
            else float(test_r2 - null_r2)
        idx, expected_sign = EXPECTED[name]
        own = fitted["coef"][idx] if fitted["coef"] is not None else None
        sign_ok = None if own is None else bool(
            np.sign(own) == np.sign(expected_sign))
        out["mechanisms"][name] = {
            "status": "tested", "train": fitted, "test_r2": test_r2,
            "incremental_test_r2": delta, "own_coefficient": own,
            "expected_sign": expected_sign, "sign_ok": sign_ok,
            **MECHANISMS[name]}
    return out


def select(fitted: Mapping[str, Any], *, min_delta: float = 0.0
           ) -> Dict[str, Any]:
    """Keep mechanisms with positive held-out explanatory power."""
    active, inactive = [], []
    for name, row in fitted["mechanisms"].items():
        delta = row.get("incremental_test_r2")
        usable = (row["status"] == "tested" and delta is not None
                  and delta > min_delta and row.get("sign_ok") is True)
        if usable:
            active.append(name)
        else:
            reason = row.get("reason")
            if row["status"] == "tested" and row.get("sign_ok") is False:
                reason = ("own coefficient has the opposite sign to the "
                          f"hypothesis ({row['own_coefficient']:+.4f}); "
                          "kept as a disputed hypothesis")
            inactive.append({"name": name,
                             "reason": reason
                             or f"held-out incremental R2={delta}"})
    return {"active": active, "inactive": inactive,
            "city_level": "not modelled: no city fertility series in the vault"}


def describe(selected: Iterable[str]) -> List[Dict[str, str]]:
    return [{"name": m, **MECHANISMS[m]} for m in validate(selected)]


def enrich(rows: List[Dict[str, Any]], conn=None) -> List[Dict[str, Any]]:
    """Add income per capita, urban share and job ratio from vault snapshots."""
    from modules.simulators.popula_dyn.ext.earth import accounts
    from modules.simulators.popula_dyn.ext.gates import data as gdata
    from modules.data_vault.fetchers import world_bank

    if conn is None:
        conn = gdata.accounts_conn()
    gdp = accounts.series(conn, "gdp_constant")
    pop = accounts.series(conn, "population")
    jobs = accounts.series(conn, "employment")
    urban: Dict[str, Dict[int, float]] = {}
    source = gdata.store().source("wdi_sp_urb_totl_in_zs")
    if source:
        parsed = world_bank.parse(gdata.store().root / source["raw_path"])
        urban = {code: rec["years"] for code, rec in parsed["rows"].items()}
    for r in rows:
        c, y = r["country"], r["year"]
        g, p = (gdp.get(c) or {}).get(y), (pop.get(c) or {}).get(y)
        income = g / p if g and p and p > 0 else None
        u = (urban.get(c) or {}).get(y)
        j = (jobs.get(c) or {}).get(y)
        job_ratio = j / p if j and p and p > 0 else None
        r["income_pc"] = income
        r["urban"] = u / 100.0 if u is not None else None
        r["job_ratio"] = job_ratio
        r["log_income_pc"] = np.log(income) if income and income > 0 else None
        r["log_density"] = np.log(r["density"]) \
            if r.get("density") and r["density"] > 0 else None
        r["log_job_ratio"] = np.log(job_ratio) if job_ratio and job_ratio > 0 \
            else None
    return [r for r in rows if r["log_income_pc"] is not None
            and r["urban"] is not None and r["log_density"] is not None]


def observed_thresholds(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Observed replacement and below-replacement fertility distribution."""
    tfrs = sorted(float(r["tfr"]) for r in rows if r.get("tfr") is not None)
    if not tfrs:
        return {"replacement_tfr": REPLACEMENT_TFR, "source": "unsourced"}
    below = [t for t in tfrs if t < REPLACEMENT_TFR]
    q = lambda p: tfrs[min(len(tfrs) - 1, int(p * (len(tfrs) - 1)))]
    return {
        "replacement_tfr": REPLACEMENT_TFR,
        "source": "demographic convention (unsourced threshold)",
        "observed_tfr_p10_p50_p90": [q(0.10), q(0.50), q(0.90)],
        "share_below_replacement": len(below) / len(tfrs),
        "n": len(tfrs),
        "note": "ranges from the WPP 2024 country panel, labelled observed",
    }


__all__ = ["BASE_KEYS", "MECHANISMS", "REPLACEMENT_TFR", "describe",
           "enrich", "fit", "observed_thresholds", "select", "validate"]
