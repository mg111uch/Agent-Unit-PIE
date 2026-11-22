"""Loader and validator for the H09 evidence library.

The JSON file stores qualitative directions and citation metadata, never made-up
effect sizes. `prior_for()` returns the most conservative replication status
among matching entries, so a single disputed source cannot be presented as
strong evidence.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

DATA_PATH = Path(__file__).resolve().parent / "data" / "behaviour" / "evidence.json"
STATUSES = ("strong", "mixed", "disputed")
RANK = {"disputed": 0, "mixed": 1, "strong": 2}
REQUIRED = ("id", "claim", "informs", "effect", "prior", "replication_status",
            "sources", "caveats")


class EvidenceError(ValueError):
    pass


class EvidenceLibrary:
    def __init__(self, payload: Mapping[str, Any], *, path: Optional[Path] = None):
        self.payload = dict(payload)
        self.path = path
        self.entries: List[Dict[str, Any]] = list(self.payload.get("entries") or [])
        self.excluded: List[Dict[str, Any]] = list(self.payload.get("excluded") or [])
        self.parameters = list(self.payload.get("parameters") or [])
        self.validate()

    # --- loading ---------------------------------------------------------
    @classmethod
    def load(cls, path: Optional[str | Path] = None) -> "EvidenceLibrary":
        target = Path(path) if path is not None else DATA_PATH
        if not target.is_file():
            raise EvidenceError(f"evidence library not found: {target}")
        return cls(json.loads(target.read_text()), path=target)

    # --- validation ------------------------------------------------------
    def validate(self) -> "EvidenceLibrary":
        seen = set()
        for entry in self.entries:
            missing = [key for key in REQUIRED if key not in entry]
            if missing:
                raise EvidenceError(f"{entry.get('id', '?')} missing {missing}")
            if entry["id"] in seen:
                raise EvidenceError(f"duplicate evidence id: {entry['id']}")
            seen.add(entry["id"])
            if entry["replication_status"] not in STATUSES:
                raise EvidenceError(f"bad replication_status: {entry['id']}")
            unknown = [p for p in entry["informs"] if p not in self.parameters]
            if unknown:
                raise EvidenceError(f"{entry['id']} informs unknown parameter(s): {unknown}")
            if not entry["sources"]:
                raise EvidenceError(f"{entry['id']} has no sources")
            if not isinstance(entry["effect"], Mapping):
                raise EvidenceError(f"{entry['id']} effect must be an object")
        for entry in self.excluded:
            if not entry.get("reason"):
                raise EvidenceError(f"excluded {entry.get('id', '?')} needs a reason")
        if any(e["id"] in seen for e in self.excluded):
            raise EvidenceError("an entry cannot be both included and excluded")
        return self

    # --- queries ---------------------------------------------------------
    def by_status(self, status: str) -> List[Dict[str, Any]]:
        if status not in STATUSES:
            raise EvidenceError(f"unknown status {status!r}")
        return [e for e in self.entries if e["replication_status"] == status]

    def prior_for(self, parameter: str) -> Optional[Dict[str, Any]]:
        matches = [e for e in self.entries if parameter in e["informs"]]
        if not matches:
            return None
        weakest = min(matches, key=lambda e: RANK[e["replication_status"]])
        return {"parameter": parameter, "prior": "literature",
                "replication_status": weakest["replication_status"],
                "directions": sorted({e["effect"].get("direction")
                                      for e in matches if e["effect"].get("direction")}),
                "evidence_ids": [e["id"] for e in matches],
                "effect_size": None,
                "caveat": weakest["caveats"]}

    def citations(self) -> List[str]:
        out = []
        for entry in self.entries + self.excluded:
            out.extend(source["citation"] for source in entry["sources"])
        return sorted(set(out))

    def summary(self) -> Dict[str, Any]:
        return {"path": str(self.path) if self.path else None,
                "entries": len(self.entries),
                "by_status": {s: len(self.by_status(s)) for s in STATUSES},
                "excluded": len(self.excluded),
                "parameters": len(self.parameters),
                "citations": len(self.citations()),
                "effect_sizes": sum(1 for e in self.entries
                                    if e["effect"].get("standardized_size") is not None)}


def load(path: Optional[str | Path] = None) -> EvidenceLibrary:
    return EvidenceLibrary.load(path)


__all__ = ["EvidenceLibrary", "EvidenceError", "STATUSES", "RANK", "DATA_PATH",
           "load"]
