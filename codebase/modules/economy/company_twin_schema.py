"""INT-07: one versioned company-twin schema, shared truth tiers.

FireFlow is the data plane (derived transactions, owner feeds, observations);
PIE is the model plane (CompanyTwin profile, simulation). Both produce the same
`company_twin.v1` shape, keyed by the same Unit id (`company_<id>`), so the two
implementations can be merged without inventing a second schema or store.

The frozen `digital_twins` package is only imported for its TRUTH enum — never
edited here.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from modules.digital_twins.city_state import TRUTH

SCHEMA_VERSION = "company_twin.v1"
UNIT_PREFIX = "company_"

# Highest fidelity first; merge keeps the strongest evidence for a field.
PRECEDENCE = (
    "OBSERVED", "TRANSACTION_DERIVED", "THIRD_PARTY_VERIFIED",
    "OWNER_REPORTED", "AI_INFERRED", "SIMULATED",
)


def unit_id(business_id: Any) -> str:
    return f"{UNIT_PREFIX}{business_id}"


def field(value: Any, truth: str, source: str, as_of: str = "") -> Dict[str, Any]:
    if truth not in TRUTH:
        raise ValueError(f"unknown truth tier {truth!r}; expected one of {TRUTH}")
    return {"value": value, "truth": truth, "source": source, "as_of": as_of}


def _put(fields: Dict[str, Any], name: str, value: Any,
         truth: str, source: str) -> None:
    if value is not None:
        fields[name] = field(value, truth, source)


def from_fireflow(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """FF data plane -> canonical v1 shape (no writes, pure translation)."""
    snap = snapshot or {}
    business = snap.get("business") or {}
    bid = snap.get("business_id") or business.get("id") or "unknown"
    fields: Dict[str, Any] = {}
    for name, value in (snap.get("derived") or {}).items():
        _put(fields, name, value, "TRANSACTION_DERIVED", "fireflow")
    for name, value in (snap.get("reported") or {}).items():
        _put(fields, name, value, "OWNER_REPORTED", "fireflow:owner_feed")
    for obs in snap.get("observations") or []:
        name = obs.get("metric")
        if name:
            _put(fields, name, obs.get("value"), "OBSERVED", "fireflow:sensor")
    return {"schema_version": SCHEMA_VERSION, "unit_id": unit_id(bid),
            "plane": "data", "fields": fields}


def from_company_twin(twin: Any) -> Dict[str, Any]:
    """PIE model plane -> canonical v1 shape (no writes, pure translation)."""
    p = getattr(twin, "profile", {}) or {}
    fields: Dict[str, Any] = {}
    for name in ("name", "industry", "country", "employees", "market_cap"):
        _put(fields, name, p.get(name), "AI_INFERRED", "pie:company_twin")
    return {"schema_version": SCHEMA_VERSION,
            "unit_id": unit_id(getattr(twin, "company_id", "unknown")),
            "plane": "model", "fields": fields}


def prefer(a: Dict[str, Any], b: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Keep the field backed by the higher-fidelity truth tier."""
    if not b:
        return a
    rank = {t: i for i, t in enumerate(PRECEDENCE)}
    return b if rank.get(b["truth"], 99) < rank.get(a["truth"], 99) else a


def merge(*shapes: Dict[str, Any]) -> Dict[str, Any]:
    """Merge data-plane and model-plane shapes; data plane wins on ties."""
    fields: Dict[str, Any] = {}
    unit = ""
    for shape in shapes:
        unit = unit or (shape or {}).get("unit_id", "")
        for name, entry in ((shape or {}).get("fields") or {}).items():
            fields[name] = prefer(entry, fields.get(name))
    return {"schema_version": SCHEMA_VERSION, "unit_id": unit, "fields": fields}
