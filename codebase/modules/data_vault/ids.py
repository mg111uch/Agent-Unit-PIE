"""Vault geography ids: ``city_id`` <-> FireFlow and ``country:ISO3`` (H19).

Read-only resolver. ``data/vault/id_map.json`` holds only entries verified
from repo code or fetched data; anything absent is ``unmapped`` — never guessed.

FireFlow stores ``region`` as free text, so a mapping only fixes the
canonical spelling this repo sends. It is not evidence that FireFlow holds a
row for that region, and it never turns FireFlow values into anchors.

Country entries come from WDI ``Metadata_Country``: name, region, income and a
data-derived ``historical_boundaries`` flag. Aggregate codes such as ``WLD`` are
not countries and stay ``unmapped``.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

from .store import data_root

MAP_FILE = "id_map.json"
UNMAPPED = "unmapped"
_VERSION = "id-map-v2"
_cache: Dict[str, Any] = {}


def map_path(root: Optional[str | Path] = None) -> Path:
    return Path(root or data_root()) / "vault" / MAP_FILE


def load(root: Optional[str | Path] = None) -> Dict[str, Any]:
    """Return the parsed map; empty structure when the file is absent."""
    path = map_path(root)
    if not path.exists():
        return {"version": _VERSION, "cities": {}}
    stamp = f"{path}:{path.stat().st_mtime_ns}"
    if _cache.get("stamp") != stamp:
        data = json.loads(path.read_text())
        _cache.clear()
        _cache.update({"stamp": stamp, "data": data})
    return _cache["data"]


def _norm(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").lower()).strip("_")


def to_fireflow(city_id: str, root: Optional[str | Path] = None) -> Dict[str, Any]:
    """Vault id -> FireFlow keys. Unknown ids return status ``unmapped``."""
    entry = (load(root).get("cities") or {}).get(city_id)
    if not entry:
        return {"city_id": city_id, "status": UNMAPPED}
    return {"city_id": city_id, "status": "mapped",
            "ff_region": entry.get("ff_region", ""),
            "ff_scope": entry.get("ff_scope", ""),
            "verified_from": entry.get("verified_from", "")}


def from_fireflow(region: str, root: Optional[str | Path] = None) -> str:
    """FireFlow region text -> vault ``city_id``; unknown text is ``unmapped``."""
    key = _norm(region)
    if not key:
        return UNMAPPED
    for city_id, entry in (load(root).get("cities") or {}).items():
        names = [city_id, entry.get("ff_region", "")] + list(entry.get("aliases") or [])
        if key in {_norm(n) for n in names}:
            return city_id
    return UNMAPPED


def city_ids(root: Optional[str | Path] = None) -> list:
    """Mapped vault ids, sorted (deterministic)."""
    return sorted((load(root).get("cities") or {}))


def country_id(code: str) -> str:
    """Canonical H19 id: `country:<ISO3>` (ISO3 upper-cased)."""
    return f"country:{str(code or '').strip().upper()}"


def to_country(code: str, root: Optional[str | Path] = None) -> Dict[str, Any]:
    """ISO3 -> country entry. Unknown or aggregate codes return `unmapped`."""
    key = str(code or "").strip().upper()
    entry = (load(root).get("countries") or {}).get(key)
    if not entry:
        return {"country_id": country_id(key), "status": UNMAPPED}
    return {"country_id": country_id(key), "status": "mapped",
            "name": entry.get("name", ""), "region": entry.get("region", ""),
            "income": entry.get("income", ""),
            "boundary_type": entry.get("boundary_type", ""),
            "historical_boundaries": bool(entry.get("historical_boundaries")),
            "verified_from": entry.get("verified_from", "")}


def from_country(text: str, root: Optional[str | Path] = None) -> str:
    """ISO3 or country name -> `country:<ISO3>`; unknown text is `unmapped`."""
    key = _norm(text)
    if not key:
        return UNMAPPED
    for code, entry in (load(root).get("countries") or {}).items():
        names = [code, entry.get("name", "")] + list(entry.get("aliases") or [])
        if key in {_norm(n) for n in names}:
            return country_id(code)
    return UNMAPPED


def country_ids(root: Optional[str | Path] = None) -> list:
    return sorted((load(root).get("countries") or {}))


def main() -> None:  # pragma: no cover - tiny CLI for manual checks
    import sys

    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if not arg:
        print(json.dumps({"cities": city_ids()}, indent=1))
    elif arg.startswith("ff:"):
        print(json.dumps({"city_id": from_fireflow(arg[3:])}))
    else:
        print(json.dumps(to_fireflow(arg)))


if __name__ == "__main__":  # pragma: no cover
    main()
