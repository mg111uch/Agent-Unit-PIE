"""Vault query API (H02). No network, no writes, no estimation.

    get(city, field, year=None, min_truth=None) -> record dict | None
    series(city, field)                          -> [record dicts]
    coverage(city, fields=None)                  -> observed/placeholder/missing
    manifest_version()                           -> str | None

`coverage` defaults to the ten TWN fields so it is comparable with
`scripts/sim/twins/twin_coverage.py`; pass `fields=` to count new registry groups. A
field with no observation is `missing`, never zero and never interpolated.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from modules.common.provenance import TruthTier
from modules.data_vault.field_registry import TWN_FIELDS
from modules.data_vault.schema import Observation, is_placeholder_truth
from modules.data_vault.store import VaultStore


def _store(root: Optional[str | Path] = None) -> VaultStore:
    return VaultStore(root)


def _min_rank(min_truth: Optional[str | TruthTier]) -> int:
    return 0 if min_truth is None else TruthTier(min_truth).rank


def get(city: str, field: str, year: Optional[int] = None,
        min_truth: Optional[str | TruthTier] = None,
        root: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    store = _store(root)
    rows = [o for o in store.observations(city) if o.field == field]
    if year is not None:
        rows = [o for o in rows if o.year == year]
    rows = [o for o in rows if o.provenance.truth.rank >= _min_rank(min_truth)]
    if not rows:
        return None
    rows.sort(key=lambda o: (o.year if o.year is not None else -1,
                             o.ingested_at))
    return rows[-1].to_dict()


def series(city: str, field: str,
           root: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    rows = [o for o in _store(root).observations(city) if o.field == field]
    rows.sort(key=lambda o: (o.year if o.year is not None else -1,
                             o.ingested_at))
    return [o.to_dict() for o in rows]


def _classify(obs: Optional[Observation]) -> str:
    if obs is None or obs.provenance.truth is TruthTier.MISSING:
        return "missing"
    return "placeholder" if is_placeholder_truth(obs.provenance.truth) \
        else "observed"


def coverage(city: str, fields: Optional[Iterable[str]] = None,
             root: Optional[str | Path] = None) -> Dict[str, Any]:
    store = _store(root)
    wanted = list(fields) if fields is not None else list(TWN_FIELDS)
    by_field, by_truth = {}, {}
    counts = {"observed": 0, "placeholder": 0, "missing": 0}
    for name in wanted:
        obs = store.latest(city, name)
        kind = _classify(obs)
        by_field[name] = kind
        counts[kind] += 1
        if obs is not None:
            tier = obs.provenance.truth.value
            by_truth[tier] = by_truth.get(tier, 0) + 1
    total = len(wanted)
    return {
        "city_id": city,
        "series": total,
        **counts,
        "coverage": round(counts["observed"] / total, 3) if total else 0.0,
        "by_field": by_field,
        "by_truth": by_truth,
        "complete": total > 0 and counts["observed"] == total,
    }


def manifest_version(root: Optional[str | Path] = None) -> Optional[str]:
    return _store(root).manifest_version()


def fields(root: Optional[str | Path] = None) -> List[str]:
    return list(_store(root).registry().get("fields") or {})


__all__ = ["get", "series", "coverage", "manifest_version", "fields"]
