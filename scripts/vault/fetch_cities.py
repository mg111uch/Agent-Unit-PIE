"""Fetch the H05 seed city library (top 20 Indian UAs) into the vault.

    conda run -n myenv python scripts/vault/fetch_cities.py --first 20
    conda run -n myenv python scripts/vault/fetch_cities.py --first 20 --offline

Sources: Census 2011 PCA for UAs, Census A-01 for district/state density, RBI
Table 19 for state per-capita NSDP. Every value carries a manifest source and a
sha256; a blocked or unparsable source is logged and its fields stay missing.

City ids use a `_ua` suffix so H02's `delhi` and `kanpur` are never overwritten.
Boundary differences against those H02 entries are logged in `fetch_log.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import Provenance, Scope, TruthTier  # noqa: E402
from modules.data_vault import field_registry, tiers  # noqa: E402
from modules.data_vault.fetchers import base  # noqa: E402
from modules.data_vault.fetchers import census_district, census_ua, rbi_nsdp  # noqa: E402
from modules.data_vault.schema import Observation  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

STAGING = Path("/tmp/opencode/vault_fetch")
SKIPPED = (
    ("cpcb_air_quality", "https://cpcb.gov.in/",
     "station feeds need aggregation; no verified city-UA table in H05 (H11)"),
    ("asi_industrial", "https://mospi.gov.in/",
     "factory-level ASI has no UA join in this seed (H11)"),
    ("mohua_indices", "https://mohua.gov.in/",
     "no verified machine-readable city index table at fetch time (H11)"),
)
ALIASES = {
    "greater_mumbai_ua": ["mumbai"],
    "bruhat_bangalore_ua": ["bangalore", "bengaluru"],
    "ahmadabad_ua": ["ahmedabad"],
    "kochi_ua": ["cochin"],
    "thiruvananthapuram_ua": ["trivandrum"],
    "kozhikode_ua": ["calicut"],
    "thrissur_ua": ["trichur"],
    "vadodara_ua": ["baroda"],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


def ensure_registry(store: VaultStore) -> None:
    registry = field_registry.load_registry(store.registry_path)
    if registry.get("version") != field_registry.REGISTRY_VERSION:
        field_registry.save_registry(store.registry_path)


def _append(store: VaultStore, city_id: str, field: str, value: Any, *,
            year: Optional[int], scope: Scope, source_id: str,
            truth: TruthTier, confidence: float, extras: Dict[str, Any]) -> bool:
    if value is None:
        return False
    spec = field_registry.field_spec(store.registry(), field) or {}
    obs = Observation(
        city_id=city_id, field=field, value=value, unit=spec.get("unit", ""),
        year=year, scope=scope, source_id=source_id,
        provenance=Provenance(value=value, source=source_id, truth=truth,
                              confidence=confidence, scope=scope, extras=extras))
    return store.append(obs)


def _ratio(numerator: Any, denominator: Any) -> Optional[float]:
    try:
        if not denominator or numerator is None:
            return None
        return round(float(numerator) / float(denominator), 4)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def city_metrics(city: Dict[str, Any]) -> Dict[str, Any]:
    population = city["population"]
    return {
        "population": (population, "observed", Scope.CITY, 0.95, city["year"]),
        "household_size": (_ratio(population, city["households"]), "derived",
                           Scope.CITY, 0.85, city["year"]),
        "sex_ratio": (round(1000 * _ratio(city["female"], city["male"]), 2)
                      if _ratio(city["female"], city["male"]) else None,
                      "derived", Scope.CITY, 0.85, city["year"]),
        "literacy_rate": (round(100 * _ratio(city["literates"], population), 2)
                          if _ratio(city["literates"], population) else None,
                          "derived", Scope.CITY, 0.85, city["year"]),
        "workforce_participation_rate": (
            round(100 * _ratio(city["workers"], population), 2)
            if _ratio(city["workers"], population) else None,
            "derived", Scope.CITY, 0.85, city["year"]),
        "sc_share": (round(100 * _ratio(city["sc"], population), 2)
                     if _ratio(city["sc"], population) is not None else None,
                     "derived", Scope.CITY, 0.85, city["year"]),
        "st_share": (round(100 * _ratio(city["st"], population), 2)
                     if _ratio(city["st"], population) is not None else None,
                     "derived", Scope.CITY, 0.85, city["year"]),
    }


def build_city(city: Dict[str, Any], district: Dict[str, Any],
               nsdp: Dict[str, Any], state_name: str) -> Dict[str, Any]:
    aliases = sorted({city["city_id"], city["name"].lower(),
                      city["city_id"].removesuffix("_ua")}
                     | set(ALIASES.get(city["city_id"], [])))
    if city["city_id"] == "delhi_ua":
        aliases.append("delhi")
    if city["city_id"] == "kanpur_ua":
        aliases.append("kanpur")
    return {"city_id": city["city_id"], "name": city["name"],
            "aliases": sorted(set(aliases)), "ua_code": city["ua_code"],
            "state_code": city["state_code"], "state_name": state_name,
            "district_code": district.get("district_code"),
            "district_name": district.get("name"),
            "district_scope": district.get("_scope"),
            "district_join": district.get("_method"),
            "density": district.get("density"),
            "area_km2": district.get("area_km2"),
            "population": city["population"],
            "households": city["households"],
            "constituents_reconcile": city["constituents_reconcile"],
            "nsdp_year": nsdp.get("year") if nsdp else None,
            "income_boundary_note": (
                "2011 UA lies in undivided Andhra Pradesh; post-2014 state "
                "NSDP may refer to Telangana." if city["name"] == "Hyderabad"
                else None)}


def h02_conflicts(store: VaultStore) -> List[Dict[str, Any]]:
    pairs = {"delhi_ua": "city_delhi", "kanpur_ua": "city_kanpur"}
    out = []
    for ua_id, h02_id in pairs.items():
        old = store.latest(h02_id, "population")
        new = store.latest(ua_id, "population")
        if old is None or new is None:
            continue
        delta = float(new.value) - float(old.value)
        if abs(delta) / float(old.value) > 0.005:
            conflict = {"city_id": ua_id, "h02_city_id": h02_id,
                        "field": "population", "h02_value": old.value,
                        "ua_value": new.value, "delta": round(delta, 1),
                        "note": ("Census 2011 UA total vs H02 city-series "
                                 "population; different definitions, both kept. "
                                 "H02 records were not modified.")}
            base.log_conflict(store, conflict)
            out.append(conflict)
    return out


def run(args: argparse.Namespace) -> int:
    store = VaultStore(args.root or None)
    store.ensure()
    ensure_registry(store)
    staging = Path(args.staging)
    paths, failures = {}, []

    for source_id, url, reason in SKIPPED:
        base.log_fetch(store, {
            "source_id": source_id, "url": url, "status": "skipped",
            "error": reason, "retrieved_at": utc_now(), "path": None,
            "sha256": None, "format": "unknown", "last_checked": utc_now()})

    for module in (census_ua, census_district, rbi_nsdp):
        result = module.fetch(store, staging, offline=args.offline)
        paths[module.SPEC.source_id] = result.get("path")
        print(f"fetch {module.SPEC.source_id:20} {result.get('status'):16} "
              f"{(result.get('sha256') or '')[:12]}")
        if result.get("status") == "changed":
            print("      dynamic page changed; manifest snapshot kept for parsing")
        elif result.get("status") != "ok":
            failures.append((module, result))

    parsed = {}
    for module, key in ((census_ua, "ua"), (census_district, "district"),
                        (rbi_nsdp, "rbi")):
        path = paths.get(module.SPEC.source_id)
        if not path:
            continue
        try:
            parsed[key] = module.parse(path)
        except Exception as exc:  # log, never invent
            base.log_fetch(store, {
                "source_id": module.SPEC.source_id, "url": module.SPEC.url,
                "status": "unparsable", "error": f"{type(exc).__name__}: {exc}",
                "retrieved_at": utc_now(), "path": path, "sha256": None,
                "format": module.SPEC.format, "last_checked": utc_now()})
            failures.append((module, {"status": "unparsable", "error": str(exc)}))
    if "ua" not in parsed or "district" not in parsed:
        print("cannot build the city library without census UA + A-01; "
              "see data/vault/fetch_log.json")
        return 1

    selected = census_ua.top(parsed["ua"], args.first)
    district = parsed["district"]
    nsdp_values = parsed.get("rbi") or {}
    names = census_district.state_names(district)
    appended = skipped = 0
    library = []

    for raw in selected:
        resolved, scope, method = census_district.resolve(district, raw)
        district_row = dict(resolved or {})
        district_row["_scope"] = scope
        district_row["_method"] = method
        nsdp = rbi_nsdp.lookup(nsdp_values, raw["state_code"], names)
        display_state = district["states"].get(
            raw["state_code"], {}).get("name", "")
        city = build_city(raw, district_row, nsdp or {}, display_state)
        library.append(city)

        city_source = census_ua.SPEC.source_id
        for field, (value, truth, field_scope, confidence, year) in \
                city_metrics(raw).items():
            added = _append(store, city["city_id"], field, value, year=year,
                            scope=field_scope, source_id=city_source,
                            truth=TruthTier(truth), confidence=confidence,
                            extras={"table": "PCA11-UA-00", "year": year,
                                    "license": census_ua.SPEC.license,
                                    "url": census_ua.SPEC.url})
            appended += int(added)
            skipped += int(not added)

        if resolved is not None:
            for field in ("area_km2", "density"):
                added = _append(
                    store, city["city_id"], field, resolved.get(field),
                    year=2011, scope=Scope(scope),
                    source_id=census_district.SPEC.source_id,
                    truth=TruthTier.OBSERVED, confidence=0.95,
                    extras={"join": method, "district": resolved.get("name"),
                            "license": census_district.SPEC.license,
                            "url": census_district.SPEC.url})
                appended += int(added)
                skipped += int(not added)

        if nsdp:
            added = _append(
                store, city["city_id"], "nsdp_per_capita", nsdp.get("value"),
                year=nsdp.get("year"), scope=Scope.STATE,
                source_id=rbi_nsdp.SPEC.source_id,
                truth=TruthTier.OBSERVED, confidence=0.9,
                extras={"state": nsdp.get("state_name"),
                        "year_label": nsdp.get("year_label"),
                        "license": rbi_nsdp.SPEC.license,
                        "url": rbi_nsdp.SPEC.url})
            appended += int(added)
            skipped += int(not added)

    tier_payload = tiers.assign([
        {"city_id": c["city_id"],
         "population": c["population"],
         "nsdp_per_capita": (nsdp_values.get(names.get(c["state_code"], ""))
                             or {}).get("value"),
         "density": c.get("density")} for c in library])
    for city in library:
        assignment = tier_payload["cities"].get(city["city_id"], {})
        city["tier"] = assignment.get("tier")
        city["tier_ambiguous"] = assignment.get("ambiguous")
        city["features_imputed"] = assignment.get("features_imputed", [])

    conflicts = h02_conflicts(store)
    tier_payload["ambiguous_cities"] = tiers.ambiguous(tier_payload)
    write_json(store.root / "tiers.json", tier_payload)
    write_json(store.root / "cities.json", {
        "version": "cities-v1", "generated_at": utc_now(),
        "source_ids": [m.SPEC.source_id for m in (census_ua, census_district, rbi_nsdp)],
        "count": len(library), "tier_version": tier_payload["version"],
        "cities": library, "h02_conflicts": conflicts,
        "missing_policy": "a field without an observation stays missing; never zero",
    })

    print(f"cities {len(library)} | observations +{appended} "
          f"(idempotent skips {skipped}) | tiers {tier_payload['version']}")
    print(f"ambiguous tiers: {', '.join(tiers.ambiguous(tier_payload)) or 'none'}")
    print(f"h02 conflicts logged: {len(conflicts)}")
    if failures:
        print("degraded sources: " + ", ".join(
            f"{m.SPEC.source_id}={r.get('status')}" for m, r in failures))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--first", type=int, default=20,
                    help="number of top UAs to keep (default 20)")
    ap.add_argument("--offline", action="store_true",
                    help="verify manifest checksums only; no network")
    ap.add_argument("--root", default="", help="vault root override")
    ap.add_argument("--staging", default=str(STAGING))
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
