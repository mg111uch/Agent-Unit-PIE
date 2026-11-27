"""Selectable open-city flows (H29, task 1).

Closed-city mode is the legacy engine: no migration, no capital inflow, no
trade. ``open_city_mode = "open"`` adds three reported flows from observed or
derived context:

* net migration, from census population change minus natural increase;
* capital inflow, tied to the national investment share from H19 accounts;
* trade, an exogenous national context path (GDP growth) that is reported but
  never silently added to output.

Every flow is recorded; conservation is checked by ``conservation_residual``.
All runs are ``MECHANISTIC_SCENARIO``; no parameter is fitted to a gate.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

EPS = 1e-12
MODES = ("closed", "open")
COUNTRY = "IND"
DEFAULT_MIGRATION_RATE = 0.0
DEFAULT_INFLOW_SHARE = 0.0
DEFAULT_TRADE_SHARE = 0.0


def validate_mode(mode: Any) -> str:
    key = str(mode or "closed").strip().lower()
    if key not in MODES:
        raise ValueError(f"open_city_mode must be one of {MODES}")
    return key


def _arr(x: Any, n: int) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    return np.broadcast_to(a, (n,)) if a.ndim == 0 else a


def census_migration_rate(city: str = "delhi_ua", conn=None) -> Dict[str, Any]:
    """Annual net-migration rate from census change minus natural increase.

    Population observations are decennial or annual vault rows; the rate is
    annualised between consecutive observed years. Natural increase uses the
    H19 crude birth/death rates for the country. The result is `derived`: census
    change is observed, but its decomposition is not.
    """
    from modules.model_discovery import backcast
    from modules.simulators.popula_dyn.ext.earth import accounts

    rows = backcast.series_rows(city, "population")
    if conn is None:
        conn = accounts.connect(accounts.db_path())
    birth = accounts.series(conn, "birth_rate")
    death = accounts.series(conn, "death_rate")
    rates = []
    for prev, nxt in zip(rows, rows[1:]):
        y0, y1 = int(prev["year"]), int(nxt["year"])
        if y1 <= y0 or prev["value"] <= 0:
            continue
        growth = (float(nxt["value"]) / float(prev["value"])) \
            ** (1.0 / (y1 - y0)) - 1.0
        natural = ((birth.get(COUNTRY) or {}).get(y0)
                   or (birth.get(COUNTRY) or {}).get(y1) or 0.0) \
            - ((death.get(COUNTRY) or {}).get(y0)
               or (death.get(COUNTRY) or {}).get(y1) or 0.0)
        rates.append(float(growth) - float(natural) / 1000.0)
    if not rates:
        return {"rate": None, "n": 0, "truth": "missing",
                "note": "no consecutive observed population pair"}
    return {"rate": float(np.median(rates)), "n": len(rates),
            "truth": "derived", "scope": "city", "city": city,
            "note": "annualised census change minus H19 natural increase"}


def national_context(conn=None) -> Dict[str, Any]:
    """Observed national investment share and GDP growth from H19 accounts."""
    from modules.simulators.popula_dyn.ext.earth import accounts
    if conn is None:
        conn = accounts.connect(accounts.db_path())
    inv = accounts.series(conn, "investment")
    gdp = accounts.series(conn, "gdp_constant")
    share = {}
    for code, series in inv.items():
        for year, value in series.items():
            g = (gdp.get(code) or {}).get(year)
            if g and g > 0:
                share[int(year)] = float(value) / float(g)
    growth = {}
    for code, series in gdp.items():
        years = sorted(series)
        for y0, y1 in zip(years, years[1:]):
            if series[y0] > 0:
                growth[int(y1)] = float(series[y1]) / float(series[y0]) - 1.0
    return {"investment_share": share, "gdp_growth": growth,
            "source_id": "pwt_110", "truth": "observed"}


class OpenCitySystem:
    """Selectable flow hook; inert unless ``open_city_mode = "open"``."""

    def __init__(self, config: Mapping[str, Any], n: int,
                 params_fn=None):
        cfg = dict(config or {})
        self.mode = validate_mode(cfg.get("open_city_mode", "closed"))
        self.enabled = self.mode == "open"
        self.n = int(n)
        self.cfg = dict(cfg.get("open_city") or {})
        self.params_fn = params_fn or (lambda name, default: default)
        self.context: Dict[str, Any] = {}
        self.last: Dict[str, Any] = {}
        self.cumulative: Dict[str, np.ndarray] = {
            "migration": np.zeros(self.n),
            "capital_inflow": np.zeros(self.n),
            "trade": np.zeros(self.n)}

    def initialize(self, city: str = "delhi_ua", conn=None) -> None:
        if not self.enabled:
            return
        observed = census_migration_rate(city, conn)
        rate = observed["rate"]
        self.context = {
            "migration": observed,
            "national": national_context(conn),
            "city": city,
        }
        self.migration_rate = _arr(
            self.cfg.get("migration_rate",
                         rate if rate is not None
                         else DEFAULT_MIGRATION_RATE), self.n)
        self.inflow_share = _arr(
            self.cfg.get("capital_inflow_share", DEFAULT_INFLOW_SHARE), self.n)
        self.trade_share = _arr(
            self.cfg.get("trade_share", DEFAULT_TRADE_SHARE), self.n)

    def step(self, year: int, population: np.ndarray,
             output: np.ndarray, capital: np.ndarray) -> Dict[str, Any]:
        if not self.enabled:
            return {"migration": np.zeros(self.n),
                    "capital_inflow": np.zeros(self.n),
                    "trade": np.zeros(self.n)}
        pop = np.atleast_1d(np.asarray(population, dtype=float))
        out = np.atleast_1d(np.asarray(output, dtype=float))
        cap = np.atleast_1d(np.asarray(capital, dtype=float))
        migration = pop * self.migration_rate
        share = (self.context.get("national") or {}).get(
            "investment_share", {}).get(int(year))
        if share is None:
            values = (self.context.get("national") or {}).get(
                "investment_share", {}).values()
            share = float(np.median(list(values))) if values else 0.0
        inflow = self.inflow_share * float(share) * cap
        growth = (self.context.get("national") or {}).get(
            "gdp_growth", {}).get(int(year), 0.0)
        trade = self.trade_share * float(growth) * out
        flows = {"migration": migration, "capital_inflow": inflow,
                 "trade": trade, "year": int(year)}
        for key in ("migration", "capital_inflow", "trade"):
            self.cumulative[key] = self.cumulative[key] \
                + np.atleast_1d(np.asarray(flows[key], dtype=float))
        self.last = flows
        return flows

    def migration(self, population: np.ndarray) -> np.ndarray:
        """Scalar-path migration flow (cohort mode already uses the rate)."""
        if not self.enabled:
            return np.zeros(self.n)
        return np.asarray(population, dtype=float) * self.migration_rate

    def migration_rate_for(self) -> np.ndarray:
        """Rate fed to the cohort demography hook, avoiding double counting."""
        return np.zeros(self.n) if not self.enabled else self.migration_rate

    def describe(self) -> Dict[str, Any]:
        return {
            "mode": self.mode, "enabled": self.enabled,
            "city": self.context.get("city"),
            "migration_rate": (None if not self.enabled else
                               [float(x) for x in self.migration_rate]),
            "capital_inflow_share": (None if not self.enabled else
                                     [float(x) for x in self.inflow_share]),
            "trade_share": (None if not self.enabled else
                            [float(x) for x in self.trade_share]),
            "context": (None if not self.enabled else {
                "city": self.context.get("city"),
                "migration_observations": (self.context.get("migration")
                                           or {}).get("n"),
                "national_source": (self.context.get("national") or {}).get(
                    "source_id")}),
            "truth": "MECHANISTIC_SCENARIO",
        }


def conservation_residual(before: Mapping[str, np.ndarray],
                          flows: Mapping[str, Any],
                          after: Mapping[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """People: stock change - (births - deaths + migration). Capital likewise."""
    pop0, pop1 = np.asarray(before["population"], float), \
        np.asarray(after["population"], float)
    cap0, cap1 = np.asarray(before["capital"], float), \
        np.asarray(after["capital"], float)
    return {
        "people": pop1 - pop0 - (np.asarray(flows["births"], float)
                                 - np.asarray(flows["deaths"], float)
                                 + np.asarray(flows["migration"], float)),
        "capital": cap1 - cap0 - (np.asarray(flows["reinvestment"], float)
                                  + np.asarray(flows["capital_inflow"], float)
                                  - np.asarray(flows["depreciation"], float)),
    }


__all__ = ["MODES", "OpenCitySystem", "conservation_residual",
           "census_migration_rate", "national_context", "validate_mode"]
