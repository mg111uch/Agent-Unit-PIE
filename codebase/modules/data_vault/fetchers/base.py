"""Shared fetch plumbing for H05 city data (network or offline).

Each source module declares a `SourceSpec`; this module downloads it, snapshots
the bytes into the vault manifest with a sha256, and records every attempt in
`data/vault/fetch_log.json`. A blocked or unparsable source is logged and its
fields stay `missing` — nothing is typed from memory.

`offline=True` never touches the network: it verifies the manifest snapshot and
returns its path so parsers can be re-run from the checked-in raw copy.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from modules.data_vault.store import VaultStore

TIMEOUT = 120
USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/156.0 Safari/537.36")


class FetchError(RuntimeError):
    """Every transport failed; the source is blocked, not silently skipped."""


@dataclass(frozen=True)
class SourceSpec:
    source_id: str
    url: str
    format: str
    license: str
    notes: str = ""
    units: str = "mixed"
    geography_level: str = "city"
    filename: Optional[str] = None
    validator: Optional[Callable[[Path], None]] = None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _log_path(store: VaultStore) -> Path:
    return store.root / "fetch_log.json"


def read_fetch_log(store: VaultStore) -> Dict[str, Any]:
    path = _log_path(store)
    if not path.is_file():
        return {"updated_at": None, "entries": [], "conflicts": []}
    data = json.loads(path.read_text())
    data.setdefault("entries", [])
    data.setdefault("conflicts", [])
    return data


def _write_log(store: VaultStore, payload: Dict[str, Any]) -> None:
    payload["updated_at"] = utc_now()
    path = _log_path(store)
    tmp = path.with_suffix(".json.tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


def log_fetch(store: VaultStore, entry: Dict[str, Any]) -> None:
    """Append one attempt, collapsing exact repeats into an attempt count."""
    payload = read_fetch_log(store)
    entries = payload["entries"]
    for old in entries:
        same = (old.get("source_id") == entry.get("source_id")
                and old.get("url") == entry.get("url")
                and old.get("status") == entry.get("status")
                and old.get("sha256") == entry.get("sha256"))
        if same:
            old["attempts"] = int(old.get("attempts", 1)) + 1
            old["last_checked"] = entry.get("last_checked") or entry.get("retrieved_at")
            _write_log(store, payload)
            return
    entry.setdefault("attempts", 1)
    entry.setdefault("first_seen", entry.get("retrieved_at"))
    entry.setdefault("last_checked", entry.get("retrieved_at"))
    entries.append(entry)
    _write_log(store, payload)


def log_conflict(store: VaultStore, conflict: Dict[str, Any]) -> None:
    payload = read_fetch_log(store)
    key = (conflict.get("city_id"), conflict.get("field"), conflict.get("note"))
    for old in payload["conflicts"]:
        if (old.get("city_id"), old.get("field"), old.get("note")) == key:
            return
    payload["conflicts"].append(conflict)
    _write_log(store, payload)


def _url_name(spec: SourceSpec) -> str:
    name = Path(urllib.parse.urlparse(spec.url).path).name
    return spec.filename or name or f"{spec.source_id}.bin"


def _urllib(url: str, dest: Path) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        dest.write_bytes(resp.read())
        return int(getattr(resp, "status", 200) or 200)


def _wget(url: str, dest: Path) -> int:
    cmd = ["wget", "-q", "--timeout=60", "--tries=2", "-O", str(dest), url]
    return subprocess.run(cmd, capture_output=True, timeout=TIMEOUT * 2).returncode


def _curl(url: str, dest: Path) -> int:
    cmd = ["curl", "-sSL", "--http1.1", "--retry", "2", "-m", str(TIMEOUT),
           "-A", USER_AGENT, "-o", str(dest), url]
    return subprocess.run(cmd, capture_output=True, timeout=TIMEOUT * 2).returncode


def _download(spec: SourceSpec, dest: Path) -> Dict[str, Any]:
    """Try curl, then wget, then urllib; return transport metadata."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    for name, fn in (("curl", _curl), ("wget", _wget), ("urllib", _urllib)):
        if name == "wget" and not shutil.which("wget"):
            continue
        if name == "curl" and not shutil.which("curl"):
            continue
        try:
            status = fn(spec.url, dest)
            if status in (0, 200) and dest.is_file() and dest.stat().st_size > 0:
                return {"transport": name, "http_status": 200 if status == 0
                        else status, "bytes": dest.stat().st_size}
            errors.append(f"{name}: exit/status {status}")
        except (OSError, urllib.error.URLError, subprocess.SubprocessError) as exc:
            errors.append(f"{name}: {exc}")
        if dest.exists() and dest.stat().st_size == 0:
            dest.unlink()
    raise FetchError("; ".join(errors) or "no downloader available")


