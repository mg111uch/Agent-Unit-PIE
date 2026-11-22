"""Shared JSON persistence for SMDE records (H07).

All discovery state lives under `$PIE_DATA_ROOT/discovery/` by default:
`graph.json`, `hypotheses.json` and `models.json`. Writes are atomic and
records are never removed; retiring a record sets a flag instead.
"""
from __future__ import annotations

import copy
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[3]
DIRNAME = "discovery"


def data_root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT", str(REPO_ROOT / "data")))


def discovery_dir(root: Optional[str | Path] = None) -> Path:
    return Path(root) if root is not None else data_root() / DIRNAME


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.is_file():
        return copy.deepcopy(default)
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def write_json(path: Path, payload: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


__all__ = ["REPO_ROOT", "DIRNAME", "data_root", "discovery_dir", "utc_now",
           "read_json", "write_json"]
