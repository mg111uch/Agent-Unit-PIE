"""H49 — expand the capability-index coverage, guardrails and licences.

    conda run -n myenv python scripts/sim/earth/h49_capability_expansion.py
    conda run -n myenv python scripts/sim/earth/h49_capability_expansion.py --offline

Fetches ten already-approved WDI indicators plus OWID CO2 per capita through the
existing vault framework (manifest + sha256 + retrieval date), writes them into
`data/country_accounts.db` as additive country-year rows, then regenerates the
CCI report. It never resets the database, imputes a value or types a number from
memory: a blocked source is logged and its indicator stays UNAVAILABLE.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import base, owid, world_bank  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    accounts, capability_index as cci, capability_report as rep)
from modules.simulators.popula_dyn.ext.earth.capability_spec import INDICATORS  # noqa: E402

DEFAULT_STAGING = "/tmp/opencode/vault_fetch"
WDI_TO_KEY = {
    "GB.XPD.RSDV.GD.ZS": "rd_expenditure_gdp",
    "SP.POP.SCIE.RD.P6": "researchers_per_million",
    "TX.VAL.TECH.MF.ZS": "high_tech_exports_share",
    "IP.PAT.RESD": "patent_applications",
    "IP.TMK.TOTL": "trademark_applications",
    "IP.JNL.ARTS.SC": "scientific_articles",
    "IT.NET.USER.ZS": "internet_users_share",
    "NV.IND.MANF.KD": "manufacturing_va_const",
    "NV.IND.MANF.ZS": "manufacturing_va_share",
    "EG.ELC.ACCS.ZS": "electricity_access_share",
    "SI.POV.GINI": "gini",
    "EG.FEC.RNEW.ZS": "renewable_energy_share",
}
CO2_COLUMN = "CO₂ emissions per capita"


def _country_codes(conn) -> set:
    return {r[0] for r in conn.execute("SELECT code FROM country")}


def _write_wdi(conn, source_id, data, indicator, codes, sha) -> int:
    series = {c: v["years"] for c, v in data["rows"].items() if c in codes}
    return accounts.write_series(
        conn, indicator, series, source_id=source_id, sha256=sha,
        unit=INDICATORS[indicator]["unit"],
        definition=f"WDI {source_id}; stored as published")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--staging", default=DEFAULT_STAGING)
    ap.add_argument("--outdir", default=None, help="report directory")
    args = ap.parse_args()

    store = VaultStore(ROOT / "data" / "vault")
    db = accounts.db_path()
    if not Path(db).is_file():
        raise SystemExit(f"country accounts missing: {db} (run H19 first)")
    conn = accounts.connect(db)
    if not conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='country'").fetchone():
        raise SystemExit(f"{db} has no country table (run H19 first)")
    codes = _country_codes(conn)

    written, blocked = {}, {}
    for code, key in WDI_TO_KEY.items():
        result = world_bank.fetch(store, args.staging, code, offline=args.offline)
        if result.get("status") != "ok" or not result.get("path"):
            blocked[key] = result.get("error") or result.get("status")
            continue
        try:
            data = world_bank.parse(result["path"])
        except Exception as exc:  # a parse failure is still blocked
            blocked[key] = f"parse failed: {exc}"
            continue
        written[key] = _write_wdi(conn, result["source_id"], data, key, codes,
                                  result.get("sha256"))

    co2 = owid.CO2_PER_CAPITA
    result = base.fetch(co2, store, args.staging, offline=args.offline)
    if result.get("status") != "ok" or not result.get("path"):
        blocked["co2_per_capita"] = result.get("error") or result.get("status")
    else:
        try:
            series = {c: years for c, years in
                      owid.parse(result["path"], CO2_COLUMN, key="code").items()
                      if c in codes}
            written["co2_per_capita"] = accounts.write_series(
                conn, "co2_per_capita", series, source_id=result["source_id"],
                sha256=result.get("sha256"),
                unit=INDICATORS["co2_per_capita"]["unit"],
                definition="OWID CO2 emissions per capita (Global Carbon Budget)")
        except Exception as exc:
            blocked["co2_per_capita"] = f"parse failed: {exc}"

    report = cci.build()
    validation = report["registry_validation"]
    if not validation["ok"]:
        print("H49 REGISTRY VALIDATION FAILED")
        for problem in validation["problems"]:
            print(f"  - {problem}")
        return 2
    paths = rep.write(report, args.outdir)
    ic, wc = report["ind"]["composite"], report["wld"]["composite"]
    print("H49 CCI COVERAGE EXPANSION")
    print(f"written: {written}")
    print(f"blocked: {blocked or 'none'}")
    print(f"window {report['ind']['baseline_year']} -> {report['ind']['latest_year']}")
    print(f"Scale Index IND: {ic.get('cci', 'NOT COMPUTED')} "
          f"(coverage {ic['coverage_fraction']:.1%}, {ic['pillars_used']}/{len(report['coverage_rule']['pillars'])} pillars)")
    print(f"Scale Index WLD: {wc.get('cci', 'NOT COMPUTED')} "
          f"(coverage {wc['coverage_fraction']:.1%})")
    for pid, p in report["ind"]["pillars"].items():
        print(f"  {pid:28s} ratio={p['ratio']} n={p['n_indicators']}")
    g = report["ind"]["guardrails"]
    print(f"guardrails: {g['status']} (assessed {g['assessed']}/3) admissible={report['ind']['admissible']}")
    print(f"wrote {paths['json']} and {paths['md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
