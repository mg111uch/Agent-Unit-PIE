"""Country accounts layer (L1, H19).

SQLite is the only persistence path. The vault keeps the fetched raw files and
their checksums; this database keeps the aggregated country-year tables, so no
per-observation vault rows and no raw rasters are added.

Missing stays missing: a NULL value is absent from `country_year`, and every
balance row reports how many countries entered it. Nothing is filled with a
zero, and a residual is reported rather than forced away.

    conn = accounts.connect()
    accounts.reset(conn)
    ...
    coverage = accounts.compute_coverage(conn)
    balances = accounts.compute_balances(conn)
"""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from modules.simulators.popula_dyn.ext.analysis import model_gaps

VERSION = "h19-v1"
DEFAULT_DB = "country_accounts.db"
LABEL = "MECHANISTIC_SCENARIO"

#: Raw indicator keys -> unit and one-line definition. WDI codes live in the
#: fetcher; this table is the account-level vocabulary (shared with closed mode).
INDICATORS: Dict[str, Dict[str, str]] = {
    "population": {"unit": "people", "tier": "observed",
                   "definition": "WDI SP.POP.TOTL, total population."},
    "gdp_current": {"unit": "current US$", "tier": "observed",
                    "definition": "WDI NY.GDP.MKTP.CD, GDP at current prices."},
    "gdp_constant": {"unit": "constant 2015 US$", "tier": "observed",
                     "definition": "WDI NY.GDP.MKTP.KD, GDP at constant 2015 prices."},
    "investment": {"unit": "current US$", "tier": "observed",
                   "definition": "WDI NE.GDI.TOTL.CD, gross capital formation."},
    "savings": {"unit": "current US$", "tier": "observed",
                "definition": "WDI NY.GNS.ICTR.CD, gross savings."},
    "exports": {"unit": "current US$", "tier": "observed",
                "definition": "WDI BX.GSR.GNFS.CD, exports of goods and services."},
    "imports": {"unit": "current US$", "tier": "observed",
                "definition": "WDI BM.GSR.GNFS.CD, imports of goods and services."},
    "current_account": {"unit": "current US$", "tier": "observed",
                        "definition": "WDI BN.CAB.XOKA.CD, current account balance."},
    "net_migration": {"unit": "people", "tier": "observed",
                      "definition": "WDI SM.POP.NETM, net migration (five-year)."},
    "death_rate": {"unit": "deaths per 1,000 people", "tier": "observed",
                   "definition": "WDI SP.DYN.CDRT.IN, crude death rate."},
    "energy_use_pc": {"unit": "kg oil equivalent per person", "tier": "observed",
                      "definition": "WDI EG.USE.PCAP.KG.OE, energy use per capita."},
    "energy_imports_share": {"unit": "percent of energy use", "tier": "observed",
                             "definition": "WDI EG.IMP.CONS.ZS, net energy imports."},
    "electricity_production": {"unit": "kWh", "tier": "observed",
                               "definition": "WDI EG.ELC.PROD.KH (series ends 2011)."},
    "capital_stock": {"unit": "million 2017 US$ (PWT)", "tier": "observed",
                      "definition": "PWT 11.0 rnna, capital stock at constant national prices."},
    "real_gdp_pwt": {"unit": "million 2017 US$ (PWT)", "tier": "observed",
                     "definition": "PWT 11.0 rgdpna, real GDP at constant national prices."},
    "investment_share": {"unit": "share of GDP", "tier": "observed",
                         "definition": "PWT 11.0 csh_i, gross capital formation share."},
    "labor_share": {"unit": "share of GDP", "tier": "observed",
                    "definition": "PWT 11.0 labsh, labour compensation share."},
    "employment": {"unit": "millions", "tier": "observed",
                   "definition": "PWT 11.0 emp, employment."},
    "depreciation_rate": {"unit": "share per year", "tier": "observed",
                          "definition": "PWT 11.0 delta, average depreciation rate."},
    "energy_use_total": {"unit": "kg oil equivalent", "tier": "derived",
                         "definition": "energy_use_pc * population, same year."},
    "energy_production": {"unit": "kg oil equivalent", "tier": "derived",
                          "definition": "energy_use_total * (1 - energy_imports_share/100)."},
}
#: Indicators that are additive across countries; only these get a world total.
ADDITIVE = ("population", "gdp_current", "gdp_constant", "investment",
            "savings", "exports", "imports", "current_account",
            "net_migration", "electricity_production", "energy_use_total",
            "energy_production", "capital_stock", "real_gdp_pwt", "employment")
