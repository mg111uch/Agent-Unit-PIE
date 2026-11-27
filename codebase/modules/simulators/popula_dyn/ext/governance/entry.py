"""Entry-criteria check for agents and governance (H29, task 6).

The three criteria come from `instruction.md` §7. This module only reads
numbers from the gate run, the G5 backcast and a governor comparison; it never
tunes a model to make a criterion pass. A failed criterion stays failed and is
recorded with the observed number and its source.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

VERSION = "h29-v1"
REQUIRED_GATES = 6


def _load(path: str | Path) -> Dict[str, Any]:
    p = Path(path)
    return json.loads(p.read_text()) if p.is_file() else {}


def check(gates: Optional[Mapping[str, Any]] = None,
          g5: Optional[Mapping[str, Any]] = None,
          governor_doc: Optional[Mapping[str, Any]] = None,
          *, root: Optional[str | Path] = None) -> Dict[str, Any]:
    base = Path(root) if root is not None else Path("data")
    gates = dict(gates or _load(base / "reports" / "gates.json"))
    g5 = dict(g5 or {})
    governor_doc = dict(governor_doc or _load(
        base / "reports" / "h25_shocks.json").get("governors") or {})

    rows = gates.get("rows") or []
    passed = [r["name"] for r in rows if r.get("status") == "pass"]
    unavailable = [r["name"] for r in rows
                   if r.get("status") == "unavailable"
                   and (r.get("detail") or "unavailable-with-reason")]
    counted = len(passed) + len(unavailable)
    gate_ok = bool(counted >= REQUIRED_GATES)
    gates_row = {
        "id": "gate_count", "criterion": "at least 6 gates pass or are "
        "unavailable with a reason", "pass": gate_ok,
        "observed": {"stamp": (gates.get("stamp") or {}).get("gates_passed"),
                     "passed": passed, "unavailable_with_reason": unavailable,
                     "count": counted, "required": REQUIRED_GATES},
        "source": "data/reports/gates.json",
    }

    g5_gate = next((r for r in rows if r.get("name") == "G5"), {})
    model = dict(g5_gate.get("model") or {})
    engine = (g5.get("engine_mape")
              if g5.get("engine_mape") is not None
              else model.get("engine_mape_weighted"))
    trend = (g5.get("baseline_mape")
             if g5.get("baseline_mape") is not None
             else model.get("baseline_mape_weighted"))
    g5_ok = bool(engine is not None and trend is not None and engine <= trend)
    g5_row = {
        "id": "g5_vs_trend", "criterion": "G5 matches or beats the H12 trend "
        "baseline on engine backcast error", "pass": g5_ok,
        "observed": {"engine_mape_weighted": engine,
                     "baseline_mape_weighted": trend,
                     "calibrated_engine_mape": g5.get("calibrated_mape"),
                     "n": g5.get("n")},
        "source": "G5 model row / H29 calibrated backcast",
    }

    govs = dict(governor_doc.get("governors") or {})
    null = None
    for row in govs.values():
        if row.get("friction_null_holdout"):
            null = row["friction_null_holdout"].get("dual")
            break
    if null is None:
        null = (governor_doc.get("friction_null_holdout") or {}).get("dual")
    deltas = {name: (dict(row.get("holdout") or {}).get("dual"), null)
              for name, row in govs.items()}
    winners = [name for name, (dual, base) in deltas.items()
               if dual is not None and base is not None and dual > base]
    gov_ok = bool(winners)
    governor_row = {
        "id": "governor_dual", "criterion": "at least one governor beats "
        "null_with_friction on the dual target under shocks", "pass": gov_ok,
        "observed": {"friction_null_holdout_dual": null,
                     "holdout_duals": {k: v[0] for k, v in deltas.items()},
                     "winners": winners,
                     "regime": governor_doc.get("regime", "recession"),
                     "base": governor_doc.get("base")},
        "source": "governor comparison under shocks",
    }

    criteria = [gates_row, g5_row, governor_row]
    overall = all(row["pass"] for row in criteria)
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "criteria": criteria,
        "pass_count": sum(1 for r in criteria if r["pass"]),
        "total": len(criteria),
        "start_allowed": overall,
        "recommendation": ("agents and governance may start" if overall else
                           "do not start gated modules; fix or document the "
                           "failed criteria first"),
    }


__all__ = ["REQUIRED_GATES", "VERSION", "check"]
