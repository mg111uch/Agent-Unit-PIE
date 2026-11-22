"""Global city layer (L2, H24): one SQLite table for every city row.

Three boundary families live in the same table but are never mixed: GHSL urban
centres (~11.4k, global), Eurostat Urban Audit cities/FUAs (EU, population only)
and the 20 H05 Indian urban agglomerations (Census 2011). A row says which
boundary it is, which country it belongs to and which manifest source every
value came from; a value with no source stays NULL.

    from modules.simulators.popula_dyn.ext.cities import table
    payload = table.build()
    row = table.resolve("city:ghsl:7963")

Output for a city is `derived` where it exists at all: the GHSL GDP is a
downscaled PPP raster sum, not a city account. No city has an observed output.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from modules.data_vault import tiers
from modules.data_vault.fetchers import ghsl, urban_audit
from modules.data_vault.store import VaultStore, data_root

VERSION = "h24-v1"
DEFAULT_DB = "city_layer.db"
PREFIX = "city:"
TIER_FEATURES = ("population", "income", "density")
#: H05 ids whose GHSL urban centre carries a different name.
GHSL_ALIASES = {"delhi_ua": ["new delhi"]}
#: H05 rows keep their Census UA tier; these columns are copied only when the
#: source scope is the city itself (the seed records a district scope).
CITY_SCOPE = "city"

SCHEMA = """
CREATE TABLE city (
    city_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    country_id TEXT,
    country_iso3 TEXT,
    country_name TEXT,
    boundary_type TEXT NOT NULL,
    boundary_note TEXT,
    population REAL,
    population_year INTEGER,
    area_km2 REAL,
    density REAL,
    built_up_km2 REAL,
    road_km REAL,
    gdp_total_ppp REAL,
    gdp_pc_ppp REAL,
    gdp_year INTEGER,
    income_class TEXT,
    region TEXT,
    tier TEXT,
    tier_source TEXT,
    tier_ambiguous INTEGER,
    counterpart_id TEXT,
    output_truth TEXT,
    method TEXT
);
CREATE TABLE city_source (
    city_id TEXT NOT NULL,
    field TEXT NOT NULL,
    source_id TEXT NOT NULL,
    truth TEXT NOT NULL,
    PRIMARY KEY (city_id, field, source_id)
);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX city_country ON city(country_iso3, boundary_type);
CREATE INDEX city_tier ON city(tier);
"""

#: Column -> truth tier for the rows this layer writes.
TRUTH = {
    "population": "observed", "area_km2": "derived", "density": "derived",
    "built_up_km2": "derived", "road_km": "derived",
    "gdp_total_ppp": "derived", "gdp_pc_ppp": "derived",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def db_path(root: Optional[str | Path] = None) -> Path:
    return Path(root or data_root()) / DEFAULT_DB


def connect(path: Optional[str | Path] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path or db_path()))
    conn.row_factory = sqlite3.Row
    return conn


def reset(conn: sqlite3.Connection) -> None:
    for name in ("city_source", "city", "meta"):
        conn.execute(f"DROP TABLE IF EXISTS {name}")
    conn.executescript(SCHEMA)
    conn.commit()


def to_city(city_id: str) -> str:
    text = str(city_id or "").strip()
    return text if text.startswith(PREFIX) else f"{PREFIX}{text}"


def bare(city_id: str) -> str:
    return str(city_id or "").strip().removeprefix(PREFIX)


def resolve(city_id: str, conn: Optional[sqlite3.Connection] = None
            ) -> Optional[Dict[str, Any]]:
    """`city:<id>` (or a bare id) -> row, or None when the city is unknown."""
    own = conn is None
    conn = conn or connect()
    try:
        row = conn.execute("SELECT * FROM city WHERE city_id = ?",
                           (bare(city_id),)).fetchone()
        return dict(row) if row else None
    finally:
        if own:
            conn.close()


def rows(conn: Optional[sqlite3.Connection] = None, *,
         where: str = "", params: Sequence[Any] = ()
         ) -> List[Dict[str, Any]]:
    own = conn is None
    conn = conn or connect()
    sql = "SELECT * FROM city" + (f" WHERE {where}" if where else "")
    sql += " ORDER BY city_id"
    try:
        return [dict(r) for r in conn.execute(sql, tuple(params))]
    finally:
        if own:
            conn.close()


def city_ids(conn: Optional[sqlite3.Connection] = None) -> List[str]:
    return [r["city_id"] for r in rows(conn)]


def source_of(city_id: str, field: str,
              conn: Optional[sqlite3.Connection] = None) -> Optional[str]:
    own = conn is None
    conn = conn or connect()
    try:
        found = conn.execute(
            "SELECT source_id FROM city_source WHERE city_id=? AND field=? "
            "ORDER BY source_id", (bare(city_id), field)).fetchone()
        return found["source_id"] if found else None
    finally:
        if own:
            conn.close()


def _countries(country_db: Optional[str | Path]) -> Dict[str, str]:
    path = Path(country_db or Path("data") / "country_accounts.db")
    if not path.is_file():
        return {}
    conn = sqlite3.connect(path)
    try:
        return {code: name for code, name in
                conn.execute("SELECT code, name FROM country")}
    finally:
        conn.close()


def _ghsl(store: VaultStore, country_db: Optional[str | Path]
          ) -> List[Dict[str, Any]]:
    if not all(store.source(s.source_id) for s in ghsl.SPECS.values()):
        return []
    out = []
    for raw in ghsl.city_rows(store, country_db):
        out.append({
            "city_id": raw["city_id"], "name": raw["name"],
            "country_iso3": raw["country"], "boundary_type": raw["boundary_type"],
            "boundary_note": "GHSL UCDB R2024A urban centre (2025 boundary)",
            "population": raw["population"],
            "population_year": raw["population_year"],
            "area_km2": raw["area_km2"], "density": raw["density"],
            "built_up_km2": raw["built_up_km2"], "road_km": raw["road_km"],
            "gdp_total_ppp": raw["gdp_total_ppp"],
            "gdp_pc_ppp": raw["gdp_pc_ppp"], "gdp_year": raw["gdp_year"],
            "income_class": raw["income_class"], "region": raw["region"],
            "output_truth": "derived" if raw["gdp_total_ppp"] else None,
            "method": raw["method"],
            "sources": {field: f"ghsl_ucdb_{theme}"
                        for field, theme in (
                            ("population", "general"), ("area_km2", "general"),
                            ("density", "general"),
                            ("built_up_km2", "built"),
                            ("road_km", "infrastructure"),
                            ("gdp_total_ppp", "socioeconomic"),
                            ("gdp_pc_ppp", "socioeconomic"),
                            ("income_class", "general"),
                            ("region", "general"))},
        })
    return out


def _eurostat(store: VaultStore) -> List[Dict[str, Any]]:
    out = []
    for key in urban_audit.SPECS:
        entry = store.source(urban_audit.SPECS[key].source_id)
        if not entry:
            continue
        for raw in urban_audit.parse(store.root / entry["raw_path"], key):
            out.append({
                "city_id": raw["city_id"], "name": raw["name"],
                "country_iso3": raw["country"],
                "boundary_type": raw["boundary_type"],
                "boundary_note": ("Eurostat cross-border functional urban area"
                                  if raw["cross_border"] else
                                  f"Eurostat Urban Audit {key} boundary"),
                "population": raw["population"],
                "population_year": raw["population_year"],
                "area_km2": None, "density": None, "built_up_km2": None,
                "road_km": None, "gdp_total_ppp": None, "gdp_pc_ppp": None,
                "gdp_year": None, "income_class": None, "region": None,
                "output_truth": None,
                "method": raw["method"],
                "sources": {"population": raw["source_id"]},
            })
    return out


def _h05(store: VaultStore) -> List[Dict[str, Any]]:
    path = store.root / "cities.json"
    if not path.is_file():
        return []
    out = []
    for city in json.loads(path.read_text()).get("cities") or []:
        city_scope = city.get("district_scope") == CITY_SCOPE
        population = city.get("population")
        area = city.get("area_km2") if city_scope else None
        out.append({
            "city_id": city["city_id"], "name": city["name"],
            "aliases": list(city.get("aliases") or []),
            "country_iso3": "IND", "boundary_type": "administrative",
            "boundary_note": ("Census 2011 urban agglomeration; area is a "
                              "district value and is not copied to city scope"
                              if not city_scope else
                              "Census 2011 urban agglomeration"),
            "population": population, "population_year": 2011,
            "area_km2": area,
            "density": (population / area if population and area else None),
            "built_up_km2": None, "road_km": None,
            "gdp_total_ppp": None, "gdp_pc_ppp": None, "gdp_year": None,
            "income_class": None, "region": None, "output_truth": None,
            "method": "Census 2011 Primary Census Abstract, urban agglomeration",
            "tier": city.get("tier"),
            "tier_ambiguous": city.get("tier_ambiguous"),
            "sources": {"population": "census_ua_pca",
                        **({"area_km2": "census_a01"} if area else {})},
        })
    return out


def _norm(text: str) -> str:
    import unicodedata
    folded = unicodedata.normalize("NFKD", str(text or ""))
    ascii_text = folded.encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalnum() else " " for c in ascii_text).split())


def _match_h05(h05: List[Dict[str, Any]], ghsl_rows: List[Dict[str, Any]]
               ) -> Dict[str, str]:
    """H05 city id -> GHSL urban-centre id, by name/alias (18 of 20 match;
    Ghaziabad is inside the Delhi urban centre and stays unmatched)."""
    india = {_norm(r["name"]): r["city_id"] for r in ghsl_rows
             if r["country_iso3"] == "IND"}
    matched = {}
    for city in h05:
        keys = [_norm(city["name"]), _norm(city["city_id"])] + [
            _norm(a) for a in (city.get("aliases") or [])] + [
            _norm(a) for a in GHSL_ALIASES.get(city["city_id"], [])]
        hit = next((india[k] for k in keys if k in india), None)
        if hit:
            matched[city["city_id"]] = hit
    return matched


def build(conn: Optional[sqlite3.Connection] = None, *,
          store: Optional[VaultStore] = None,
          country_db: Optional[str | Path] = None) -> Dict[str, Any]:
    """Rebuild the city table from the vault; returns the counts written."""
    store = store or VaultStore()
    own = conn is None
    conn = conn or connect()
    reset(conn)
    countries = _countries(country_db)
    ghsl_rows = _ghsl(store, country_db)
    h05_rows = _h05(store)
    layer = ghsl_rows + _eurostat(store) + h05_rows

    pool = [{"city_id": r["city_id"], "population": r["population"],
             "income": r["gdp_pc_ppp"], "density": r["density"]}
            for r in ghsl_rows]
    tier_payload = tiers.assign(pool, features=TIER_FEATURES)
    matched = _match_h05(h05_rows, ghsl_rows)
    h05_tier = {r["city_id"]: (r.get("tier"), r.get("tier_ambiguous"))
                for r in h05_rows}
    h05_by_id = {r["city_id"]: r for r in h05_rows}
    for row in layer:
        assignment = tier_payload["cities"].get(row["city_id"]) or {}
        row["tier"] = assignment.get("tier")
        row["tier_source"] = "global_rule" if assignment else None
        row["tier_ambiguous"] = assignment.get("ambiguous")
        row["counterpart_id"] = None

    for row in h05_rows:
        tier, ambiguous = h05_tier[row["city_id"]]
        row["tier"] = tier
        row["tier_ambiguous"] = ambiguous
        row["tier_source"] = "h05" if tier else None
    for h05_id, ghsl_id in matched.items():
        target = next(r for r in layer if r["city_id"] == ghsl_id)
        target["tier"] = h05_by_id[h05_id].get("tier")
        target["tier_source"] = "h05"
        target["tier_ambiguous"] = bool(
            h05_by_id[h05_id].get("tier_ambiguous"))
        target["counterpart_id"] = h05_id
        h05_by_id[h05_id]["counterpart_id"] = ghsl_id

    columns = ("city_id name country_id country_iso3 country_name boundary_type "
               "boundary_note population population_year area_km2 density "
               "built_up_km2 road_km gdp_total_ppp gdp_pc_ppp gdp_year "
               "income_class region tier tier_source tier_ambiguous "
               "counterpart_id output_truth method").split()
    payload = []
    for row in layer:
        code = row.get("country_iso3")
        row["country_id"] = f"country:{code}" if code else None
        row["country_name"] = countries.get(code) if code else None
        payload.append(tuple(row.get(c) for c in columns))
        for field, source_id in sorted((row.get("sources") or {}).items()):
            conn.execute(
                "INSERT OR IGNORE INTO city_source VALUES (?,?,?,?)",
                (row["city_id"], field, source_id,
                 TRUTH.get(field, "derived")))
    conn.executemany(
        f"INSERT INTO city ({', '.join(columns)}) "
        f"VALUES ({', '.join('?' * len(columns))})", payload)
    counts = _counts(conn)
    meta = {
        "version": VERSION, "built_at": utc_now(),
        "tier_version": tier_payload.get("version"),
        "tier_features": list(TIER_FEATURES),
        "sources": sorted({s for r in layer for s in (r.get("sources") or {})}),
        "counts": counts,
        "missing_policy": "a value with no manifest source is NULL, never zero",
        "h05_matched": len(matched), "h05_unmatched": len(h05_rows) - len(matched),
        "ghsl_country_unmatched": sum(1 for r in ghsl_rows
                                      if not r["country_iso3"]),
    }
    for key, value in meta.items():
        conn.execute("INSERT INTO meta VALUES (?,?)",
                     (key, json.dumps(value, default=str)))
    conn.commit()
    (store.root / "tiers_global.json").write_text(
        json.dumps(tier_payload, indent=1) + "\n")
    if own:
        conn.close()
    return meta


def _counts(conn: sqlite3.Connection) -> Dict[str, Any]:
    def scalar(sql: str, *args: Any) -> Any:
        return conn.execute(sql, args).fetchone()[0]

    by_boundary = {r[0]: r[1] for r in conn.execute(
        "SELECT boundary_type, COUNT(*) FROM city GROUP BY boundary_type")}
    by_tier = {r[0] or "none": r[1] for r in conn.execute(
        "SELECT tier, COUNT(*) FROM city GROUP BY tier")}
    return {
        "cities": scalar("SELECT COUNT(*) FROM city"),
        "with_country": scalar(
            "SELECT COUNT(*) FROM city WHERE country_id IS NOT NULL"),
        "with_population": scalar(
            "SELECT COUNT(*) FROM city WHERE population IS NOT NULL"),
        "with_area": scalar(
            "SELECT COUNT(*) FROM city WHERE area_km2 IS NOT NULL"),
        "with_density": scalar(
            "SELECT COUNT(*) FROM city WHERE density IS NOT NULL"),
        "with_built_up": scalar(
            "SELECT COUNT(*) FROM city WHERE built_up_km2 IS NOT NULL"),
        "with_road": scalar(
            "SELECT COUNT(*) FROM city WHERE road_km IS NOT NULL"),
        "with_output": scalar(
            "SELECT COUNT(*) FROM city WHERE gdp_total_ppp IS NOT NULL"),
        "observed_output": scalar(
            "SELECT COUNT(*) FROM city WHERE output_truth = 'observed'"),
        "derived_output": scalar(
            "SELECT COUNT(*) FROM city WHERE output_truth = 'derived'"),
        "by_boundary": by_boundary, "by_tier": by_tier,
    }


__all__ = ["DEFAULT_DB", "PREFIX", "SCHEMA", "TIER_FEATURES", "TRUTH",
           "VERSION", "bare", "build", "city_ids", "connect", "db_path",
           "reset", "resolve", "rows", "source_of", "to_city"]
