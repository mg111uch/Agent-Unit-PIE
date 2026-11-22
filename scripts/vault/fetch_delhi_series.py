"""Fetch and ingest the Delhi 1976-2026 series (H11).

    conda run -n myenv python scripts/vault/fetch_delhi_series.py
    conda run -n myenv python scripts/vault/fetch_delhi_series.py --offline

Three published PDFs are snapshotted with sha256 and parsed with `pdftotext`.
Rows are appended to `delhi_ua` (city library) with state scope because the
series is NCT Delhi, not the 2011 urban agglomeration. `city_delhi` keeps its
H02 adapter start state untouched. Years a publication does not cover stay
absent, and the gaps plus base-year breaks are written to
`data/vault/series_notes.json`.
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
from modules.data_vault import field_registry  # noqa: E402
from modules.data_vault.fetchers import base, delhi_series, pdf  # noqa: E402
from modules.data_vault.schema import Observation  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

STAGING = Path("/tmp/opencode/vault_fetch")
CITY_IDS = ("delhi_ua",)
WINDOW = (1976, 2026)
UNAVAILABLE = (
    ("des_econ_survey_pre1993",
     "https://delhiplanning.delhi.gov.in/planning/economic-survey-1999-2000",
     "no digitised Economic Survey earlier than 1999-2000 is published; the "
     "1980-81/1993-94 base series before 1993-94 stays missing"),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


def _append(store: VaultStore, city_id: str, field: str, value: Any, *,
            year: int, truth: TruthTier, confidence: float,
            anchor: Optional[bool], extras: Dict[str, Any]) -> bool:
    if value is None:
        return False
    spec = field_registry.field_spec(store.registry(), field) or {}
    obs = Observation(
        city_id=city_id, field=field, value=value, unit=spec.get("unit", ""),
        year=year, scope=Scope.STATE, source_id=extras["source_id"],
        provenance=Provenance(value=value, source=extras["source_id"],
                              truth=truth, confidence=confidence,
                              scope=Scope.STATE, usable_as_anchor=anchor,
                              extras=extras))
    return store.append(obs)


def build_rows(abstract: str, sdp: str, survey: str) -> List[Dict[str, Any]]:
    pop = delhi_series.parse_population(abstract)
    dec = delhi_series.parse_decennial(abstract, pop)
    new = delhi_series.parse_sdp(sdp)
    old = delhi_series.parse_econ_survey(survey)
    rows: List[Dict[str, Any]] = []

    for year, values in sorted(pop.items()):
        if not WINDOW[0] <= year <= WINDOW[1]:
            continue
        rows.append({
            "field": "population", "value": values["total"], "year": year,
            "truth": TruthTier.OBSERVED, "confidence": 0.95, "anchor": True,
            "extras": {
                "source_id": delhi_series.SPEC_ABSTRACT.source_id,
                "table": "12.2", "urban": values.get("urban"),
                "rural": values.get("rural"),
                "definition": "NCT Delhi total population, census count",
                "vintage": "Census of India 1981-2011 via Statistical Abstract 2024",
                "license": delhi_series.SPEC_ABSTRACT.license,
                "url": delhi_series.SPEC_ABSTRACT.url,
            }})

    for year, values in sorted(dec.items()):
        if not WINDOW[0] <= year <= WINDOW[1]:
            continue
        for field, key, truth, conf in (
                ("density", "density", TruthTier.OBSERVED, 0.9),
                ("sex_ratio", "sex_ratio", TruthTier.OBSERVED, 0.9),
                ("literacy_rate", "literacy", TruthTier.OBSERVED, 0.9),
                ("sc_share", "sc_share", TruthTier.DERIVED, 0.85),
                ("workforce_participation_rate", "workforce_participation_rate",
                 TruthTier.DERIVED, 0.85)):
            if key not in values:
                continue
            rows.append({
                "field": field, "value": values[key], "year": year,
                "truth": truth, "confidence": conf, "anchor": True,
                "extras": {
                    "source_id": delhi_series.SPEC_ABSTRACT.source_id,
                    "table": "12.1",
                    "definition": ("computed from Table 12.1"
                                   if truth is TruthTier.DERIVED
                                   else "published decennial indicator"),
                    "vintage": "Census of India via Statistical Abstract 2024",
                    "license": delhi_series.SPEC_ABSTRACT.license,
                    "url": delhi_series.SPEC_ABSTRACT.url,
                }})

    for year, values in sorted(new.items()):
        if year != 2011 and "population_projection" in values:
            # census count already covers 2011; projection starts 2012
            rows.append({
                "field": "population", "value": values["population_projection"],
                "year": year, "truth": TruthTier.DERIVED, "confidence": 0.7,
                "anchor": False,
                "extras": {
                    "source_id": delhi_series.SPEC_SDP.source_id,
                    "table": "2",
                    "definition": ("official National Commission on Population "
                                   "projection used by DES; not a census count"),
                    "vintage": "DES SDP of Delhi 2025-26",
                    "usable_note": "projection, never a calibration anchor",
                    "license": delhi_series.SPEC_SDP.license,
                    "url": delhi_series.SPEC_SDP.url,
                }})
        for field, key, conf in (
                ("nsdp_per_capita", "nsdp_per_capita", 0.9),
                ("gdp_nsdp", "nsdp_cr", 0.9)):
            rows.append({
                "field": field, "value": values[key], "year": year,
                "truth": TruthTier.OBSERVED,
                "confidence": 0.8 if year == 2025 else conf, "anchor": True,
                "extras": {
                    "source_id": delhi_series.SPEC_SDP.source_id,
                    "table": "1", "measure": "NSDP", "base_year": 2011,
                    "prices": "current",
                    "definition": ("per-capita net state domestic product"
                                   if field == "nsdp_per_capita"
                                   else "net state domestic product"),
                    "vintage": "DES SDP of Delhi 2025-26 (AE for 2025-26)",
                    "license": delhi_series.SPEC_SDP.license,
                    "url": delhi_series.SPEC_SDP.url,
                }})

    for year, values in sorted(old.items()):
        for field, key, conf in (
                ("nsdp_per_capita", "nsdp_per_capita", 0.85),
                ("gdp_nsdp", "nsdp_cr", 0.85)):
            rows.append({
                "field": field, "value": values[key], "year": year,
                "truth": TruthTier.OBSERVED, "confidence": conf, "anchor": True,
                "extras": {
                    "source_id": delhi_series.SPEC_ECON_SURVEY.source_id,
                    "table": "2.2", "measure": "NSDP", "base_year": 1993,
                    "prices": "current",
                    "definition": ("per-capita net state domestic product"
                                   if field == "nsdp_per_capita"
                                   else "net state domestic product"),
                    "vintage": "Economic Survey of Delhi 2003-04 (revised)",
                    "license": delhi_series.SPEC_ECON_SURVEY.license,
                    "url": delhi_series.SPEC_ECON_SURVEY.url,
                }})
    return rows


def series_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}
    for row in rows:
        key = row["field"]
        entry = summary.setdefault(key, {"years": [], "count": 0,
                                         "truth": set()})
        entry["years"].append(row["year"])
        entry["count"] += 1
        entry["truth"].add(row["truth"].value)
    for entry in summary.values():
        entry["years"] = sorted(set(entry["years"]))
        entry["first"], entry["last"] = entry["years"][0], entry["years"][-1]
        entry["truth"] = sorted(entry["truth"])
    return summary


def run(args: argparse.Namespace) -> int:
    store = VaultStore(args.root or None)
    store.ensure()
    results = delhi_series.fetch_all(store, Path(args.staging),
                                     offline=args.offline)
    for spec in delhi_series.SPECS:
        result = results.get(spec.source_id, {})
        print(f"fetch {spec.source_id:26} {str(result.get('status')):16} "
              f"{(result.get('sha256') or '')[:12]}")
    for source_id, url, reason in UNAVAILABLE:
        base.log_fetch(store, {
            "source_id": source_id, "url": url, "status": "unavailable",
            "error": reason, "retrieved_at": utc_now(), "path": None,
            "sha256": None, "format": "pdf", "last_checked": utc_now()})

    texts = {}
    for spec, key in ((delhi_series.SPEC_ABSTRACT, "abstract"),
                      (delhi_series.SPEC_SDP, "sdp"),
                      (delhi_series.SPEC_ECON_SURVEY, "survey")):
        path = results.get(spec.source_id, {}).get("path")
        if not path:
            print(f"cannot parse {spec.source_id}: source unavailable")
            return 1
        try:
            texts[key] = pdf.text(path)
        except pdf.PdfError as exc:
            base.log_fetch(store, {
                "source_id": spec.source_id, "url": spec.url,
                "status": "unparsable", "error": f"{type(exc).__name__}: {exc}",
                "retrieved_at": utc_now(), "path": path, "sha256": None,
                "format": "pdf", "last_checked": utc_now()})
            print(f"cannot parse {spec.source_id}: {exc}")
            return 1

    try:
        rows = build_rows(texts["abstract"], texts["sdp"], texts["survey"])
    except ValueError as exc:
        print(f"parse failed: {exc}")
        return 1

    appended = skipped = 0
    for city_id in (args.cities or CITY_IDS):
        for row in rows:
            added = _append(
                store, city_id, row["field"], row["value"], year=row["year"],
                truth=row["truth"], confidence=row["confidence"],
                anchor=row["anchor"], extras=row["extras"])
            appended += int(added)
            skipped += int(not added)

    notes = {
        "version": "series-notes-v1", "generated_at": utc_now(),
        "city_ids": list(args.cities or CITY_IDS), "window": list(WINDOW),
        "boundary": ("NCT Delhi state scope; the 2011 Delhi urban "
                     "agglomeration total (16,349,831) is a separate record"),
        "ingest_note": ("series live on delhi_ua only; city_delhi keeps the "
                        "H02 adapter start state"),
        "read_note": ("latest(delhi_ua, population) is the 2025 projection; "
                      "backcast code must filter by year and scope instead of "
                      "using the latest row"),
        "fields": series_summary(rows), "breaks": delhi_series.BREAKS,
        "gaps": delhi_series.GAPS,
        "overlaps": [{
            "field": "nsdp_per_capita", "years": [2011, 2024],
            "note": ("RBI Table 19 and DES SDP both publish these years; DES "
                     "is the newer estimate (2024: 492,592 vs RBI 493,024). "
                     "Both rows are kept; H02/RBI observations were not "
                     "edited.")}],
        "definitions": {
            "population": "census count; 2012-2025 official projection",
            "nsdp_per_capita": "NSDP per person, current prices, INR/year",
            "gdp_nsdp": "NSDP at current prices, crore INR/year",
        },
        "missing_policy": "years absent from the publications stay missing",
    }
    write_json(store.root / "series_notes.json", notes)
    print(f"observations +{appended} (idempotent skips {skipped}) | "
          f"fields {len(notes['fields'])} | cities {len(notes['city_ids'])}")
    for field, entry in sorted(notes["fields"].items()):
        print(f"  {field:30} {entry['count']:3} rows  "
              f"{entry['first']}-{entry['last']}  {','.join(entry['truth'])}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="vault root (defaults to data/vault)")
    ap.add_argument("--staging", default=str(STAGING))
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--cities", nargs="*", default=None)
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