#: Indicators that are not additive, so no coverage share is computed.
NON_ADDITIVE = ("energy_use_pc", "energy_imports_share", "investment_share",
                "labor_share", "depreciation_rate", "death_rate")

SCHEMA = """
CREATE TABLE country (
  code TEXT PRIMARY KEY, country_id TEXT, name TEXT, region TEXT,
  income TEXT, boundary_type TEXT, historical INTEGER,
  verified_from TEXT);
CREATE TABLE country_year (
  code TEXT, year INTEGER, indicator TEXT, value REAL, unit TEXT,
  source_id TEXT, sha256 TEXT, definition TEXT, tier TEXT,
  PRIMARY KEY (code, year, indicator));
CREATE TABLE world_total (
  indicator TEXT, year INTEGER, value REAL, source_id TEXT,
  definition TEXT, PRIMARY KEY (indicator, year));
CREATE TABLE coverage (
  indicator TEXT, year INTEGER, countries INTEGER, covered REAL,
  world_total REAL, coverage_share REAL, basis TEXT,
  PRIMARY KEY (indicator, year));
CREATE TABLE balances (
  scope TEXT, year INTEGER, check_name TEXT, lhs REAL, rhs REAL,
  residual REAL, residual_share REAL, denominator TEXT,
  n_countries INTEGER, status TEXT, note TEXT,
  PRIMARY KEY (scope, year, check_name));
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX country_year_indicator ON country_year (indicator, year);
"""


def db_path(root: Optional[str | Path] = None) -> Path:
    from modules.data_vault.store import data_root
    return Path(root or data_root()) / DEFAULT_DB


def connect(path: Optional[str | Path] = None) -> sqlite3.Connection:
    target = Path(path or db_path())
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    return conn


def reset(conn: sqlite3.Connection) -> None:
    for name in ("country", "country_year", "world_total", "coverage",
                 "balances", "meta"):
        conn.execute(f"DROP TABLE IF EXISTS {name}")
    conn.executescript(SCHEMA)
    conn.commit()


def _upsert(conn: sqlite3.Connection, table: str, rows: Iterable[Mapping[str, Any]],
            keys: Sequence[str]) -> int:
    count = 0
    for row in rows:
        cols = [k for k in row]
        marks = ",".join("?" for _ in cols)
        updates = ",".join(f"{c}=excluded.{c}" for c in cols if c not in keys)
        sql = (f"INSERT INTO {table} ({','.join(cols)}) VALUES ({marks}) "
               f"ON CONFLICT ({','.join(keys)}) DO UPDATE SET {updates}")
        conn.execute(sql, [row[c] for c in cols])
        count += 1
    conn.commit()
    return count


def write_countries(conn: sqlite3.Connection,
                    countries: Iterable[Mapping[str, Any]]) -> int:
    return _upsert(conn, "country", countries, ("code",))


def write_series(conn: sqlite3.Connection, indicator: str,
                 series: Mapping[str, Mapping[int, float]], *,
                 source_id: str, sha256: Optional[str],
                 unit: Optional[str] = None,
                 definition: Optional[str] = None,
                 tier: Optional[str] = None) -> int:
    meta = INDICATORS.get(indicator, {})
    rows = ({"code": code, "year": int(year), "indicator": indicator,
             "value": float(value), "unit": unit or meta.get("unit", ""),
             "source_id": source_id, "sha256": sha256,
             "definition": definition or meta.get("definition", ""),
             "tier": tier or meta.get("tier", "observed")}
            for code, by_year in series.items()
            for year, value in by_year.items())
    return _upsert(conn, "country_year", rows, ("code", "year", "indicator"))


def write_world_total(conn: sqlite3.Connection, indicator: str, year: int,
                      value: float, source_id: str,
                      definition: str = "") -> None:
    _upsert(conn, "world_total", [{
        "indicator": indicator, "year": int(year), "value": float(value),
        "source_id": source_id, "definition": definition}],
        ("indicator", "year"))


