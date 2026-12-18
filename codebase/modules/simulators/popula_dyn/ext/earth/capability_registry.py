"""Registry construction and provenance/licence validation (H44, H49).

Separated from the numeric module so `capability_index.py` stays under the
project's file-size limit and the registry rules can be reviewed on their own.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    AMBIGUOUS, GUARDRAILS, INDICATORS, LICENCE_FIELDS, PILLARS,
    class_spec, licence, licence_block, validate_class_propagation)

REQUIRED_AVAILABLE = ("source_id", "manifest_id", "sha256", "retrieved_at", "license", "unit")


def _fetch_log() -> Dict[str, Any]:
    path = Path(os.environ.get("PIE_DATA_ROOT", "data")) / "vault" / "fetch_log.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {"entries": []}


def _retrieved(source_id: str, log: Dict[str, Any]) -> Optional[str]:
    for e in log.get("entries", []):
        if e.get("source_id") == source_id and e.get("retrieved_at"):
            return str(e["retrieved_at"])[:10]
    return None


def _meta(conn: sqlite3.Connection, indicator: str) -> Dict[str, Any]:
    row = conn.execute(
        "SELECT source_id, sha256, unit FROM country_year WHERE indicator=? "
        "AND value IS NOT NULL LIMIT 1", (indicator,)).fetchone()
    span = conn.execute(
        "SELECT MIN(year) a, MAX(year) b, COUNT(DISTINCT code) n, "
        "COUNT(*) obs FROM country_year "
        "WHERE indicator=? AND value IS NOT NULL", (indicator,)).fetchone()
    years = [span["a"], span["b"]] if span and span["a"] else [None, None]
    entities = span["n"] if span else 0
    obs = span["obs"] if span else 0
    width = (years[1] - years[0] + 1) if years[0] and years[1] else 0
    density = round(obs / (entities * width), 3) if entities and width else 0.0
    return {"source_id": row["source_id"] if row else None,
            "sha256": row["sha256"] if row else None,
            "unit": (row["unit"] if row else "") or INDICATORS[indicator]["unit"],
            "years": years, "entities": entities, "observations": obs,
            "density": density}


def _class(meta: Dict[str, Any], indicator: str) -> Dict[str, Any]:
    spec = class_spec(indicator)
    from modules.simulators.popula_dyn.ext.earth.capability_spec import proxy_quality
    pq = proxy_quality(indicator)
    return {"class": spec["class"], "ceiling": spec.get("ceiling"),
            "floor": spec.get("floor"), "direction": spec.get("direction", "ambiguous"),
            "class_note": spec.get("note"), "ambiguous": indicator in AMBIGUOUS,
            "proxy_quality": pq["quality"], "proxy_note": pq["note"],
            "density": meta.get("density"), "observations": meta.get("observations", 0)}


def _missing(iid: str, spec: Dict[str, Any], role: str = "") -> Dict[str, Any]:
    row = {"id": iid, "pillar": spec.get("pillar"), "concept": iid.replace("_", " "),
           "unit": spec["unit"], "status": "UNAVAILABLE",
           "source_id": None, "manifest_id": None, "sha256": None,
           "retrieved_at": None, "license": None, "licence": None,
           "coverage": {"years": [None, None], "entities": 0},
           **_class({"density": 0.0, "observations": 0}, iid),
           "method_proposal": f"Fetch {iid} from an approved source."}
    if role:
        row["role"] = role
    return row


def build_registry(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    log = _fetch_log()
    rows: List[Dict[str, Any]] = []
    for pid, pillar in PILLARS.items():
        if not pillar["indicators"]:
            rows.append({"id": f"{pid}.concept", "pillar": pid, "concept": pillar["label"],
                         "unit": "", "status": "UNAVAILABLE", "source_id": None,
                         "manifest_id": None, "sha256": None, "retrieved_at": None,
                         "license": None, "licence": None,
                         "coverage": {"years": [None, None], "entities": 0},
                         "class": None, "ceiling": None, "floor": None,
                         "direction": None, "class_note": "concept, no indicator", "proxy_quality": "weak",
                          "proxy_note": "concept only, no indicator held",
                         "ambiguous": False, "density": 0.0, "observations": 0,
                         "method_proposal": pillar.get("method", "")})
            continue
        for iid in pillar["indicators"]:
            spec = INDICATORS[iid]
            if spec["status"] == "AVAILABLE":
                meta = _meta(conn, iid)
                if not meta["entities"]:
                    rows.append(_missing(iid, spec))
                    continue
                retrieved = _retrieved(meta["source_id"], log)
                rows.append({"id": iid, "pillar": pid, "concept": iid.replace("_", " "),
                             "unit": spec["unit"], "status": "AVAILABLE",
                             "source_id": meta["source_id"], "manifest_id": meta["source_id"],
                             "sha256": meta["sha256"], "retrieved_at": retrieved,
                             "license": licence(meta["source_id"]),
                             "licence": licence_block(meta["source_id"], retrieved),
                             "coverage": {"years": meta["years"], "entities": meta["entities"]},
                             **_class(meta, iid)})
                continue
            inputs = spec.get("inputs") or []
            meta = _meta(conn, inputs[0]) if inputs else {"years": [None, None], "entities": 0}
            if not meta.get("entities"):
                rows.append(_missing(iid, spec))
                continue
            source_id = meta.get("source_id")
            retrieved = _retrieved(source_id, log) if source_id else None
            rows.append({"id": iid, "pillar": pid, "concept": iid.replace("_", " "),
                         "unit": spec["unit"], "status": "DERIVED",
                         "source_id": None, "manifest_id": None, "sha256": None,
                         "retrieved_at": None, "license": licence(source_id),
                         "licence": licence_block(source_id, retrieved), "inputs": inputs,
                         "derivation": " / ".join(inputs),
                         "coverage": {"years": meta["years"], "entities": meta["entities"]},
                         **_class(meta, iid)})
    # Guardrail indicators are documented but never enter a pillar or the composite.
    for g in GUARDRAILS:
        iid = g["indicator"]
        meta = _meta(conn, iid)
        if not meta["entities"]:
            rows.append(_missing(iid, INDICATORS[iid], role="guardrail"))
            continue
        retrieved = _retrieved(meta["source_id"], log)
        rows.append({"id": iid, "pillar": None, "concept": iid.replace("_", " "),
                     "unit": INDICATORS[iid]["unit"], "status": "AVAILABLE",
                     "role": "guardrail", "source_id": meta["source_id"],
                     "manifest_id": meta["source_id"], "sha256": meta["sha256"],
                     "retrieved_at": retrieved, "license": licence(meta["source_id"]),
                     "licence": licence_block(meta["source_id"], retrieved),
                     "coverage": {"years": meta["years"], "entities": meta["entities"]},
                     **_class(meta, iid)})
    return rows


def class_rows(conn: sqlite3.Connection,
               registry: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """N1: one class row for every indicator, including derivation helpers."""
    by_id = {r["id"]: r for r in registry}
    out = []
    for iid, spec in INDICATORS.items():
        if iid in by_id:
            row = by_id[iid]
            out.append({"id": iid, "pillar": row.get("pillar"),
                        "unit": row.get("unit"), "class": row.get("class"),
                        "floor": row.get("floor"), "ceiling": row.get("ceiling"),
                        "direction": row.get("direction"), "density": row.get("density"),
                        "observations": row.get("observations", 0),
                        "ambiguous": row.get("ambiguous", False),
                        "proxy_quality": row.get("proxy_quality"),
                        "proxy_note": row.get("proxy_note"),
                        "class_note": row.get("class_note")})
            continue
        meta = _meta(conn, iid)
        out.append({"id": iid, "pillar": spec.get("pillar"), "unit": spec["unit"],
                    **_class(meta, iid), "class_note": class_spec(iid).get("note")})
    out.sort(key=lambda r: (r["class"] or "", r["id"]))
    return out


def validate_registry(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """E2 + J2: provenance and a complete licence block for every stored row.
    H67: class-propagation violations fail validation (CI gate)."""
    problems: List[str] = list(validate_class_propagation())
    for r in rows:
        if r.get("proxy_quality") not in ("strong", "moderate", "weak"):
            problems.append(f"{r['id']}: proxy_quality missing/invalid (H64)")
        if r["status"] in ("AVAILABLE", "DERIVED"):
            if r["status"] == "AVAILABLE":
                for key in REQUIRED_AVAILABLE:
                    if not r.get(key):
                        problems.append(f"{r['id']}: missing {key}")
            elif not r.get("inputs"):
                problems.append(f"{r['id']}: DERIVED without inputs")
            block = r.get("licence") or {}
            for key in LICENCE_FIELDS:
                if not block.get(key):
                    problems.append(f"{r['id']}: licence missing {key}")
        elif r["status"] == "UNAVAILABLE" and r["id"].endswith(".concept"):
            if not r.get("method_proposal"):
                problems.append(f"{r['id']}: UNAVAILABLE without method proposal")
    return {"ok": not problems, "checked": len(rows), "problems": problems}


__all__ = ["REQUIRED_AVAILABLE", "build_registry", "class_rows", "validate_registry"]
