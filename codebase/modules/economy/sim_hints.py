"""SIM binder/gap hints for the opportunity engine (H16 task 5).

Hints are **hypothesis priors with evidence count 0**. They never lift an
opportunity: `scoring.score_with_evidence` caps the verdict at `WATCH` when
`evidence_count == 0`, and the returned record marks `hint_effect=prior_only`.

Pure functions only: no opportunity or ledger write, no scoring change.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from modules.economy import scoring

MAX_VERDICT = "WATCH"
LABEL = "HYPOTHESIS"


def _last_binder(result: Mapping[str, Any]) -> str:
    names = result.get("binder_names") or []
    seq = result.get("binder_sequence")
    try:
        last = int(seq[0][-1])
    except (TypeError, ValueError, IndexError):
        return ""
    if not names:
        return str(last)
    return str(names[last if 0 <= last < len(names) else -1])


def hints_from_result(result: Mapping[str, Any], *,
                      city_id: str = "") -> List[Dict[str, Any]]:
    """Binder and structural-gap hints; every hint has evidence count 0."""
    hints: List[Dict[str, Any]] = []
    binder = _last_binder(result)
    if binder:
        hints.append({"kind": "binder", "value": binder, "city_id": city_id,
                      "evidence_count": 0, "label": LABEL})
    for gap in result.get("structural_gaps") or []:
        hints.append({"kind": "gap", "value": str(gap), "city_id": city_id,
                      "evidence_count": 0, "label": LABEL})
    return hints


def evidence_for(hints: Optional[List[Mapping[str, Any]]] = None) -> Dict[str, Any]:
    """Weakest evidence block: no counts, old, one source."""
    return scoring.evidence_block(confidence=0.2, evidence_age_days=3650,
                                  evidence_count=0, source_diversity=1)


def score_with_hints(opp: Any, unit: Any = None,
                     hints: Optional[List[Mapping[str, Any]]] = None) -> Dict[str, Any]:
    """Score normally, then let zero-evidence hints cap the verdict at WATCH."""
    out = scoring.score_with_evidence(opp, unit, evidence=evidence_for(hints))
    if out["verdict"] == "PASS":
        out["verdict"] = MAX_VERDICT
    out["sim_hints"] = [dict(h) for h in (hints or [])]
    out["hint_effect"] = "prior_only"
    out["label"] = LABEL
    return out


__all__ = ["MAX_VERDICT", "LABEL", "hints_from_result", "evidence_for",
           "score_with_hints"]