def set_meta(conn: sqlite3.Connection, values: Mapping[str, Any]) -> None:
    _upsert(conn, "meta", [{"key": str(k), "value": str(v)}
                           for k, v in values.items()], ("key",))


def series(conn: sqlite3.Connection, indicator: str,
           year: Optional[int] = None) -> Dict[str, Any]:
    sql = "SELECT code, year, value FROM country_year WHERE indicator=?"
    args: List[Any] = [indicator]
    if year is not None:
        sql += " AND year=?"
        args.append(int(year))
    out: Dict[str, Any] = defaultdict(dict) if year is None else {}
    for row in conn.execute(sql, args):
        if year is None:
            out[row["code"]][row["year"]] = row["value"]
        else:
            out[row["code"]] = row["value"]
    return out


def _latest_year(conn: sqlite3.Connection, indicators: Sequence[str],
                 min_countries: int = 60) -> Optional[int]:
    """Latest year in which at least `min_countries` report every indicator."""
    sets = []
    for indicator in indicators:
        rows = conn.execute(
            "SELECT DISTINCT code, year FROM country_year WHERE indicator=?",
            (indicator,)).fetchall()
        by_year: Dict[int, set] = defaultdict(set)
        for row in rows:
            by_year[row["year"]].add(row["code"])
        sets.append(by_year)
    if not sets:
        return None
    common = set(sets[0])
    for by_year in sets[1:]:
        common &= set(by_year)
    for year in sorted(common, reverse=True):
        count = min(len(by_year[year]) for by_year in sets)
        if count >= min_countries:
            return int(year)
    return None


def _sums(conn: sqlite3.Connection, indicators: Sequence[str],
          year: int) -> Dict[str, Dict[str, Any]]:
    out = {}
    for indicator in indicators:
        rows = conn.execute(
            "SELECT code, value FROM country_year WHERE indicator=? AND year=?",
            (indicator, int(year))).fetchall()
        out[indicator] = {"values": {r["code"]: r["value"] for r in rows},
                          "sum": sum(r["value"] for r in rows),
                          "n": len(rows)}
    return out


def _paired_sums(conn: sqlite3.Connection, indicators: Sequence[str],
                 year: int) -> Dict[str, Any]:
    """Sums over the countries that report every indicator in the same year."""
    data = _sums(conn, indicators, year)
    common = set.intersection(*(set(data[i]["values"]) for i in indicators))
    sums = {i: sum(data[i]["values"][c] for c in common) for i in indicators}
    return {"codes": common, "sums": sums, "n": len(common)}


def derive_energy(conn: sqlite3.Connection) -> int:
    """Write total energy use and production from use-per-capita and imports."""
    pop = series(conn, "population")
    use_pc = series(conn, "energy_use_pc")
    share = series(conn, "energy_imports_share")
    total, produced = {}, {}
    for code, years in use_pc.items():
        for year, per_capita in years.items():
            people = (pop.get(code) or {}).get(year)
            if people is None:
                continue
            value = per_capita * people
            total.setdefault(code, {})[year] = value
            net_share = (share.get(code) or {}).get(year)
            if net_share is not None:
                produced.setdefault(code, {})[year] = value * (
                    1.0 - net_share / 100.0)
    written = write_series(conn, "energy_use_total", total,
                           source_id="derived:wdi+vault",
                           sha256=None, tier="derived")
    written += write_series(conn, "energy_production", produced,
                            source_id="derived:wdi+vault", sha256=None,
                            tier="derived")
    return written


