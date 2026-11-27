"""Append-only vault storage and raw-source manifest (H02).

    store = VaultStore(root="data/vault")
    store.ensure()                       # manifest + field registry
    store.register_raw(source_id, path, retrieval_date="2026-11-06", ...)
    store.append(observation)            # idempotent; never edits a record
    store.verify_source(source_id)       # sha256 check

Raw files are copied once per `<source_id>/<retrieval_date>/`; observations are
JSONL per city and only ever opened in append mode. Rewriting either is an
error, not a convenience.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from modules.data_vault import field_registry
from modules.data_vault.schema import (
    AppendOnlyError,
    ChecksumError,
    Observation,
    VaultError,
    check_quality,
    utc_now,
)

VAULT_VERSION = "v0.1.0"
SCHEMA_VERSION = "observation/v1"
REPO_ROOT = Path(__file__).resolve().parents[3]


def data_root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT", str(REPO_ROOT / "data")))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9_.-]+", "_", str(text).lower()).strip("_")


class VaultStore:
    def __init__(self, root: Optional[str | Path] = None):
        self.root = Path(root) if root is not None else data_root() / "vault"

    # --- paths -----------------------------------------------------------
    @property
    def manifest_path(self) -> Path:
        return self.root / "manifest.json"

    @property
    def registry_path(self) -> Path:
        return self.root / "field_registry.json"

    @property
    def observations_dir(self) -> Path:
        return self.root / "observations"

    @property
    def raw_dir(self) -> Path:
        return self.root / "raw"

    def observation_path(self, city_id: str) -> Path:
        return self.observations_dir / f"{_slug(city_id)}.jsonl"

    # --- manifest --------------------------------------------------------
    def manifest(self) -> Dict[str, Any]:
        if not self.manifest_path.is_file():
            return {}
        return json.loads(self.manifest_path.read_text())

    def manifest_version(self) -> Optional[str]:
        version = self.manifest().get("version")
        return str(version) if version is not None else None

    def ensure(self, version: str = VAULT_VERSION) -> Dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        self.observations_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        if not self.registry_path.is_file():
            field_registry.save_registry(self.registry_path)
        meta = self.manifest()
        if not meta:
            meta = {"version": version, "schema": SCHEMA_VERSION,
                    "created_at": utc_now(), "updated_at": utc_now(),
                    "roots": {"raw": "raw", "observations": "observations"},
                    "sources": []}
        elif not meta.get("version"):
            meta["version"] = version
            meta["updated_at"] = utc_now()
        self._write_manifest(meta)
        return meta

    def _write_manifest(self, meta: Mapping[str, Any]) -> None:
        tmp = self.manifest_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dict(meta), indent=1, sort_keys=True) + "\n")
        tmp.replace(self.manifest_path)

    def source(self, source_id: str) -> Optional[Dict[str, Any]]:
        for entry in self.manifest().get("sources") or []:
            if entry.get("source_id") == source_id:
                return entry
        return None

    # --- raw sources -----------------------------------------------------
    def register_raw(self, source_id: str, source_path: str | Path, *,
                     retrieval_date: str, filename: Optional[str] = None,
                     url: Optional[str] = None, license: str = "",
                     units: str = "mixed",
                     geography_level: str = "city", notes: str = "",
                     kind: str = "file", manual: bool = False,
                     metadata: Optional[Mapping[str, Any]] = None
                     ) -> Dict[str, Any]:
        """Copy a source once and record its checksum; refuse silent changes.

        `manual=True` marks a user-supplied drop (H27, `data/vault/inbox/`);
        `metadata` is stored as `manual_meta` so the unconfirmed licence/URL
        fields travel with the entry instead of being typed into code.
        """
        self.ensure()
        src = Path(source_path)
        if not src.is_file():
            raise VaultError(f"raw source not found: {src}")
        name = filename or src.name
        dest = self.raw_dir / source_id / str(retrieval_date) / name
        digest = _sha256(src)
        existing = self.source(source_id)
        if dest.exists():
            if _sha256(dest) != digest:
                raise ChecksumError(
                    f"{source_id}: raw snapshot differs from on-disk source")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            if _sha256(dest) != digest:
                raise ChecksumError(f"{source_id}: copy hash mismatch")

        entry = {
            "source_id": source_id,
            "kind": kind,
            "url": url,
            "retrieval_date": str(retrieval_date),
            "sha256": digest,
            "license": license or None,
            "units": units,
            "geography_level": geography_level,
            "notes": notes,
            "raw_path": dest.relative_to(self.root).as_posix(),
        }
        if manual:
            entry["manual"] = True
            entry["manual_meta"] = dict(metadata or {})
        meta = self.manifest()
        sources = list(meta.get("sources") or [])
        if existing is not None:
            if existing.get("sha256") != digest:
                raise ChecksumError(
                    f"{source_id}: source already registered with another hash")
            return existing
        sources.append(entry)
        meta["sources"] = sources
        meta["updated_at"] = utc_now()
        self._write_manifest(meta)
        return entry

    def verify_source(self, source_id: str) -> Dict[str, Any]:
        entry = self.source(source_id)
        if entry is None:
            raise KeyError(f"unknown source_id: {source_id}")
        path = self.root / entry["raw_path"]
        actual = _sha256(path) if path.is_file() else None
        return {"source_id": source_id, "ok": actual == entry["sha256"],
                "expected": entry["sha256"], "actual": actual,
                "path": str(path)}

    def verify_all(self) -> List[Dict[str, Any]]:
        return [self.verify_source(e["source_id"])
                for e in self.manifest().get("sources") or []]

    # --- observations ----------------------------------------------------
    def _read_file(self, path: Path) -> List[Observation]:
        if not path.is_file():
            return []
        rows = []
        for line in path.read_text().splitlines():
            if line.strip():
                rows.append(Observation.from_dict(json.loads(line)))
        return rows

    def _read_city(self, city_id: str) -> List[Observation]:
        return self._read_file(self.observation_path(city_id))

    def observations(self, city_id: Optional[str] = None) -> List[Observation]:
        if city_id is not None:
            return self._read_city(city_id)
        if not self.observations_dir.is_dir():
            return []
        rows: List[Observation] = []
        for path in sorted(self.observations_dir.glob("*.jsonl")):
            rows += self._read_file(path)
        return rows

    def append(self, obs: Observation) -> bool:
        """Append one observation. Returns False when it already exists."""
        self.ensure()
        existing = self._read_city(obs.city_id)
        by_id = {o.observation_id: o for o in existing}
        if obs.observation_id in by_id:
            # Deterministic id => same city/field/source/value/year/scope/truth.
            return False
        if obs.provenance.truth.value == "missing":
            raise VaultError("missing is an absence; do not store a row for it")
        if obs.supersedes:
            target = by_id.get(obs.supersedes)
            if target is None:
                raise AppendOnlyError(f"supersedes unknown id: {obs.supersedes}")
            if target.city_id != obs.city_id or target.field != obs.field:
                raise AppendOnlyError("supersedes must target the same city/field")
            if any(o.supersedes == obs.supersedes for o in existing):
                raise AppendOnlyError("observation already superseded")
        registry = field_registry.load_registry(self.registry_path)
        spec = field_registry.field_spec(registry, obs.field)
        unit = obs.unit or (spec or {}).get("unit", "")
        duplicate = any(o.field == obs.field and o.source_id == obs.source_id
                        and o.year == obs.year and o.value != obs.value
                        for o in existing)
        quality = check_quality(spec, obs.value, unit, obs.year,
                                obs.scope.value, obs.provenance, duplicate)
        record = replace(obs, unit=unit, quality=quality)
        path = self.observation_path(obs.city_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record.to_dict(), sort_keys=True) + "\n"
        fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
        try:
            os.write(fd, line.encode("utf-8"))
        finally:
            os.close(fd)
        return True

    def latest(self, city_id: str, field: str) -> Optional[Observation]:
        rows = [o for o in self._read_city(city_id) if o.field == field]
        if not rows:
            return None
        rows.sort(key=lambda o: (o.year if o.year is not None else -1,
                                 o.ingested_at))
        return rows[-1]

    def registry(self) -> Dict[str, Any]:
        return field_registry.load_registry(self.registry_path)


__all__ = ["VaultStore", "VAULT_VERSION", "SCHEMA_VERSION", "data_root"]
