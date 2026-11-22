"""Vault field registry (H02): what a field means, not what its value is.

The ten TWN fields keep their units so vault observations and
`digital_twins.city_state` speak the same language. New SMDE groups start with
`default_truth: missing`: declaring a field is not measuring it.

`scales_with` is a hint for later imputation (`pop`, `income`, `area`,
`governance`, `none`); it is never used to invent a value.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

REGISTRY_VERSION = "v3"

ALL_SCOPES = ("city", "district", "state", "national")
SAMPLE_ONLY = ("sample",)
CITY_ONLY = ("city", "district")
SCALES = ("pop", "income", "area", "governance", "none")

TWN_FIELDS = (
    "population", "employment_rate", "industrial_units", "industrial_capacity",
    "water_supply_mld", "energy_reliability", "power_supply_hours",
    "air_quality_pm25", "road_km", "municipal_budget_cr",
)

# name: (group, unit, range, scales_with, used_by_model, allowed_scopes)
_SPECS: Dict[str, tuple] = {
    # --- existing TWN series ---
    "population": ("demographic", "people", (0, 1e9), "pop", True, ALL_SCOPES),
    "employment_rate": ("economy", "fraction", (0, 1), "none", False, ALL_SCOPES),
    "industrial_units": ("economy", "count", (0, 1e8), "pop", True, ALL_SCOPES),
    "industrial_capacity": ("economy", "fraction", (0, 1), "income", False, ALL_SCOPES),
    "water_supply_mld": ("space", "MLD", (0, 1e6), "pop", False, ALL_SCOPES + SAMPLE_ONLY),
    "energy_reliability": ("economy", "fraction", (0, 1), "governance", False, ALL_SCOPES + SAMPLE_ONLY),
    "power_supply_hours": ("economy", "hours/day", (0, 24), "governance", False, CITY_ONLY + SAMPLE_ONLY),
    "air_quality_pm25": ("welfare", "ug/m3", (0, 2000), "none", False, ALL_SCOPES + SAMPLE_ONLY),
    "road_km": ("space", "km", (0, 1e6), "pop", True, ALL_SCOPES),
    "municipal_budget_cr": ("economy", "crore INR", (0, 1e8), "income", True, ALL_SCOPES),
    # --- demographic ---
    "births": ("demographic", "people/year", (0, 1e8), "pop", False, ALL_SCOPES),
    "deaths": ("demographic", "people/year", (0, 1e8), "pop", False, ALL_SCOPES),
    "fertility_rate": ("demographic", "births per woman", (0, 12), "pop", False, ALL_SCOPES),
    "age_structure": ("demographic", "fraction per band", (0, 1), "pop", False, ALL_SCOPES),
    "migration": ("demographic", "people/year", (-1e8, 1e8), "pop", False, ALL_SCOPES),
    "household_size": ("demographic", "people/household", (0.5, 30), "pop", False, ALL_SCOPES),
    "sex_ratio": ("demographic", "females per 1000 males", (0, 2000), "pop", False, ALL_SCOPES),
    "sc_share": ("demographic", "percent", (0, 100), "pop", False, ALL_SCOPES),
    "st_share": ("demographic", "percent", (0, 100), "pop", False, ALL_SCOPES),
    "literacy_rate": ("welfare", "percent", (0, 100), "income", False, ALL_SCOPES),
    "workforce_participation_rate": ("economy", "percent", (0, 100), "pop", False, ALL_SCOPES),
    # --- welfare inputs (multi-dimensional welfare is reported per dimension) ---
    "health": ("welfare", "index 0-1", (0, 1), "income", False, ALL_SCOPES),
    "safety": ("welfare", "index 0-1", (0, 1), "governance", False, ALL_SCOPES),
    "education": ("welfare", "index 0-1", (0, 1), "income", False, ALL_SCOPES),
    "housing": ("welfare", "index 0-1", (0, 1), "income", False, ALL_SCOPES),
    "social_ties_proxy": ("welfare", "index 0-1", (0, 1), "income", False, ALL_SCOPES),
    "status_role_proxy": ("welfare", "index 0-1", (0, 1), "income", False, ALL_SCOPES),
    "leisure": ("welfare", "hours/day", (0, 24), "income", False, ALL_SCOPES),
    # --- economy ---
    "gdp_nsdp": ("economy", "crore INR/year", (0, 1e9), "income", False, ALL_SCOPES),
    "nsdp_per_capita": ("economy", "INR/person/year", (0, 1e7), "income", False, ALL_SCOPES),
    "sector_shares": ("economy", "fraction", (0, 1), "income", False, ALL_SCOPES),
    "capital_stock_proxy": ("economy", "crore INR", (0, 1e9), "income", False, ALL_SCOPES),
    "savings_rate": ("economy", "fraction", (0, 1), "income", False, ALL_SCOPES),
    # --- space ---
    "area_km2": ("space", "km2", (0, 1e6), "area", False, ALL_SCOPES),
    "density": ("space", "people/km2", (0, 1e6), "area", False, ALL_SCOPES),
    "usable_land": ("space", "km2", (0, 1e6), "area", False, ALL_SCOPES),
    # --- materials (a real constraint, never privileged) ---
    "material_intensity": ("materials", "kg per unit output", (0, 1e6), "income", False, ALL_SCOPES),
    # --- FireFlow industrial graph (H16): sample scope only, never anchors ---
    "network_firms_sample": ("economy", "count", (0, 1e8), "none", False, SAMPLE_ONLY),
    "network_headcount_sample": ("economy", "people", (0, 1e9), "none", False, SAMPLE_ONLY),
    "network_offers_sample": ("economy", "count", (0, 1e8), "none", False, SAMPLE_ONLY),
    "network_shifts_sample": ("economy", "shifts/day", (0, 24), "none", False, SAMPLE_ONLY),
    "network_capacity_share_sample": ("economy", "fraction", (0, 1), "none", False, SAMPLE_ONLY),
}


def build_registry() -> Dict[str, Any]:
    fields: Dict[str, Dict[str, Any]] = {}
    for name, (group, unit, rng, scales, used, scopes) in _SPECS.items():
        fields[name] = {
            "group": group,
            "unit": unit,
            "allowed_scopes": list(scopes),
            "valid_range": list(rng) if rng else None,
            "scales_with": scales,
            "used_by_model": bool(used),
            "default_truth": "missing",
        }
    return {"version": REGISTRY_VERSION, "scope_values": list(ALL_SCOPES),
            "scales_with_values": list(SCALES), "fields": fields}


def save_registry(path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_registry(), indent=1, sort_keys=True) + "\n")
    return out


def load_registry(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text())


def field_spec(registry: Dict[str, Any], field: str) -> Optional[Dict[str, Any]]:
    return (registry.get("fields") or {}).get(field)


def field_names(registry: Optional[Dict[str, Any]] = None,
                group: Optional[str] = None) -> List[str]:
    fields = (registry or build_registry()).get("fields") or {}
    return [n for n, s in fields.items() if group is None or s["group"] == group]


def groups(registry: Optional[Dict[str, Any]] = None) -> Iterable[str]:
    fields = (registry or build_registry()).get("fields") or {}
    return sorted({s["group"] for s in fields.values()})


__all__ = ["REGISTRY_VERSION", "ALL_SCOPES", "TWN_FIELDS", "build_registry",
           "save_registry", "load_registry", "field_spec", "field_names",
           "groups"]
