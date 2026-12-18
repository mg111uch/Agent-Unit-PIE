"""Data-use ledger: a slice cannot both set a parameter and score a gate (H21).

A *slice* is one variable of one fetched source over one year range (and, when a
gate uses a country split, over that set of countries). The ledger lists every
slice the project uses, names its use, and fails when a slice used for sourcing
(`sourcing`: it set a parameter range) is also used by a gate (`gate`).

    doc = build(gate_rows)
    overlaps = check(doc)          # [] means clean
    write(doc, "data/reports/data_use_ledger.json")

Sources of truth: `params/registry.json` provenance for sourcing slices (one row
per sourced parameter), and each gate row's `slices` entries for gate use. A gate
that does not declare its slices is a ledger error, so a new comparison cannot
enter without being recorded.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from modules.simulators.popula_dyn.ext import registry

VERSION = "h21-v1"
RULE = ("a data slice used to set a parameter range may never be used in a "
        "gate; gates use disjoint years or a different variable")
LEDGER_PATH = Path("data") / "reports" / "data_use_ledger.json"


def _overlap(a: Sequence[int], b: Sequence[int]) -> bool:
    return not (int(a[1]) < int(b[0]) or int(b[1]) < int(a[0]))


def _key(slice_row: Mapping[str, Any]) -> str:
    years = slice_row.get("years") or [None, None]
    return (f"{slice_row.get('source_id')}:{slice_row.get('variable')}:"
            f"{years[0]}-{years[1]}")


def sourcing_slices(path: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for name, entry in sorted(registry.parameters(path).items()):
        if entry.get("source") in (None, "unsourced"):
            continue
        prov = dict(entry.get("provenance") or {})
        window = prov.get("window")
        if not window:
            continue
        rows.append({"source_id": entry["source"], "variable": prov.get("variable"),
                     "years": [int(window[0]), int(window[1])],
                     "countries": prov.get("countries", "all"),
                     "use": "sourcing",
                     "parameter": name,
                     "source_range": entry.get("source_range"),
                     "quantiles": prov.get("quantiles")})
    return rows


def gate_slices(rows: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for row in rows:
        declared = row.get("slices")
        for item in declared or []:
            out.append({"source_id": item.get("source_id"),
                        "variable": item.get("variable"),
                        "years": [int((item.get("years") or [0, 0])[0]),
                                  int((item.get("years") or [0, 0])[1])],
                        "countries": item.get("countries", "all"),
                        "use": "gate", "gate": row.get("name"),
                        "split": row.get("split")})
    return out


def calibration_slices() -> List[Dict[str, Any]]:
    """Targets H26 fits on free windows (never a gate and never a prior)."""
    from modules.simulators.popula_dyn.ext.calibration import targets
    return [{"source_id": row["source_id"], "variable": row["variable"],
             "years": [int(row["years"][0]), int(row["years"][1])],
             "countries": "all", "use": "calibration",
             "target": row["target"],
             "free_because": row.get("free_because")}
            for row in (list(targets.SLICES)
                        + list(getattr(targets, "CORE_V2_SLICES", ())))]


def build(rows: Iterable[Mapping[str, Any]],
          path: Optional[str | Path] = None) -> Dict[str, Any]:
    rows = list(rows)
    slices = sourcing_slices(path) + calibration_slices() + gate_slices(rows)
    missing = [r["name"] for r in rows
               if r.get("status") != "unavailable" and not r.get("slices")]
    doc = {"version": VERSION, "rule": RULE, "slices": slices,
           "gates": [{"name": r.get("name"), "status": r.get("status"),
                      "split": r.get("split")} for r in rows],
           "undeclared_gates": missing,
           "generated_from": ["params/registry.json provenance",
                              "ext/calibration/targets.py SLICES",
                              "gate rows' slices"]}
    doc["overlaps"] = overlaps(slices)
    doc["clean"] = not doc["overlaps"] and not missing
    return doc


def _split_disjoint(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """Fold-split slices (split:train vs split:test) never overlap: the
    country sets are disjoint even when years/variables coincide (H79)."""
    ca, cb = str(a.get("countries") or ""), str(b.get("countries") or "")
    return (ca.startswith("split:") and cb.startswith("split:")
            and ca != cb)


def overlaps(slices: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """A non-gate slice and a gate slice on the same variable, overlapping years.

    Two non-gate uses of the same slice are also an overlap: re-using a
    sourcing slice as a calibration target would score the prior against
    itself.
    """
    slices = list(slices)
    setting = [s for s in slices if s["use"] != "gate"]
    gates = [s for s in slices if s["use"] == "gate"]
    out: List[Dict[str, Any]] = []
    for s in setting:
        for g in gates:
            if s["source_id"] != g["source_id"]:
                continue
            if s["variable"] != g["variable"]:
                continue
            if not _overlap(s["years"], g["years"]):
                continue
            if _split_disjoint(s, g):
                continue
            out.append({"parameter": s.get("parameter"),
                        "target": s.get("target"), "use": s["use"],
                        "gate": g["gate"],
                        "source_id": s["source_id"],
                        "variable": s["variable"],
                        "sourcing_years": s["years"], "gate_years": g["years"],
                        "reason": RULE})
    for i, a in enumerate(setting):
        for b in setting[i + 1:]:
            if a["source_id"] != b["source_id"]:
                continue
            if a["variable"] != b["variable"]:
                continue
            if not _overlap(a["years"], b["years"]):
                continue
            if _split_disjoint(a, b):
                continue
            out.append({"parameter": a.get("parameter"),
                        "target": b.get("target"), "use": a["use"],
                        "gate": None, "source_id": a["source_id"],
                        "variable": a["variable"],
                        "sourcing_years": a["years"],
                        "gate_years": b["years"],
                        "reason": "two non-gate uses of the same slice"})
    return out


def check(doc: Mapping[str, Any]) -> List[str]:
    problems: List[str] = []
    for row in doc.get("overlaps") or []:
        owner = row.get("parameter") or row.get("target") or "?"
        if row.get("gate"):
            problems.append(
                f"{owner} set from {row['source_id']}:{row['variable']} "
                f"{row['sourcing_years']} but {row['gate']} uses "
                f"{row['gate_years']}")
        else:
            problems.append(
                f"{owner} and another non-gate use share "
                f"{row['source_id']}:{row['variable']} "
                f"{row['sourcing_years']} vs {row['gate_years']}")
    for name in doc.get("undeclared_gates") or []:
        problems.append(f"gate {name} declares no slices in the ledger")
    return problems


def write(doc: Mapping[str, Any],
          path: str | Path = LEDGER_PATH) -> Dict[str, Any]:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, indent=1) + "\n")
    problems = check(doc)
    return {"path": str(target), "slices": len(doc.get("slices") or []),
            "overlaps": len(doc.get("overlaps") or []),
            "clean": not problems, "problems": problems}


def load(path: str | Path = LEDGER_PATH) -> Dict[str, Any]:
    target = Path(path)
    return json.loads(target.read_text()) if target.is_file() else {}


def render(doc: Mapping[str, Any]) -> str:
    lines = [f"DATA-USE LEDGER ({doc.get('version')}) — "
             f"{len(doc.get('slices') or [])} slices, "
             f"{len(doc.get('overlaps') or [])} overlap(s)", f"rule: {RULE}", ""]
    by_use: Dict[str, int] = {}
    for row in doc.get("slices") or []:
        by_use[row["use"]] = by_use.get(row["use"], 0) + 1
    lines.append("uses: " + ", ".join(f"{k}={v}" for k, v in sorted(by_use.items())))
    for row in doc.get("overlaps") or []:
        lines.append(f"  OVERLAP {row['parameter']} <-> {row['gate']} on "
                     f"{row['source_id']}:{row['variable']} "
                     f"{row['sourcing_years']} vs {row['gate_years']}")
    for row in doc.get("undeclared_gates") or []:
        lines.append(f"  UNDECLARED gate {row}")
    return "\n".join(lines)


def summary(doc: Mapping[str, Any]) -> Dict[str, Any]:
    rows = doc.get("slices") or []
    sourcing = [s for s in rows if s["use"] == "sourcing"]
    gates = [s for s in rows if s["use"] == "gate"]
    calibration = [s for s in rows if s["use"] == "calibration"]
    return {"version": doc.get("version"), "clean": doc.get("clean"),
            "sourcing_slices": len(sourcing), "gate_slices": len(gates),
            "calibration_slices": len(calibration),
            "sourcing_sources": sorted({s["source_id"] for s in sourcing}),
            "gate_sources": sorted({s["source_id"] for s in gates}),
            "calibration_sources": sorted({s["source_id"]
                                           for s in calibration}),
            "overlaps": len(doc.get("overlaps") or [])}


__all__ = ["LEDGER_PATH", "RULE", "VERSION", "build", "calibration_slices",
           "check", "gate_slices",
           "load", "overlaps", "render", "sourcing_slices", "summary", "write"]