def fetch(spec: SourceSpec, store: VaultStore, staging: str | Path, *,
          offline: bool = False, retrieval_date: Optional[str] = None) -> Dict[str, Any]:
    """Fetch (or verify offline) one source; returns path + manifest metadata."""
    date = retrieval_date or utc_now()[:10]
    if offline:
        entry = store.source(spec.source_id)
        if entry is None:
            result = {"source_id": spec.source_id, "url": spec.url,
                      "status": "missing", "error": "not in manifest",
                      "retrieved_at": None, "path": None, "sha256": None,
                      "license": spec.license}
        else:
            check = store.verify_source(spec.source_id)
            result = {"source_id": spec.source_id, "url": spec.url,
                      "status": "ok" if check["ok"] else "checksum_mismatch",
                      "path": check["path"], "sha256": check["actual"],
                      "retrieved_at": entry.get("retrieval_date"),
                      "checksum_ok": check["ok"], "license": spec.license}
        log_fetch(store, {**result, "last_checked": utc_now(),
                          "format": spec.format, "offline": True})
        return result

    dest = Path(staging) / spec.source_id / _url_name(spec)
    try:
        meta = _download(spec, dest)
    except FetchError as exc:
        result = {"source_id": spec.source_id, "url": spec.url,
                  "status": "blocked", "error": str(exc),
                  "retrieved_at": utc_now(), "path": None, "sha256": None,
                  "license": spec.license}
        log_fetch(store, {**result, "format": spec.format})
        return result

    if spec.validator is not None:
        try:
            spec.validator(dest)
        except Exception as exc:
            result = {"source_id": spec.source_id, "url": spec.url,
                      "status": "blocked", "error": f"content check: {exc}",
                      "retrieved_at": utc_now(), "path": None,
                      "sha256": None, "license": spec.license}
            log_fetch(store, {**result, **meta, "format": spec.format})
            return result

    digest = sha256_file(dest)
    existing = store.source(spec.source_id)
    if existing is not None and existing.get("sha256") != digest:
        # Keep the registered snapshot: observations must match the manifest.
        result = {"source_id": spec.source_id, "url": spec.url,
                  "status": "changed", "path": str(store.root / existing["raw_path"]),
                  "sha256": existing["sha256"], "observed_sha256": digest,
                  "retrieved_at": existing.get("retrieval_date"),
                  "error": "new bytes differ; manifest snapshot kept",
                  "license": spec.license}
        log_fetch(store, {**result, **meta, "format": spec.format,
                          "last_checked": utc_now()})
        return result

    entry = existing or store.register_raw(
        spec.source_id, dest, retrieval_date=date, url=spec.url,
        license=spec.license, units=spec.units,
        geography_level=spec.geography_level,
        notes=spec.notes, kind="dataset")
    result = {"source_id": spec.source_id, "url": spec.url, "status": "ok",
              "path": str(store.root / entry["raw_path"]),
              "sha256": entry["sha256"], "http_status": meta["http_status"],
              "bytes": meta["bytes"], "transport": meta["transport"],
              "retrieved_at": entry.get("retrieval_date"),
              "license": spec.license}
    log_fetch(store, {**result, "format": spec.format,
                      "last_checked": utc_now()})
    return result


__all__ = ["SourceSpec", "FetchError", "fetch", "read_fetch_log",
           "log_fetch", "log_conflict", "sha256_file", "utc_now"]
