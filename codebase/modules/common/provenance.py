"""Shared provenance types (H01).

Every data value this project carries must state what it is, where it came
from, when, how much we trust it, and what geography it covers. The truth-tier
ladder is `observed > derived > imputed > placeholder > missing`; only the top
two tiers may anchor calibration.

`digital_twins.city_state` already defines a city-specific `TRUTH` vocabulary.
This module does not replace it: `from_city_field()` is the thin adapter from a
`city_state.field(...)` dict to `Provenance`. The frozen module stays the owner
of twin fields; new SMDE code consumes the shared type.

Missing is `None`, never zero. An imputed or placeholder value is a prior and
can never be `usable_as_anchor`.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple


class TruthTier(str, Enum):
    """Ordered evidence quality; `rank` is larger for stronger evidence."""

    OBSERVED = "observed"
    DERIVED = "derived"
    IMPUTED = "imputed"
    PLACEHOLDER = "placeholder"
    MISSING = "missing"

    @property
    def rank(self) -> int:
        return _RANK[self]


_RANK = {TruthTier.OBSERVED: 4, TruthTier.DERIVED: 3, TruthTier.IMPUTED: 2,
         TruthTier.PLACEHOLDER: 1, TruthTier.MISSING: 0}

#: Tiers that may be used as a calibration anchor.
ANCHOR_TIERS = frozenset({TruthTier.OBSERVED, TruthTier.DERIVED})


class Scope(str, Enum):
    CITY = "city"
    DISTRICT = "district"
    STATE = "state"
    NATIONAL = "national"
    #: A FireFlow-derived sample: a lower bound for a stated region/period.
    #: Never a city total and never an anchor (see integration/CONTRACT.md §4).
    SAMPLE = "sample"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Provenance:
    """A value plus the evidence needed to decide whether to trust it.

    Parameters
    ----------
    value: number, string or `None`. `None` is required for `MISSING`.
    source: non-empty origin label (dataset, survey, model, or gap reason).
    truth: one of `TruthTier`.
    confidence: 0..1; `MISSING` is forced to 0.
    timestamp: ISO-8601 string; defaults to now for non-missing values.
    scope: `Scope` (city, district, state, national).
    interval: optional `(low, high)` uncertainty interval.
    usable_as_anchor: defaults to truth tier; `False` for imputed or weaker.
    """

    value: Any
    source: str
    truth: TruthTier = TruthTier.OBSERVED
    confidence: float = 0.5
    timestamp: Optional[str] = None
    scope: Scope = Scope.CITY
    interval: Optional[Tuple[float, float]] = None
    usable_as_anchor: Optional[bool] = None
    extras: Dict[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        truth = TruthTier(self.truth)
        scope = Scope(self.scope)
        object.__setattr__(self, "truth", truth)
        object.__setattr__(self, "scope", scope)

        if not str(self.source or "").strip():
            raise ValueError("provenance requires a non-empty source")
        conf = float(self.confidence)
        if not 0.0 <= conf <= 1.0:
            raise ValueError("confidence must be in [0, 1]")
        if truth is TruthTier.MISSING:
            if self.value is not None:
                raise ValueError("missing values must be None, never zero")
            conf = 0.0
        elif self.value is None:
            raise ValueError("only missing values may be None")
        object.__setattr__(self, "confidence", conf)

        if self.interval is not None:
            lo, hi = (float(x) for x in self.interval)
            if lo > hi:
                raise ValueError("interval must be (low, high)")
            object.__setattr__(self, "interval", (lo, hi))

        allowed = self.usable_as_anchor
        if allowed is None:
            allowed = truth in ANCHOR_TIERS
        elif allowed and truth not in ANCHOR_TIERS:
            raise ValueError(f"{truth.value} values are priors, not anchors")
        object.__setattr__(self, "usable_as_anchor", bool(allowed))

        if truth is TruthTier.MISSING:
            ts = self.timestamp
        else:
            ts = self.timestamp or utc_now()
        object.__setattr__(self, "timestamp", ts)

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "value": self.value,
            "timestamp": self.timestamp,
            "source": self.source,
            "truth": self.truth.value,
            "confidence": self.confidence,
            "scope": self.scope.value,
            "interval": list(self.interval) if self.interval else None,
            "usable_as_anchor": self.usable_as_anchor,
        }
        if self.extras:
            out["extras"] = dict(self.extras)
        return out

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Provenance":
        d = dict(data or {})
        interval = d.get("interval")
        return cls(
            value=d.get("value"),
            source=d.get("source", ""),
            truth=TruthTier(d.get("truth", TruthTier.MISSING)),
            confidence=d.get("confidence", 0.0),
            timestamp=d.get("timestamp"),
            scope=Scope(d.get("scope", Scope.CITY)),
            interval=tuple(interval) if interval else None,
            usable_as_anchor=d.get("usable_as_anchor"),
            extras=dict(d.get("extras") or {}),
        )

    def with_value(self, value: Any, **changes: Any) -> "Provenance":
        """Copy with a new value (the frozen dataclass stays immutable)."""
        return replace(self, value=value, **changes)


# --- adapter: frozen digital_twins.city_state -> shared Provenance ----------

#: Mapping of `city_state.TRUTH` tiers onto the shared ladder. Third-party
#: verified and owner-reported values are measurements/reports, so `observed`;
#: transaction-derived is computed, so `derived`; AI inference is a prior and
#: simulator output is a stand-in, so neither can anchor.
CITY_STATE_TRUTH: Dict[str, TruthTier] = {
    "OBSERVED": TruthTier.OBSERVED,
    "THIRD_PARTY_VERIFIED": TruthTier.OBSERVED,
    "OWNER_REPORTED": TruthTier.OBSERVED,
    "TRANSACTION_DERIVED": TruthTier.DERIVED,
    "AI_INFERRED": TruthTier.IMPUTED,
    "SIMULATED": TruthTier.PLACEHOLDER,
}


def from_city_state_truth(tier: str) -> TruthTier:
    """Translate a frozen `city_state.TRUTH` label; unknown -> imputed."""
    return CITY_STATE_TRUTH.get(str(tier or "").upper(), TruthTier.IMPUTED)


def from_city_field(raw: Mapping[str, Any], *,
                    default_scope: str | Scope = Scope.CITY) -> Provenance:
    """Wrap one `city_state.field(...)` dict without importing/editing it.

    A field whose `value` is `None`, or whose truth is `AI_INFERRED` with a
    placeholder source, is kept as `missing`/`placeholder`; never coerced.
    """
    d = dict(raw or {})
    truth = from_city_state_truth(d.get("truth"))
    source = str(d.get("source") or "unknown")
    if str(source).startswith("placeholder:"):
        truth = TruthTier.PLACEHOLDER
    if d.get("value") is None:
        truth = TruthTier.MISSING
    geo = d.get("geography") or {}
    scope = d.get("scope") or geo.get("scope") or default_scope
    interval = d.get("interval")
    return Provenance(
        value=d.get("value"),
        source=source,
        truth=truth,
        confidence=d.get("confidence", 0.0),
        timestamp=d.get("timestamp") or None,
        scope=scope,
        interval=tuple(interval) if interval else None,
        extras={k: v for k, v in d.items()
                if k not in {"value", "source", "truth", "confidence",
                             "timestamp", "scope", "interval", "geography"}},
    )


__all__ = [
    "TruthTier", "Scope", "Provenance", "ANCHOR_TIERS", "CITY_STATE_TRUTH",
    "from_city_state_truth", "from_city_field", "utc_now",
]