def compute_coverage(conn: sqlite3.Connection,
                     year: Optional[int] = None) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for indicator in sorted(INDICATORS):
        if year is None:
            latest = conn.execute(
                "SELECT MAX(year) AS year FROM country_year WHERE indicator=?",
                (indicator,)).fetchone()["year"]
        else:
            latest = conn.execute(
                "SELECT MAX(year) AS year FROM country_year "
                "WHERE indicator=? AND year=?", (indicator, int(year))
            ).fetchone()["year"]
        if latest is None:
            continue
        values = series(conn, indicator, int(latest))
        covered = sum(values.values())
        if year is None:
            total_row = conn.execute(
                "SELECT value FROM world_total WHERE indicator=? AND year<=? "
                "ORDER BY year DESC LIMIT 1",
                (indicator, int(latest))).fetchone()
        else:
            total_row = conn.execute(
                "SELECT value FROM world_total WHERE indicator=? AND year=?",
                (indicator, int(latest))).fetchone()
        total = total_row["value"] if total_row else None
        if indicator in ADDITIVE and total:
            share = covered / total
            basis = "sum of reporting countries / same-definition world total"
        elif indicator in ADDITIVE:
            share = None
            basis = "world total is zero or absent; share undefined"
        elif indicator in NON_ADDITIVE:
            share = None
            basis = "per-capita or rate indicator: not additive"
        else:
            total = None
            share = None
            basis = "no identical-definition world total"
        rows.append({"indicator": indicator, "year": int(latest),
                     "countries": len(values), "covered": covered,
                     "world_total": total, "coverage_share": share,
                     "basis": basis})
    return rows


def write_coverage(conn: sqlite3.Connection,
                   rows: Iterable[Mapping[str, Any]]) -> int:
    return _upsert(conn, "coverage", rows, ("indicator", "year"))


#: H23 task 6: why the world materials balance stays blocked. Eurostat DMC is
#: domestic material *use* in the EU, so it cannot close a world extraction vs
#: use check; no global extraction series is in the vault.
MATERIALS_BALANCE_NOTE = (
    "Eurostat env_ac_mfa (fetched for H23) reports EU domestic material "
    "consumption, not global extraction, so it cannot close a world balance. "
    "H27 registered the UNEP IRP Global Material Flows file from the manual "
    "inbox, so the world balance is computed in "
    "`ext/earth/materials_balance.py` (DE vs DMC with the residual reported). "
    "A city-level material series and an MRIO table are still absent, so city "
    "shares stay missing.")


def _balance(scope: str, year: int, name: str, lhs: float, rhs: float,
             denominator: float, n: int, tol: float,
             note: str) -> Dict[str, Any]:
    residual = lhs - rhs
    share = residual / denominator if denominator else None
    if share is None:
        status = "missing"
    elif abs(share) <= tol:
        status = "closed"
    else:
        status = "residual"
    return {"scope": scope, "year": int(year), "check_name": name,
            "lhs": lhs, "rhs": rhs, "residual": residual,
            "residual_share": share, "denominator": float(denominator),
            "n_countries": int(n), "status": status, "note": note}


def compute_balances(conn: sqlite3.Connection,
                     year: Optional[int] = None) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    gdp = conn.execute(
        "SELECT year, value FROM world_total WHERE indicator='gdp_current' "
        "ORDER BY year DESC LIMIT 1").fetchone()
    pop = conn.execute(
        "SELECT year, value FROM world_total WHERE indicator='population' "
        "ORDER BY year DESC LIMIT 1").fetchone()
    world_gdp = gdp["value"] if gdp else None
    world_pop = pop["value"] if pop else None

    def gdp_for(at: int) -> Optional[float]:
        row = conn.execute(
            "SELECT value FROM world_total WHERE indicator='gdp_current' "
            "AND year=?", (int(at),)).fetchone()
        return row["value"] if row else world_gdp

    checks = (
        ("trade", ("exports", "imports"), 120, 0.02,
         "World exports vs imports; FOB/CIF valuation and reporting gaps."),
        ("capital", ("current_account",), 100, 0.01,
         "Sum of current-account balances vs zero; statistical discrepancy."),
        ("savings_investment", ("savings", "investment"), 60, 0.02,
         "World savings vs gross capital formation."),
        ("energy", ("energy_use_total", "energy_production"), 60, 0.05,
         "Derived production vs use in kg oil equivalent."),
        ("migration", ("net_migration",), 100, 0.001,
         "Sum of net migration vs zero, relative to world population."),
    )
    for name, indicators, minimum, tol, note in checks:
        at = (int(year) if year is not None
              else _latest_year(conn, indicators, min_countries=minimum))
        if at is None:
            continue
        sums = _sums(conn, indicators, at)
        if any(not sums[i]["n"] for i in indicators):
            continue
        if name == "trade":
            paired = _paired_sums(conn, indicators, at)
            lhs, rhs = paired["sums"]["exports"], paired["sums"]["imports"]
            n = paired["n"]
            denominator = max(abs(lhs), abs(rhs), 1.0)
        elif name == "capital":
            lhs, rhs = sums["current_account"]["sum"], 0.0
            n = sums["current_account"]["n"]
            denominator = abs(gdp_for(at) or 1.0)
        elif name == "savings_investment":
            paired = _paired_sums(conn, indicators, at)
            lhs, rhs = paired["sums"]["savings"], paired["sums"]["investment"]
            n = paired["n"]
            denominator = abs(gdp_for(at) or 1.0)
        elif name == "energy":
            paired = _paired_sums(conn, indicators, at)
            lhs = paired["sums"]["energy_production"]
            rhs = paired["sums"]["energy_use_total"]
            n = paired["n"]
            denominator = max(abs(rhs), 1.0)
        else:
            lhs, rhs = sums["net_migration"]["sum"], 0.0
            n = sums["net_migration"]["n"]
            denominator = abs(world_pop or 1.0)
        rows.append(_balance("world", at, name, lhs, rhs, denominator, n,
                             tol, note))

    rows.append({"scope": "world", "year": int(year or 0),
                 "check_name": "materials",
                 "lhs": None, "rhs": None, "residual": None,
                 "residual_share": None, "denominator": "",
                 "n_countries": 0, "status": "missing",
                 "note": MATERIALS_BALANCE_NOTE})
    return rows


