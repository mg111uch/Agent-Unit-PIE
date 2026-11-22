"""Model Registry (H07).

Every candidate model version is registered once and never overwritten. A
record carries its specification, data provenance, assumptions, limitations,
train/validation sets, parameters, held-out error, uncertainty and experiment
ids. Status moves forward only: `candidate -> validated -> promoted`.

Rollback does not edit history: it re-promotes an earlier version that was
already promoted, and appends a new promotion event. JSON state lives at
`data/discovery/models.json`.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .storage import discovery_dir, read_json, utc_now, write_json

VERSION = "model-registry/v1"
STATUSES = ("candidate", "validated", "promoted")
_RANK = {"candidate": 0, "validated": 1, "promoted": 2}
_CONTENT_KEYS = ("model_id", "version", "specification", "provenance",
                 "assumptions", "limitations", "train_set", "validation_set",
                 "parameters", "prediction_error", "uncertainty",
                 "experiment_log_ids", "created_at")


class RegistryError(ValueError):
    pass


class ImmutabilityError(RegistryError):
    pass


class ModelNotFound(RegistryError):
    pass


class StatusError(RegistryError):
    pass


def _empty() -> Dict[str, Any]:
    return {"version": VERSION, "models": {}, "events": []}


def _content_hash(record: Mapping[str, Any]) -> str:
    body = {k: record.get(k) for k in _CONTENT_KEYS}
    blob = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def _strings(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


class ModelRegistry:
    def __init__(self, path: Optional[str | Path] = None, *,
                 root: Optional[str | Path] = None):
        self.path = (Path(path) if path is not None
                     else discovery_dir(root) / "models.json")
        self._payload = read_json(self.path, _empty())

    def save(self) -> Path:
        return write_json(self.path, self._payload)

    def to_dict(self) -> Dict[str, Any]:
        return copy.deepcopy(self._payload)

    def _event(self, kind: str, **details: Any) -> None:
        self._payload["events"].append({"event": kind, "at": utc_now(),
                                        **details})

    def _bucket(self, model_id: str) -> Dict[str, Any]:
        return self._payload["models"][model_id]

    # --- registration ----------------------------------------------------
    def register(self, model_id: str, version: str, *,
                 specification: Any, provenance: Mapping[str, Any],
                 assumptions: Iterable[str] = (),
                 limitations: Iterable[str] = (),
                 train_set: Any = None, validation_set: Any = None,
                 parameters: Optional[Mapping[str, Any]] = None,
                 prediction_error: Any = None, uncertainty: Any = None,
                 experiment_log_ids: Iterable[str] = (),
                 status: str = "candidate") -> Dict[str, Any]:
        model_id, version = str(model_id).strip(), str(version).strip()
        if not model_id or not version:
            raise RegistryError("model id and version must be non-empty")
        if status not in ("candidate", "validated"):
            raise RegistryError("register as candidate/validated; use promote() for promoted")
        spec = copy.deepcopy(specification)
        if isinstance(spec, Mapping):
            if not (spec.get("equations") or spec.get("code_path")):
                raise RegistryError("specification needs 'equations' or 'code_path'")
        elif not str(spec or "").strip():
            raise RegistryError("specification must be non-empty")
        if not isinstance(provenance, Mapping) or not provenance:
            raise RegistryError("provenance mapping is required")
        bucket = self._payload["models"].setdefault(
            model_id, {"versions": {}, "latest": None, "current": None,
                       "promotions": []})
        if version in bucket["versions"]:
            raise ImmutabilityError(
                f"{model_id}@{version} is already registered; register a new version")
        now = utc_now()
        record = {"model_id": model_id, "version": version, "status": status,
                  "specification": spec, "provenance": copy.deepcopy(dict(provenance)),
                  "assumptions": _strings(assumptions),
                  "limitations": _strings(limitations),
                  "train_set": copy.deepcopy(train_set),
                  "validation_set": copy.deepcopy(validation_set),
                  "parameters": copy.deepcopy(dict(parameters or {})),
                  "prediction_error": copy.deepcopy(prediction_error),
                  "uncertainty": copy.deepcopy(uncertainty),
                  "experiment_log_ids": _strings(experiment_log_ids),
                  "created_at": now, "status_history": [
                      {"from": None, "to": status, "at": now,
                       "reason": "registered", "experiment_log_ids": []}],
                  "content_hash": None}
        record["content_hash"] = _content_hash(record)
        bucket["versions"][version] = record
        bucket["latest"] = version
        self._event("register", model_id=model_id, version=version, status=status)
        self.save()
        return copy.deepcopy(record)

    def record(self, model_id: str,
               version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        bucket = self._payload["models"].get(model_id)
        if bucket is None:
            return None
        chosen = version or bucket.get("latest")
        record = bucket["versions"].get(chosen)
        return copy.deepcopy(record) if record else None

    get = record

    def versions(self, model_id: str) -> List[Dict[str, Any]]:
        bucket = self._payload["models"].get(model_id)
        if bucket is None:
            return []
        return [copy.deepcopy(r) for r in bucket["versions"].values()]

    def models(self) -> List[Dict[str, Any]]:
        out = []
        for model_id in self._payload["models"]:
            latest = self.record(model_id)
            current = self.current(model_id)
            if latest is not None:
                latest = dict(latest)
                latest["current_version"] = current["version"] if current else None
                latest["version_count"] = len(self.versions(model_id))
                out.append(latest)
        return out

    def verify(self, model_id: str, version: Optional[str] = None) -> Dict[str, Any]:
        record = self.record(model_id, version)
        if record is None:
            raise ModelNotFound(f"unknown model: {model_id}@{version}")
        expected = record.get("content_hash")
        actual = _content_hash(record)
        return {"ok": expected == actual, "expected": expected, "actual": actual}

    # --- status ----------------------------------------------------------
    def _change_status(self, model_id: str, version: str, status: str, *,
                       reason: str, experiment_log_ids: Iterable[str] = ()) \
            -> Dict[str, Any]:
        if status not in STATUSES:
            raise StatusError(f"unknown status {status!r}; expected {STATUSES}")
        bucket = self._payload["models"].get(model_id)
        if bucket is None or version not in bucket["versions"]:
            raise ModelNotFound(f"unknown model: {model_id}@{version}")
        record = bucket["versions"][version]
        old = record["status"]
        if _RANK[status] <= _RANK[old]:
            raise StatusError(f"status must move forward: {old} -> {status}")
        now = utc_now()
        record["status"] = status
        record["status_history"].append({
            "from": old, "to": status, "at": now, "reason": str(reason or ""),
            "experiment_log_ids": _strings(experiment_log_ids)})
        self._event("status", model_id=model_id, version=version,
                    **{"from": old, "to": status, "reason": str(reason or "")})
        self.save()
        return copy.deepcopy(record)

    def validate(self, model_id: str, version: str, *, reason: str = "",
                 experiment_log_ids: Iterable[str] = ()) -> Dict[str, Any]:
        return self._change_status(model_id, version, "validated",
                                   reason=reason,
                                   experiment_log_ids=experiment_log_ids)

    def promote(self, model_id: str, version: str, *, reason: str = "",
                decision: Optional[Mapping[str, Any]] = None,
                experiment_log_ids: Iterable[str] = ()) -> Dict[str, Any]:
        if decision is not None and not decision.get("promote"):
            raise StatusError("promotion gate did not approve this candidate")
        bucket = self._payload["models"].get(model_id)
        if bucket is None or version not in bucket["versions"]:
            raise ModelNotFound(f"unknown model: {model_id}@{version}")
        if bucket["versions"][version]["status"] == "candidate":
            raise StatusError("candidate must be validated before promotion")
        if bucket["versions"][version]["status"] == "validated":
            self._change_status(model_id, version, "promoted", reason=reason,
                                experiment_log_ids=experiment_log_ids)
        bucket = self._bucket(model_id)
        bucket["current"] = version
        bucket["promotions"].append({"version": version, "at": utc_now(),
                                     "reason": str(reason or "")})
        self._event("promote", model_id=model_id, version=version,
                    reason=str(reason or ""))
        self.save()
        return copy.deepcopy(bucket["versions"][version])

    def current(self, model_id: str) -> Optional[Dict[str, Any]]:
        bucket = self._payload["models"].get(model_id)
        if bucket is None or not bucket.get("current"):
            return None
        return copy.deepcopy(bucket["versions"].get(bucket["current"]))

    def promoted_versions(self, model_id: str) -> List[str]:
        bucket = self._payload["models"].get(model_id)
        if bucket is None:
            return []
        return [p["version"] for p in bucket.get("promotions", [])]

    def rollback(self, model_id: str, *, reason: str = "") -> Dict[str, Any]:
        bucket = self._payload["models"].get(model_id)
        if bucket is None or not bucket.get("promotions"):
            raise ModelNotFound(f"no promotion history for {model_id}")
        previous = [p["version"] for p in bucket["promotions"]
                    if p["version"] != bucket.get("current")]
        if not previous:
            raise StatusError(f"{model_id} has no earlier promoted version to roll back to")
        target = previous[-1]
        bucket["current"] = target
        bucket["promotions"].append({"version": target, "at": utc_now(),
                                     "reason": f"rollback: {reason or 'manual'}"})
        self._event("rollback", model_id=model_id, version=target,
                    reason=str(reason or ""))
        self.save()
        return copy.deepcopy(bucket["versions"][target])

    # --- queries ---------------------------------------------------------
    def by_status(self, status: str) -> List[Dict[str, Any]]:
        out = []
        for model_id, bucket in self._payload["models"].items():
            for record in bucket["versions"].values():
                if record["status"] == status:
                    out.append(copy.deepcopy(record))
        return sorted(out, key=lambda r: (r["model_id"], r["version"]))

    def summary(self) -> Dict[str, Any]:
        records = [r for bucket in self._payload["models"].values()
                   for r in bucket["versions"].values()]
        return {"models": len(self._payload["models"]),
                "versions": len(records),
                "by_status": {s: sum(r["status"] == s for r in records)
                              for s in STATUSES},
                "current": {m: b.get("current")
                            for m, b in self._payload["models"].items()},
                "events": len(self._payload["events"])}


__all__ = ["VERSION", "STATUSES", "RegistryError", "ImmutabilityError",
           "ModelNotFound", "StatusError", "ModelRegistry"]
