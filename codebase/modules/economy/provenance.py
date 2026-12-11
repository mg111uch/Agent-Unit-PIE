"""Economic finding provenance (INT-06, completed by H57/CONTRACT §5).

A conversion or margin finding is only valid for the regime that produced it.
Fee policy is runtime-changeable, so every economic finding carries the
versions it was learned under:

    stamp() -> {"app_commit", "fee_policy_version", "offer_template_version",
                "model_version", "data_manifest_version"}

    finding = stamped({"kind": "conversion", "value": 0.11})
    needs_invalidation(finding, current)  # policy bumped since -> True
    mark_historical(finding)              # validity ACTIVE -> HISTORICAL

Fee/template source decision (H57, human 2026-12-10): FILE primary —
`data/economy/provenance.json` — with env (`PIE_FEE_POLICY_VERSION` /
`PIE_OFFER_TEMPLATE_VERSION`) overriding when set. The authoritative values
live in FireFlow's fee_config (no version string there to copy), so a human
writes the file from FF; PIE invents no value. While unset, stamps carry
`_UNKNOWN` ("unversioned") and `stamp()` warns loudly once per process.
Pre-H57 stored rows are marked `_UNKNOWN_HISTORICAL` by the fiscal
migration — never back-filled with current values.
"""
from __future__ import annotations

import json
import os
import warnings
from pathlib import Path
from typing import Any, Dict, Optional

FINDING_MEMORY_TYPE = "economic_findings"
_UNKNOWN = "unversioned"
_UNKNOWN_HISTORICAL = "_UNKNOWN_HISTORICAL"
UNKNOWN_VALUES = frozenset({"", _UNKNOWN, _UNKNOWN_HISTORICAL})
_warned_unknown: set = set()


def _root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT",
                               Path(__file__).resolve().parents[3] / "data"))


def _versions() -> Dict[str, str]:
    p = _root() / "economy" / "provenance.json"
    data: Dict[str, Any] = {}
    if p.exists():
        try:
            data = json.loads(p.read_text() or "{}")
        except ValueError:
            data = {}
    versions = {
        "fee_policy_version": str(os.environ.get(
            "PIE_FEE_POLICY_VERSION",
            data.get("fee_policy_version", _UNKNOWN))),
        "offer_template_version": str(os.environ.get(
            "PIE_OFFER_TEMPLATE_VERSION",
            data.get("offer_template_version", _UNKNOWN))),
    }
    if data.get("app_commit"):
        versions["app_commit"] = str(data["app_commit"])
    return versions


def _app_commit() -> str:
    env = os.environ.get("PIE_APP_COMMIT")
    if env:
        return env
    from_file = _versions().get("app_commit")
    if from_file:
        return from_file
    try:
        from kernel.git_version import current_commit
        return str(current_commit() or _UNKNOWN)
    except Exception:
        return _UNKNOWN


def _model_version() -> str:
    """Latest promoted SMDE model as `model_id@version`, else _UNKNOWN.

    Read lazily through the registry API only; any failure degrades to
    _UNKNOWN (loud via stamp()), never a guessed version.
    """
    try:
        from modules.model_discovery.registry import ModelRegistry
        promoted = [m for m in ModelRegistry().models()
                    if m.get("status") == "promoted" and m.get("model_id")]
        if not promoted:
            return _UNKNOWN
        latest = sorted(promoted, key=lambda m: (str(m["model_id"]),
                                                 str(m.get("version") or "")))[-1]
        return f"{latest['model_id']}@{latest.get('version') or _UNKNOWN}"
    except Exception:
        return _UNKNOWN


def _data_manifest_version() -> str:
    try:
        from modules.common.run_store import data_manifest_version
        return str(data_manifest_version() or _UNKNOWN)
    except Exception:
        return _UNKNOWN


