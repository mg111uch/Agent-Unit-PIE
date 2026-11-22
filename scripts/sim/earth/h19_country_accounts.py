"""H19 country accounts and closed-Earth report.

    conda run -n myenv python scripts/sim/earth/h19_country_accounts.py
    conda run -n myenv python scripts/sim/earth/h19_country_accounts.py --offline --year 2023

Fetches PWT 11.0 and the WDI country indicators into the vault, builds
`data/country_accounts.db` (aggregated country-year tables, no per-observation
vault rows), writes the country block of `data/vault/id_map.json`, checks the
world balances, runs closed-Earth mode, and writes
`data/reports/h19_accounts.json`.

Everything is a MECHANISTIC_SCENARIO. Missing stays missing; a blocked source
is logged; no value is typed from memory.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import ids  # noqa: E402
from modules.data_vault.fetchers import pwt, world_bank  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext import packs  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts, closed  # noqa: E402

OUT = ROOT / "data" / "reports" / "h19_accounts.json"
DEFAULT_STAGING = "/tmp/opencode/vault_fetch"
BOUNDARY = re.compile(
    r"independen|declar|dissolv|separat|territor|annex|split|reunif|union",
    re.I)

WDI_MAP = {
    "population": "SP.POP.TOTL",
    "gdp_current": "NY.GDP.MKTP.CD",
    "gdp_constant": "NY.GDP.MKTP.KD",
    "investment": "NE.GDI.TOTL.CD",
    "savings": "NY.GNS.ICTR.CD",
    "exports": "BX.GSR.GNFS.CD",
    "imports": "BM.GSR.GNFS.CD",
    "current_account": "BN.CAB.XOKA.CD",
    "net_migration": "SM.POP.NETM",
    "death_rate": "SP.DYN.CDRT.IN",
    "energy_use_pc": "EG.USE.PCAP.KG.OE",
    "energy_imports_share": "EG.IMP.CONS.ZS",
    "electricity_production": "EG.ELC.PROD.KH",
}
PWT_MAP = {
    "investment_share": "csh_i",
    "labor_share": "labsh",
    "depreciation_rate": "delta",
    "capital_stock": "rnna",
    "real_gdp_pwt": "rgdpna",
    "employment": "emp",
}


def _fetch(store: VaultStore, staging: str, offline: bool):
    results = {}
    result = pwt.fetch(store, staging, offline=offline)
    results[result["source_id"]] = result
    for code in world_bank.COUNTRY_INDICATORS:
        result = world_bank.fetch(store, staging, code, offline=offline)
        results[result["source_id"]] = result
    return results


def _country_rows(meta: Dict[str, Dict[str, str]]) -> list:
    rows = []
    for code, item in sorted(meta.items()):
        if not item.get("region"):
            continue
        note = item.get("notes", "")
        historical = bool(BOUNDARY.search(note))
        rows.append({
            "code": code, "country_id": ids.country_id(code),
            "name": item.get("name", ""), "region": item.get("region", ""),
            "income": item.get("income", ""),
            "boundary_type": "historical" if historical else "current",
            "historical": int(historical),
            "verified_from": "WDI Metadata_Country (H19)"})
    return rows


def _write_id_map(store: VaultStore, countries: list) -> Dict[str, Any]:
    doc = dict(ids.load(store.root.parent))
    doc["version"] = "id-map-v2"
    doc["countries"] = {
        row["code"]: {
            "name": row["name"], "region": row["region"],
            "income": row["income"], "boundary_type": row["boundary_type"],
            "historical_boundaries": bool(row["historical"]),
            "verified_from": row["verified_from"]}
        for row in countries}
    path = ids.map_path(store.root.parent)
    path.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return {"path": str(path), "countries": len(doc["countries"])}


def _parse(store: VaultStore, result: Dict[str, Any], source_id: str) -> dict:
    if not result.get("path"):
        raise FileNotFoundError(f"{source_id}: no manifest snapshot")
    path = Path(result["path"])
    if source_id == pwt.SPEC.source_id:
        return pwt.load(path)
    return world_bank.parse(path, include_aggregates=True)


def _engine_growth(horizon: int) -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    result = AggregateModel(cfg, params).run()
    multiple = float(result["final_multiple"][0])
    return {"pack": "urban", "horizon_years": horizon,
            "final_multiple": multiple,
            "cagr": multiple ** (1.0 / horizon) - 1.0,
            "note": "engine output is in model units; this is a descriptive "
                    "comparison, not a calibration target"}


def _observed_growth(rows: Dict[str, Any], end_year: int) -> Dict[str, Any]:
    series = (rows.get("WLD") or {}).get("years") or {}
    years = sorted(y for y in series if 1960 <= y <= int(end_year))
    if len(years) < 2:
        return {"status": "missing"}
    start, end = years[0], years[-1]
    cagr = (series[end] / series[start]) ** (1.0 / (end - start)) - 1.0
    return {"status": "ok", "source": "WDI NY.GDP.MKTP.KD WLD",
            "start_year": start, "end_year": end,
            "start_value": series[start], "end_value": series[end],
            "cagr": cagr}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--staging", default=DEFAULT_STAGING)
    parser.add_argument("--year", type=int, default=2023)
    parser.add_argument("--horizon", type=int, default=50)
    parser.add_argument("--db", default=None)
    args = parser.parse_args()

    started = time.perf_counter()
    store = VaultStore(ROOT / "data" / "vault")
    results = _fetch(store, args.staging, args.offline)
    parsed = {}
    blocked = {}
    for source_id, result in results.items():
        if result.get("status") != "ok":
            blocked[source_id] = result.get("error") or result.get("status")
            continue
        try:
            parsed[source_id] = _parse(store, result, source_id)
        except Exception as exc:  # a parsed-source failure is still blocked
            blocked[source_id] = f"parse failed: {exc}"

    pop_sid = world_bank.source_id(WDI_MAP["population"])
    if pop_sid not in parsed:
        raise SystemExit(f"population source unavailable: {blocked.get(pop_sid)}")
    meta = parsed[pop_sid]["meta"]
    countries = _country_rows(meta)
    country_codes = {row["code"] for row in countries}

    conn = accounts.connect(args.db or accounts.db_path())
    accounts.reset(conn)
    accounts.write_countries(conn, countries)

    written = {}
    for indicator, code in WDI_MAP.items():
        source_id = world_bank.source_id(code)
        data = parsed.get(source_id)
        if not data:
            continue
        series = {c: v["years"] for c, v in data["rows"].items()
                  if c in country_codes}
        written[indicator] = accounts.write_series(
            conn, indicator, series, source_id=source_id,
            sha256=results[source_id].get("sha256"))

    pwt_data = parsed.get(pwt.SPEC.source_id)
    if pwt_data:
        for indicator, variable in PWT_MAP.items():
            series = {c: years for c, years in
                      pwt_data["variables"][variable].items()
                      if c in country_codes}
            written[indicator] = accounts.write_series(
                conn, indicator, series, source_id=pwt.SPEC.source_id,
                sha256=results[pwt.SPEC.source_id].get("sha256"))

    # World totals only from identical-definition WDI aggregates.
    for indicator, code in WDI_MAP.items():
        source_id = world_bank.source_id(code)
        data = parsed.get(source_id)
        if not data:
            continue
        wld = ((data["rows"].get("WLD") or {}).get("years") or {})
        value = wld.get(args.year)
        if indicator in accounts.ADDITIVE and value is not None:
            accounts.write_world_total(
                conn, indicator, args.year, value, source_id,
                definition=f"WDI {code} WLD aggregate")

    accounts.derive_energy(conn)
    coverage = accounts.compute_coverage(conn, args.year)
    accounts.write_coverage(conn, coverage)
    balances = accounts.compute_balances(conn, args.year)
    accounts.write_balances(conn, balances)

    bundle = closed.build_nodes(conn, args.year)
    checks = closed.conservation(bundle)
    baseline = closed.run(bundle, growth=0.0, years=args.horizon)
    growth_case = closed.run(bundle, growth=0.02, years=args.horizon)

    observed = _observed_growth((parsed.get(world_bank.source_id(
        WDI_MAP["gdp_constant"])) or {}).get("rows") or {}, args.year)
    engine = _engine_growth(args.horizon)

    gap_rows = accounts.gap_rows(balances)
    gaps = model_gaps.write(gap_rows, ROOT / "data" / "reports" / "model_gaps.json")

    id_map = _write_id_map(store, countries)
    accounts.set_meta(conn, {
        "version": accounts.VERSION, "label": accounts.LABEL,
        "anchor_year": args.year, "countries": len(countries),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": ",".join(sorted(results))})

    db_file = Path(args.db or accounts.db_path())
    raw_bytes = sum(Path(r["path"]).stat().st_size for r in results.values()
                    if r.get("path"))
    report = {
        "version": accounts.VERSION, "label": accounts.LABEL,
        "anchor_year": args.year, "countries": len(countries),
        "coverage": accounts.coverage_report(conn, args.year),
        "balances": [
            {"check": b["check_name"], "year": b["year"],
             "lhs": b["lhs"], "rhs": b["rhs"], "residual": b["residual"],
             "residual_share": b["residual_share"], "n_countries": b["n_countries"],
             "status": b["status"], "note": b["note"]} for b in balances],
        "closed_earth": {
            "regions": [{"name": n["name"], "countries": n["n_countries"],
                         "codes": n["countries"][:8]}
                        for n in bundle["regions"]],
            "checks": checks,
            "baseline": {k: v for k, v in baseline.items()
                         if k != "trajectory"},
            "growth_2pct": {k: v for k, v in growth_case.items()
                            if k != "trajectory"},
            "energy_production_notes": "production derived from energy use and "
                                       "the net-import share; not a primary "
                                       "energy balance"},
        "descriptive_growth": {
            "observed": observed, "engine": engine,
            "note": "descriptive only; nothing was tuned to close the gap"},
        "sources": {sid: {"status": r.get("status"),
                          "sha256": r.get("sha256"),
                          "license": r.get("license"),
                          "retrieved_at": r.get("retrieved_at")}
                    for sid, r in results.items()},
        "blocked_sources": blocked,
        "model_gaps": gaps.get("status_counts"),
        "id_map": id_map,
        "disk": {"db_bytes": db_file.stat().st_size,
                 "raw_bytes": raw_bytes,
                 "report_bytes": None,
                 "note": "aggregated SQLite only; no raw rasters"},
        "not_data": ["all engine outputs", "closed-Earth demand growth"],
        "not_policy_advice": True,
        "runtime_seconds": None,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, default=float) + "\n")
    report["disk"]["report_bytes"] = OUT.stat().st_size
    report["runtime_seconds"] = round(time.perf_counter() - started, 2)
    OUT.write_text(json.dumps(report, indent=1, default=float) + "\n")

    print("H19 COUNTRY ACCOUNTS")
    print(f"countries {len(countries)} anchor {args.year} "
          f"db {db_file.stat().st_size / 1e6:.1f} MB")
    for key in ("population", "gdp_current"):
        row = report["coverage"]["summary"].get(key)
        if row:
            print(f"{key}: {row['share']:.3f} of world "
                  f"({row['countries']} countries)")
    for bal in balances:
        print(f"balance {bal['check_name']}: {bal['status']} "
              f"residual {bal['residual']}")
    print(f"closed energy binding: {baseline['binding']}")
    print(f"blocked: {blocked or 'none'}")
    print(f"wrote {OUT} in {report['runtime_seconds']}s")


if __name__ == "__main__":
    main()
