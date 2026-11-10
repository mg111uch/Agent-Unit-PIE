"""Run registry (H01): every run records its config, seed and code state.

    run = start_run(config, seed=7)
    ... compute ...
    finish_run(run, {"welfare": 1.23})
    rec = load_run(run.run_id)          # reproducible re-load, read-only

Layout under `$PIE_DATA_ROOT/runs/<run_id>/` (default `data/runs/`):

    config.json   the exact config mapping passed in
    run.json      id, seed, timestamps, git commit + dirty, data manifest
                  version (null until the vault exists), package versions
    seed.txt      the raw seed
    outputs.json  written by finish_run

The API is deliberately small and stdlib-only. `start_run` never overwrites an
existing directory; `finish_run` is idempotent (it records the first finish).
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Union

#: Packages whose versions are cheap to record and relevant to runs. Missing
#: packages are omitted, never faked.
PACKAGE_ALLOWLIST = ("numpy", "pandas", "scipy", "networkx", "pyyaml",
                     "fastapi", "pydantic", "simpy", "mesa")

_ROOTS = Path(__file__).resolve().parents  # common, modules, codebase, <repo>
REPO_ROOT = _ROOTS[3]


def data_root() -> Path:
    """`$PIE_DATA_ROOT` when set, else `<repo>/data` (see codebase/paths.py)."""
    return Path(os.environ.get("PIE_DATA_ROOT", str(REPO_ROOT / "data")))


def runs_home() -> Path:
    return data_root() / "runs"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _git(*args: str) -> Optional[str]:
    try:
        res = subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout.strip() if res.returncode == 0 else None


def git_state() -> Dict[str, Any]:
    """Commit hash, dirty flag and branch; env overrides for non-git copies."""
    commit = os.environ.get("PIE_GIT_COMMIT") or _git("rev-parse", "HEAD")
    branch = os.environ.get("PIE_GIT_BRANCH") or _git("branch", "--show-current")
    dirty_env = os.environ.get("PIE_GIT_DIRTY")
    if dirty_env is not None:
        dirty: Optional[bool] = dirty_env.strip().lower() in {"1", "true", "yes"}
    else:
        porcelain = _git("status", "--porcelain", "--untracked-files=no")
        dirty = None if porcelain is None else bool(porcelain)
    return {"commit": commit or None, "dirty": dirty,
            "branch": branch or None}


def package_versions() -> Dict[str, str]:
    """Python version plus allowlisted distribution versions that are present."""
    out = {"python": platform.python_version()}
    for name in PACKAGE_ALLOWLIST:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            continue
    return out


def data_manifest_version() -> Optional[str]:
    """Vault manifest version, or `None` until the data vault exists (H02)."""
    for rel in ("data_vault/manifest.json", "vault/manifest.json"):
        path = data_root() / rel
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text())
        except (OSError, ValueError):
            return None
        version = payload.get("version") if isinstance(payload, dict) else None
        return str(version) if version is not None else None
    return None


def _write_json(path: Path, payload: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True,
                              default=_json_default) + "\n")
    tmp.replace(path)


def _json_default(obj: Any) -> Any:
    for attr in ("tolist", "item"):
        fn = getattr(obj, attr, None)
        if callable(fn):
            return fn()
    if isinstance(obj, (set, frozenset)):
        return sorted(obj, key=str)
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, bytes):
        return obj.decode("utf-8", "replace")
    return repr(obj)


def new_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:6]}"


@dataclass
class Run:
    """Handle returned by `start_run`; pass it to `finish_run`."""

    run_id: str
    directory: Path
    metadata: Dict[str, Any]

    @property
    def config(self) -> Dict[str, Any]:
        return json.loads((self.directory / "config.json").read_text())

    @property
    def seed(self) -> Any:
        return json.loads((self.directory / "seed.txt").read_text())

    @property
    def finished(self) -> bool:
        return self.metadata.get("status") == "finished"


def start_run(config: Mapping[str, Any], seed: Any, *,
              run_id: Optional[str] = None, note: str = "") -> Run:
    """Create a fresh run folder and write config, seed and environment."""
    rid = run_id or new_run_id()
    folder = runs_home() / rid
    if folder.exists():
        raise FileExistsError(f"run already exists: {folder}")
    folder.mkdir(parents=True, exist_ok=False)

    stamp = utc_now()
    meta = {
        "run_id": rid,
        "status": "running",
        "started_at": stamp,
        "finished_at": None,
        "seed": seed,
        "git": git_state(),
        "data_manifest_version": data_manifest_version(),
        "packages": package_versions(),
        "platform": {"system": platform.system(), "release": platform.release(),
                     "machine": platform.machine(), "python": sys.version},
        "note": note,
    }
    _write_json(folder / "config.json", dict(config or {}))
    _write_json(folder / "run.json", meta)
    (folder / "seed.txt").write_text(json.dumps(seed, default=_json_default) + "\n")
    return Run(rid, folder, meta)


def finish_run(target: Union[Run, str], outputs: Any = None, *,
               outputs_dir: Optional[str] = None,
               status: str = "finished") -> Dict[str, Any]:
    """Write `outputs.json` and mark the run finished (first finish wins)."""
    run = target if isinstance(target, Run) else load_run(target)
    meta = dict(run.metadata)
    if meta.get("status") == "finished":
        return meta
    _write_json(run.directory / "outputs.json",
                {"outputs": outputs, "outputs_dir": outputs_dir})
    meta.update(status=status, finished_at=utc_now())
    _write_json(run.directory / "run.json", meta)
    run.metadata = meta
    return meta


def load_run(run_id: str) -> Run:
    """Reproducibly re-load a stored run from disk (no live state needed)."""
    folder = runs_home() / str(run_id)
    meta_path = folder / "run.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"unknown run: {run_id} ({folder})")
    return Run(str(run_id), folder, json.loads(meta_path.read_text()))


def load_outputs(run_id: str) -> Any:
    """The stored outputs, or `None` when the run never finished."""
    path = runs_home() / str(run_id) / "outputs.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text()).get("outputs")


def list_runs(limit: int = 0) -> list:
    """Run ids, newest first (by folder name); 0 means all."""
    home = runs_home()
    if not home.is_dir():
        return []
    ids = sorted((p.name for p in home.iterdir() if p.is_dir()), reverse=True)
    return ids[:limit] if limit else ids


def config_fingerprint(config: Mapping[str, Any]) -> str:
    """Stable hash of a config mapping, for comparing runs."""
    blob = json.dumps(dict(config or {}), sort_keys=True, default=_json_default)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


__all__ = [
    "Run", "start_run", "finish_run", "load_run", "load_outputs", "list_runs",
    "config_fingerprint", "data_manifest_version", "git_state",
    "package_versions", "runs_home", "data_root", "new_run_id",
]
