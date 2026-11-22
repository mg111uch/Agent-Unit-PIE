"""Hypothesis Lab (H07).

Each hypothesis records a statement, its linked edge/model, an optional
competing-group id, status, evidence ids and origin. Competing groups hold
rival explanations (for example the H03 fertility mechanisms A-D) so the
discovery loop can compare them instead of promoting one by default.

Statuses: `open`, `supported`, `refuted`, `inconclusive`. Status changes append
to the record history; hypotheses are never deleted.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .storage import discovery_dir, read_json, utc_now, write_json

VERSION = "hypothesis-lab/v1"
STATUSES = ("open", "supported", "refuted", "inconclusive")


class HypothesisError(ValueError):
    pass


class HypothesisNotFound(HypothesisError):
    pass


class GroupNotFound(HypothesisError):
    pass


class GroupExists(HypothesisError):
    pass


def _empty() -> Dict[str, Any]:
    return {"version": VERSION, "groups": {}, "hypotheses": {},
            "next_hypothesis": 1}


class HypothesisLab:
    def __init__(self, path: Optional[str | Path] = None, *,
                 root: Optional[str | Path] = None):
        self.path = (Path(path) if path is not None
                     else discovery_dir(root) / "hypotheses.json")
        self._payload = read_json(self.path, _empty())

    def save(self) -> Path:
        return write_json(self.path, self._payload)

    def to_dict(self) -> Dict[str, Any]:
        return copy.deepcopy(self._payload)

    # --- groups ----------------------------------------------------------
    def create_group(self, group_id: str, question: str, *,
                     description: str = "", origin: str = "manual") -> Dict[str, Any]:
        group_id = str(group_id).strip()
        if not group_id:
            raise HypothesisError("group id must be non-empty")
        if group_id in self._payload["groups"]:
            raise GroupExists(f"group already exists: {group_id}")
        record = {"id": group_id, "question": str(question or ""),
                  "description": str(description or ""), "origin": str(origin or "manual"),
                  "created_at": utc_now()}
        self._payload["groups"][group_id] = record
        self.save()
        return copy.deepcopy(record)

    def group(self, group_id: str) -> Optional[Dict[str, Any]]:
        record = self._payload["groups"].get(group_id)
        if record is None:
            return None
        out = copy.deepcopy(record)
        out["hypotheses"] = [h["id"] for h in self.records(group_id=group_id)]
        return out

    def groups(self) -> List[Dict[str, Any]]:
        return [self.group(g) for g in sorted(self._payload["groups"])]

    def create_competing_group(self, group_id: str, question: str,
                               statements: Iterable[str], *,
                               origin: str = "manual",
                               edge: Optional[str] = None,
                               model: Optional[str] = None) -> List[Dict[str, Any]]:
        """Convenience: one group plus one hypothesis per rival statement."""
        self.create_group(group_id, question, origin=origin)
        return [self.add(statement, group_id=group_id, origin=origin,
                         linked_edge=edge, linked_model=model)
                for statement in statements]

    # --- hypotheses ------------------------------------------------------
    def add(self, statement: str, *, hypothesis_id: Optional[str] = None,
            group_id: Optional[str] = None,
            linked_edge: Optional[str] = None,
            linked_model: Optional[str] = None,
            status: str = "open", evidence: Iterable[str] = (),
            origin: str = "manual") -> Dict[str, Any]:
        if not str(statement or "").strip():
            raise HypothesisError("hypothesis statement must be non-empty")
        if group_id is not None and group_id not in self._payload["groups"]:
            raise GroupNotFound(f"unknown group: {group_id}")
        if status not in STATUSES:
            raise HypothesisError(f"unknown status {status!r}; expected {STATUSES}")
        if hypothesis_id is None:
            number = int(self._payload.get("next_hypothesis", 1))
            hypothesis_id = f"hyp-{number:04d}"
            self._payload["next_hypothesis"] = number + 1
        elif hypothesis_id in self._payload["hypotheses"]:
            raise HypothesisError(f"hypothesis already exists: {hypothesis_id}")
        now = utc_now()
        record = {"id": hypothesis_id, "statement": str(statement).strip(),
                  "group_id": group_id, "linked_edge": linked_edge,
                  "linked_model": linked_model, "status": status,
                  "evidence": [str(e) for e in evidence], "origin": str(origin or "manual"),
                  "created_at": now, "updated_at": now, "history": []}
        self._payload["hypotheses"][hypothesis_id] = record
        self.save()
        return copy.deepcopy(record)

    def get(self, hypothesis_id: str) -> Optional[Dict[str, Any]]:
        record = self._payload["hypotheses"].get(hypothesis_id)
        return copy.deepcopy(record) if record else None

    def records(self, *, group_id: Optional[str] = None,
                status: Optional[str] = None) -> List[Dict[str, Any]]:
        out = []
        for record in self._payload["hypotheses"].values():
            if group_id is not None and record.get("group_id") != group_id:
                continue
            if status is not None and record.get("status") != status:
                continue
            out.append(copy.deepcopy(record))
        return sorted(out, key=lambda r: r["id"])

    def competing(self, group_id: str) -> List[Dict[str, Any]]:
        if group_id not in self._payload["groups"]:
            raise GroupNotFound(f"unknown group: {group_id}")
        return self.records(group_id=group_id)

    def set_status(self, hypothesis_id: str, status: str, *,
                   evidence: Iterable[str] = (), note: str = "",
                   origin: str = "evidence") -> Dict[str, Any]:
        if status not in STATUSES:
            raise HypothesisError(f"unknown status {status!r}; expected {STATUSES}")
        record = self._payload["hypotheses"].get(hypothesis_id)
        if record is None:
            raise HypothesisNotFound(f"unknown hypothesis: {hypothesis_id}")
        old = record["status"]
        new_evidence = [str(e) for e in evidence]
        for item in new_evidence:
            if item not in record["evidence"]:
                record["evidence"].append(item)
        record["status"] = status
        record["updated_at"] = utc_now()
        record["history"].append({"from": old, "to": status,
                                  "evidence": new_evidence,
                                  "note": str(note or ""),
                                  "origin": str(origin or "evidence"),
                                  "at": record["updated_at"]})
        self.save()
        return copy.deepcopy(record)

    def link(self, hypothesis_id: str, *, edge: Optional[str] = None,
             model: Optional[str] = None) -> Dict[str, Any]:
        record = self._payload["hypotheses"].get(hypothesis_id)
        if record is None:
            raise HypothesisNotFound(f"unknown hypothesis: {hypothesis_id}")
        if edge is not None:
            record["linked_edge"] = edge
        if model is not None:
            record["linked_model"] = model
        record["updated_at"] = utc_now()
        self.save()
        return copy.deepcopy(record)

    def counts(self) -> Dict[str, Any]:
        records = list(self._payload["hypotheses"].values())
        return {"groups": len(self._payload["groups"]),
                "hypotheses": len(records),
                "by_status": {s: sum(r["status"] == s for r in records)
                              for s in STATUSES}}


__all__ = ["VERSION", "STATUSES", "HypothesisError", "HypothesisNotFound",
           "GroupNotFound", "GroupExists", "HypothesisLab"]
