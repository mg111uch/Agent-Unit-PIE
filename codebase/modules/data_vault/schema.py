"""Vault observation record and quality checks (H02).

An observation is immutable: value, unit, year, scope, source_id and the shared
`Provenance` block. Corrections are appended with `supersedes`; nothing is ever
edited in place. Missing is represented by the *absence* of an observation and
by `coverage()`, never by a zero.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional

from modules.common.provenance import Provenance, Scope, TruthTier

TRUTH_SCORE = {
    TruthTier.OBSERVED: 1.0,
    TruthTier.DERIVED: 0.8,
    TruthTier.IMPUTED: 0.5,
    TruthTier.PLACEHOLDER: 0.3,
    TruthTier.MISSING: 0.0,
}
CURRENT_YEAR = 2026
MIN_YEAR = 1900
FLAG_PENALTY = 0.1


class VaultError(Exception):
    """Base class for vault failures."""


class AppendOnlyError(VaultError):
    """An immutable record was edited, or a correction broke the chain."""


class ChecksumError(VaultError):
    """A raw source no longer matches its manifest hash."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      default=str)


def observation_id(city_id: str, field: str, source_id: str, value: Any,
                   year: Optional[int], scope: str, truth: str,
                   supersedes: Optional[str] = None) -> str:
    """Deterministic id: re-ingesting the same facts is idempotent."""
    blob = _canonical({"city_id": city_id, "field": field,
                       "source_id": source_id, "value": value, "year": year,
                       "scope": scope, "truth": truth,
                       "supersedes": supersedes})
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:20]


@dataclass(frozen=True)
class Observation:
    city_id: str
    field: str
    value: Any
    unit: str
    year: Optional[int]
    scope: Scope
    provenance: Provenance
    source_id: str
    supersedes: Optional[str] = None
    observation_id: str = ""
    quality: Dict[str, Any] = field(default_factory=dict)
    ingested_at: str = ""

    def __post_init__(self) -> None:
        if not str(self.city_id or "").strip():
            raise VaultError("observation requires a city_id")
        if not str(self.source_id or "").strip():
            raise VaultError("observation requires a source_id")
        scope = Scope(self.scope)
        object.__setattr__(self, "scope", scope)
        if self.provenance.truth is TruthTier.MISSING:
            if self.value is not None:
                raise VaultError("missing must be None, never zero")
        elif self.value is None:
            raise VaultError("non-missing observation needs a value")
        if self.year is not None:
            object.__setattr__(self, "year", int(self.year))
        oid = self.observation_id or observation_id(
            self.city_id, self.field, self.source_id, self.value, self.year,
            scope.value, self.provenance.truth.value, self.supersedes)
        object.__setattr__(self, "observation_id", oid)
        object.__setattr__(self, "ingested_at", self.ingested_at or utc_now())

    @property
    def truth(self) -> TruthTier:
        return self.provenance.truth

    @property
    def usable_as_anchor(self) -> bool:
        return self.provenance.usable_as_anchor and self.scope is Scope.CITY

    def to_dict(self) -> Dict[str, Any]:
        return {
            "observation_id": self.observation_id,
            "city_id": self.city_id,
            "field": self.field,
            "value": self.value,
            "unit": self.unit,
            "year": self.year,
            "scope": self.scope.value,
            "source_id": self.source_id,
            "supersedes": self.supersedes,
            "provenance": self.provenance.to_dict(),
            "quality": dict(self.quality),
            "ingested_at": self.ingested_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Observation":
        d = dict(data or {})
        return cls(
            city_id=d["city_id"], field=d["field"], value=d.get("value"),
            unit=d.get("unit", ""), year=d.get("year"),
            scope=d.get("scope", "city"),
            provenance=Provenance.from_dict(d["provenance"]),
            source_id=d.get("source_id", ""),
            supersedes=d.get("supersedes"),
            observation_id=d.get("observation_id", ""),
            quality=dict(d.get("quality") or {}),
            ingested_at=d.get("ingested_at", ""),
        )


def check_quality(spec: Optional[Mapping[str, Any]], value: Any, unit: str,
                  year: Optional[int], scope: str, provenance: Provenance,
                  duplicate: bool = False) -> Dict[str, Any]:
    """Return `{score, flags}`; never repairs or fabricates a value."""
    flags = []
    if spec is None:
        flags.append("unknown_field")
    else:
        if unit and unit != spec.get("unit"):
            flags.append("unit_mismatch")
        allowed = spec.get("allowed_scopes") or []
        if allowed and scope not in allowed:
            flags.append("scope_not_allowed")
        rng = spec.get("valid_range")
        if rng and isinstance(value, (int, float)) and not isinstance(value, bool):
            if value < rng[0] or value > rng[1]:
                flags.append("out_of_range")
    if year is not None and not (MIN_YEAR <= year <= CURRENT_YEAR + 1):
        flags.append("year_out_of_range")
    if duplicate:
        flags.append("duplicate")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        if value is not None:
            flags.append("non_numeric")
    base = TRUTH_SCORE.get(provenance.truth, 0.0) * provenance.confidence
    score = max(0.0, round(base - FLAG_PENALTY * len(flags), 4))
    return {"score": score, "flags": sorted(flags)}


def is_placeholder_truth(truth: TruthTier) -> bool:
    """Coverage treats imputed and placeholder as stand-ins, not observation."""
    return truth in (TruthTier.IMPUTED, TruthTier.PLACEHOLDER)


__all__ = ["Observation", "VaultError", "AppendOnlyError", "ChecksumError",
           "check_quality", "observation_id", "is_placeholder_truth",
           "TRUTH_SCORE", "utc_now"]
