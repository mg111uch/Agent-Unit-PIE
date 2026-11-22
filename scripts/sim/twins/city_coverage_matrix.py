"""Print the H05 city x field coverage matrix with truth tier and scope.

    conda run -n myenv python scripts/sim/twins/city_coverage_matrix.py
    conda run -n myenv python scripts/sim/twins/city_coverage_matrix.py --json

A cell is `<value> <truth><scope>` (e.g. `16.3M Oc` = observed, city scope);
`--` means missing. No value is interpolated or counted as zero.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import api  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

FIELDS = (
    ("population", "pop"), ("household_size", "hh"),
    ("sex_ratio", "sex"), ("literacy_rate", "lit"),
    ("workforce_participation_rate", "wpr"), ("sc_share", "sc%"),
    ("st_share", "st%"), ("area_km2", "area"),
    ("density", "dens"), ("nsdp_per_capita", "nsdp"),
    ("air_quality_pm25", "pm25"), ("municipal_budget_cr", "budget"),
)
SCOPE_INITIAL = {"city": "c", "district": "d", "state": "s", "national": "n"}


def fmt(value: Any) -> str:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return str(value)[:10]
    if abs(value) >= 1e6:
        return f"{value / 1e6:.1f}M"
    if abs(value) >= 1e4:
        return f"{value / 1e3:.1f}k"
    if abs(value) >= 1e3:
        return f"{value:,.0f}"
    if abs(value) >= 100:
        return f"{value:.0f}"
    return f"{value:.2f}"


def _tier_totals(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Observed/missing by tier, so H11 can compare coverage across tiers."""
    out: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        tier = row.get("tier") or "unassigned"
        entry = out.setdefault(tier, {
            "cities": 0,
            "fields": {name: {"observed": 0, "missing": 0}
                       for name, _ in FIELDS}})
        entry["cities"] += 1
        for field, _label in FIELDS:
            kind = "missing" if row["cells"][field]["truth"] == "missing" \
                else "observed"
            entry["fields"][field][kind] += 1
    return out


def report(root: str = "") -> Dict[str, Any]:
    store = VaultStore(root or None)
    library_path = store.root / "cities.json"
    if not library_path.is_file():
        raise SystemExit("run scripts/vault/fetch_cities.py first: cities.json missing")
    library = json.loads(library_path.read_text())
    rows, totals = [], {name: {"observed": 0, "missing": 0} for name, _ in FIELDS}
    for city in library["cities"]:
        cells = {}
        for field, _label in FIELDS:
            obs = api.get(city["city_id"], field, root=store.root)
            if obs is None:
                cells[field] = {"value": None, "truth": "missing",
                                "scope": None, "display": "--"}
                totals[field]["missing"] += 1
                continue
            truth = obs["provenance"]["truth"]
            scope = obs["scope"]
            cells[field] = {
                "value": obs["value"], "truth": truth, "scope": scope,
                "year": obs.get("year"),
                "display": f"{fmt(obs['value'])} {truth[0].upper()}"
                           f"{SCOPE_INITIAL.get(scope, '?')}"}
            totals[field]["observed" if truth != "missing" else "missing"] += 1
        rows.append({"city_id": city["city_id"], "name": city["name"],
                     "tier": city.get("tier"), "cells": cells})
    tiers_path = store.root / "tiers.json"
    tier_info = json.loads(tiers_path.read_text()) if tiers_path.is_file() else {}
    return {"root": str(store.root), "count": len(rows), "rows": rows,
            "totals": totals, "tier_totals": _tier_totals(rows),
            "tiers": tier_info.get("version"),
            "ambiguous": tier_info.get("ambiguous_cities", [])}


def render(payload: Dict[str, Any]) -> str:
    labels = [label for _, label in FIELDS]
    width = 18
    lines = [f"CITY COVERAGE MATRIX ({payload['count']} cities, "
             f"{len(FIELDS)} fields, tiers {payload['tiers']})", ""]
    lines.append(f"{'city':{width}} " + " ".join(f"{l:>9}" for l in labels))
    lines.append("-" * (width + 1 + 10 * len(labels)))
    for row in payload["rows"]:
        cells = [f"{row['cells'][f]['display']:>9}" for f, _ in FIELDS]
        lines.append(f"{row['city_id']:{width}} " + " ".join(cells))
    lines += ["", "legend: O/D = observed/derived, c/d/s = city/district/state, "
              "-- = missing", "",
              f"{'field':32} {'observed':>8} {'missing':>8}"]
    for field, label in FIELDS:
        row = payload["totals"][field]
        lines.append(f"{field:32} {row['observed']:>8} {row['missing']:>8}")
    lines += ["", f"{'TIER COVERAGE (observed/cities)':32} "
                  + " ".join(f"{l:>9}" for l in labels)]
    for tier, entry in sorted(payload.get("tier_totals", {}).items()):
        cells = []
        for field, _label in FIELDS:
            counts = entry["fields"][field]
            cells.append(f"{counts['observed']}/{entry['cities']}")
        lines.append(f"{tier:32} " + " ".join(f"{c:>9}" for c in cells))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    payload = report(args.root)
    print(json.dumps(payload, indent=1) if args.json else render(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