def write_balances(conn: sqlite3.Connection,
                   rows: Iterable[Mapping[str, Any]]) -> int:
    return _upsert(conn, "balances", rows, ("scope", "year", "check_name"))


def coverage_report(conn: sqlite3.Connection,
                    year: Optional[int] = None) -> Dict[str, Any]:
    sql = "SELECT * FROM coverage ORDER BY indicator"
    rows = [dict(r) for r in conn.execute(sql).fetchall()]
    if year is not None:
        rows = [r for r in rows if r["year"] == int(year)]
    total = conn.execute("SELECT COUNT(*) AS n FROM country").fetchone()["n"]
    summary = {}
    for key in ("population", "gdp_current", "gdp_constant"):
        row = next((r for r in rows if r["indicator"] == key), None)
        if row:
            summary[key] = {"year": row["year"], "countries": row["countries"],
                            "covered": row["covered"],
                            "world_total": row["world_total"],
                            "share": row["coverage_share"]}
    return {"countries": total, "summary": summary, "indicators": rows}


def balance_report(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM balances ORDER BY check_name").fetchall()]


def gap_rows(balances: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for bal in balances:
        name = bal["check_name"]
        share = bal.get("residual_share")
        if bal.get("status") == "missing":
            if name == "materials":
                status = "documented"
                finding = ("the H19 accounts carry no material series; H27 "
                           "computes the world extraction/use balance from the "
                           "manual UNEP drop and reports the residual")
            else:
                status = "blocked"
                finding = f"the world {name} balance cannot be checked: {bal['note']}"
        elif bal.get("status") == "closed":
            status = "documented"
            finding = (f"the world {name} balance closes within tolerance; "
                       "the residual is reported, not removed")
        else:
            status = "open"
            finding = (f"the world {name} balance leaves a residual; it is "
                       "reported, not forced to zero")
        rows.append(model_gaps.entry(
            f"h19_balance_{name}", "earth", finding,
            {"year": bal.get("year"), "lhs": bal.get("lhs"),
             "rhs": bal.get("rhs"), "residual": bal.get("residual"),
             "residual_share": share, "n_countries": bal.get("n_countries"),
             "status": bal.get("status")},
            status=status, source="H19 task 3",
            action="residual visible in data/reports/h19_accounts.json"))
    return rows


__all__ = ["VERSION", "LABEL", "INDICATORS", "ADDITIVE", "NON_ADDITIVE",
           "MATERIALS_BALANCE_NOTE",
           "SCHEMA", "db_path", "connect", "reset", "write_countries",
           "write_series", "write_world_total", "set_meta", "series",
           "derive_energy", "compute_coverage", "write_coverage",
           "compute_balances", "write_balances", "coverage_report",
           "balance_report", "gap_rows"]
