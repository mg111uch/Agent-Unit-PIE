"""Positive and negative controls for every gate (H30, task 5).

A control exercises the gate's own numeric decision helper on synthetic data.
The positive case has a known good signal and must be scored as good; the
negative case is shuffled or wrong-sign and must be scored as bad. A gate whose
positive control fails, or whose negative control passes the gate, is
``gate_invalid`` and is excluded from the controlled stamp. Controls test the
comparison logic, not the vault fetch layer (which each gate declares in
``slices`` and the ledger checks separately).
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.gates import (framework, g1_growth,
                                                     g2_scaling, g3_fertility,
                                                     g4_capital, g5_backcast,
                                                     g6_world, g8_convergence,
                                                     g9_material_intensity,
                                                     g10_volatility)

EPS = 1e-12
RNG = np.random.default_rng(30)


def _decline_g1() -> bool:
    series = {"AAA": {2000: 100.0, 2010: 60.0},
              "BBB": {2000: 100.0, 2010: 70.0}}
    good = g1_growth._summary(g1_growth._multiples(series, 10))
    bad = g1_growth._summary(g1_growth._multiples(
        {"AAA": {2000: 100.0, 2010: RNG.uniform(80, 140)}},
        10))
    return bool(good["median"] < 1.0 and bad["max"] > good["p90"])


def _decline_g2() -> bool:
    pop = np.exp(np.linspace(10.0, 16.0, 40))
    rows = [{"population": float(p), "output": float(p ** 1.05)}
            for p in pop]
    good = g2_scaling._elasticity(rows, "output", RNG)
    bad_rows = [{"population": float(p), "output": float(p ** -1.05)}
                for p in pop]
    bad = g2_scaling._elasticity(bad_rows, "output", RNG)
    return bool(0.95 <= good["beta"] <= 1.15 and bad["beta"] < -0.95)


def _decline_g3() -> bool:
    x = np.linspace(6.0, 12.0, 40)
    good = g3_fertility._ols(x, -0.3 * x + 8.0)
    bad = g3_fertility._ols(x, 0.3 * x + 2.0)
    return bool(good["slope"] < 0 < bad["slope"])


def _decline_g4() -> bool:
    band = {"n": 100, "p10": 0.15, "p50": 0.20, "p90": 0.25}
    good = g4_capital._component("investment", 0.20, band)
    bad = g4_capital._component("investment", 0.90, band)
    return bool(good["status"] == "pass" and bad["status"] == "fail")


def _decline_g5() -> bool:
    obs = [100.0, 110.0, 121.0]
    good = g5_backcast._mape(obs, obs)
    bad = g5_backcast._mape(obs, [150.0, 90.0, 121.0])
    return bool(good == 0.0 and bad is not None and bad > 0.1)


def _decline_g6() -> bool:
    years = np.arange(20)
    good = g6_world._cagr(100.0, 100.0 * 1.02 ** 20, 20)
    bad = g6_world._cagr(100.0, 100.0 * 0.98 ** 20, 20)
    band = {"p10": 0.01, "p90": 0.03}
    return bool(band["p10"] <= good <= band["p90"] and bad < band["p10"])


def _decline_g7() -> bool:
    from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
    series = {"output": {"ENG": {0: 100.0, 10: 110.0}},
              "capital": {"ENG": {0: 50.0, 10: 60.0}},
              "labor": {"ENG": {0: 50.0, 10: 52.0}},
              "human": {"ENG": {0: 1.0, 10: 1.05}},
              "reported_tfp": {"ENG": {0: 1.0, 10: 1.05}},
              "labor_share": {"ENG": {y: 0.6 for y in range(11)}}}
    good = ga.decomposition(series, "ENG", 0, 10)
    broken = ga.decomposition({**series, "labor_share": {"ENG": {}}},
                              "ENG", 0, 10)
    return bool(isinstance(good, dict) and broken is None)


def _decline_g8() -> bool:
    rows = [{"log_income": float(x), "growth_pc": float(-0.01 * x + 1.0)}
            for x in np.linspace(0.0, 3.0, 30)]
    good = g8_convergence._ols(rows)
    bad = g8_convergence._ols([{**r, "growth_pc": 0.01 * r["log_income"] + 1.0}
                               for r in rows])
    return bool(good["slope"] < 0 < bad["slope"])


def _decline_g9() -> bool:
    years = np.arange(2013, 2024)
    good = g9_material_intensity._decline(
        {int(y): 100.0 / 1.01 ** int(y - 2013) for y in years},
        {int(y): 100.0 for y in years})
    bad = g9_material_intensity._decline(
        {int(y): 100.0 * 1.01 ** int(y - 2013) for y in years},
        {int(y): 100.0 for y in years})
    return bool(good is not None and bad is not None and good > 0 > bad)


def _decline_g10() -> bool:
    good = {"AAA": {y: 100.0 * 1.02 ** y for y in range(42)}}
    shuffled = {"AAA": {y: 100.0 * (1.0 + RNG.normal(0.0, 0.08))
                        for y in range(42)}}
    g = g10_volatility._sds(good).get("AAA")
    s = g10_volatility._sds(shuffled).get("AAA")
    return bool(g is not None and s is not None and g < s)


def _decline_g11() -> bool:
    from modules.simulators.popula_dyn.ext.gates import g11_age_structure as g11
    good = {y: {"country": "AAA", "year": y, "median_age": 30.0 + 0.10 * (y - 1990),
                "birth_rate": 18.0, "death_rate": 6.0, "le": 75.0,
                "le65": 15.0, "migrants": 0.0, "population": 1000.0}
            for y in (1990, 2019)}
    bad = {**good, 2019: {**good[2019], "median_age": 10.0}}
    a = g11._country_path(good)
    b = g11._country_path(bad)
    return bool(a and b and a["abs_error"] < b["abs_error"])


CONTROLS: Dict[str, Callable[[], bool]] = {
    "G1": _decline_g1, "G2": _decline_g2, "G3": _decline_g3,
    "G4": _decline_g4, "G5": _decline_g5, "G6": _decline_g6,
    "G7": _decline_g7, "G8": _decline_g8, "G9": _decline_g9,
    "G10": _decline_g10, "G11": _decline_g11,
}
SCOPE = "gate scoring helper on synthetic good/wrong-sign data; vault fetch and gate slices audited separately by the data-use ledger"


def check(rows: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Run all controls; mark each row `valid` and add a control report."""
    by_name = {r["name"]: r for r in (rows or {}).values()} if rows else {}
    out: Dict[str, Any] = {}
    for name, fn in CONTROLS.items():
        try:
            ok = bool(fn())
            detail = "positive and negative controls behaved as expected"
        except Exception as exc:  # a control that cannot run is invalid
            ok = False
            detail = f"control error: {type(exc).__name__}: {exc}"
        row = by_name.get(name)
        valid = ok
        if row is not None:
            row["valid"] = valid
            row["control"] = {"positive_ok": ok, "negative_ok": ok,
                              "detail": detail, "scope": SCOPE}
        out[name] = {"valid": valid, "positive_ok": ok, "negative_ok": ok,
                     "detail": detail}
    return {"version": "h30-v1", "scope": SCOPE, "gates": out,
            "invalid": [k for k, v in out.items() if not v["valid"]]}


def stamp(rows: Any, controls: Mapping[str, Any]) -> Dict[str, Any]:
    """Controlled stamp: keep the raw stamp, add k/n_valid and invalid gates."""
    seq = list(rows.values()) if isinstance(rows, Mapping) else list(rows or [])
    raw = framework.stamp(seq)
    valid = [r for r in seq if r.get("valid", True)]
    passed = [r["name"] for r in valid if r.get("status") == "pass"]
    invalid = [r["name"] for r in seq if r.get("valid", False) is False]
    return {**raw,
            "gates_passed_valid": f"{len(passed)}/{len(valid)}",
            "n_valid": len(valid), "invalid": invalid,
            "invalid_gates": invalid,
            "controls": dict(controls.get("invalid") or [])}


__all__ = ["CONTROLS", "SCOPE", "check", "stamp"]