def _warn_if_unknown(versions: Dict[str, str]) -> None:
    """Loud, once per process per unknown key: never a silent default (H57 R3)."""
    for key in ("fee_policy_version", "offer_template_version",
                "model_version", "data_manifest_version"):
        if versions.get(key) in UNKNOWN_VALUES and key not in _warned_unknown:
            _warned_unknown.add(key)
            warnings.warn(
                f"provenance stamp {key} is {_UNKNOWN} (unset): set it in "
                f"data/economy/provenance.json (file primary) or env; "
                f"outcomes stamped now carry an unknown {key}",
                UserWarning, stacklevel=3)


def stamp() -> Dict[str, str]:
    """The five version tags every economic finding must carry (CONTRACT §5)."""
    s = {"app_commit": _app_commit()}
    s.update(_versions())
    s["model_version"] = _model_version()
    s["data_manifest_version"] = _data_manifest_version()
    _warn_if_unknown(s)
    return s


def stamp_sources() -> Dict[str, str]:
    """Where each version came from: env | file | registry | missing."""
    p = _root() / "economy" / "provenance.json"
    env_fee = bool(os.environ.get("PIE_FEE_POLICY_VERSION"))
    env_tpl = bool(os.environ.get("PIE_OFFER_TEMPLATE_VERSION"))
    file_has = p.exists()
    data: Dict[str, Any] = {}
    if file_has:
        try:
            data = json.loads(p.read_text() or "{}")
        except ValueError:
            data = {}
    return {
        "fee_policy_version": "env" if env_fee else
            ("file" if data.get("fee_policy_version") else "missing"),
        "offer_template_version": "env" if env_tpl else
            ("file" if data.get("offer_template_version") else "missing"),
        "app_commit": "env" if os.environ.get("PIE_APP_COMMIT") else
            ("file" if data.get("app_commit") else "git"),
        "model_version": "registry" if _model_version() not in UNKNOWN_VALUES else "missing",
        "data_manifest_version": "vault" if _data_manifest_version() not in UNKNOWN_VALUES else "missing",
    }


def stamped(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Return `payload` with a `provenance` block (never mutates the input)."""
    out = dict(payload or {})
    out["provenance"] = {"source": "fireflow_app", **stamp(),
                         **(out.get("provenance") or {})}
    out.setdefault("validity", {"status": "ACTIVE"})
    return out


def is_current(finding: Dict[str, Any],
               current: Optional[Dict[str, str]] = None) -> bool:
    """True only when the finding was learned under today's regime."""
    f = finding or {}
    return (f.get("validity", {}).get("status") != "HISTORICAL"
            and not needs_invalidation(f, current))


def needs_invalidation(finding: Dict[str, Any],
                       current: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Compare a finding's regime with today's. Returns drift, empty = valid."""
    want = current or stamp()
    have = (finding or {}).get("provenance") or {}
    drift = {k: {"was": have.get(k, _UNKNOWN), "now": want.get(k, _UNKNOWN)}
             for k in want if have.get(k, _UNKNOWN) != want.get(k, _UNKNOWN)}
    return drift


def mark_historical(finding: Dict[str, Any], reason: str = "regime changed") -> Dict[str, Any]:
    """Flip a stored finding to HISTORICAL (persisted if it has an id)."""
    out = dict(finding or {})
    out["validity"] = {"status": "HISTORICAL", "reason": reason, **stamp()}
    fid = out.get("finding_id")
    if fid:
        from kernel.memory.memory_engine import memory_engine
        memory_engine.save_object(FINDING_MEMORY_TYPE, str(fid), out)
    return out


def apply_invalidation(findings, current: Optional[Dict[str, str]] = None):
    """Mark every finding whose regime drifted. Returns (changed, kept)."""
    changed, kept = [], []
    for f in findings or []:
        if needs_invalidation(f, current):
            changed.append(mark_historical(f))
        else:
            kept.append(f)
    return changed, kept


def invalidate_on_policy_change(findings, current: Optional[Dict[str, str]] = None):
    """Hook for a fee-policy/template bump: drifted findings become HISTORICAL.

    `mark_historical` persists via the kernel memory engine when the finding
    has an id; no second store is introduced.
    """
    return apply_invalidation(findings, current)
