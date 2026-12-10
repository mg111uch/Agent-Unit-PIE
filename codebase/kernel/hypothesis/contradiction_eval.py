"""Adversarial eval of the symbolic contradiction gate (KRN-03).

Measures false-negative / false-positive rates against a small labeled corpus.
Embeddings are a sidecar *candidate-retrieval* diagnostic only — they never
change a verdict. The decider stays the symbolic gate (`_is_opposite` + token
similarity), matching the project's "embeddings retrieve, never decide" rule.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# (claim A, claim B, should the gate flag opposition?)
CORPUS: List[Tuple[str, str, bool]] = [
    ("Objective moral values exist", "Objective moral values do not exist", True),
    ("Population is growing", "Population is not growing", True),
    ("Factories require reliable power", "Factories do not require reliable power", True),
    ("Moral objectivism holds", "Moral objectivism is false", True),
    ("Objective moral values exist", "Moral objectivism is false", True),
    ("Factory requires a reliable power supply",
     "A dependable electricity grid is unnecessary for factories", True),
    ("The policy raised city employment", "City employment fell under the policy", True),
    ("Factory requires electricity", "Factory requires water", False),
    ("Policy improved population", "Policy improved employment", False),
    ("Road serves the industrial cluster", "Road serves the residential ward", False),
]


def flag(a: str, b: str) -> Tuple[bool, float]:
    """Symbolic gate verdict + similarity. No embedding in the decision path."""
    from kernel.hypothesis.contradiction_gate import _is_opposite, _jaccard
    return _is_opposite(a, b) and _jaccard(a, b) > 0.6, _jaccard(a, b)


def candidate_score(a: str, b: str) -> float | None:
    """Sidecar cosine in [0,1]; None when the local MiniLM cache is absent."""
    from kernel.hypothesis.contradiction_gate import _cosine, _embed
    ea, eb = _embed(a), _embed(b)
    if ea is None or eb is None:
        return None
    return round((_cosine(ea, eb) + 1) / 2, 3)


def measure() -> Dict[str, Any]:
    tp = fp = tn = fn = 0
    misses: List[Dict[str, Any]] = []
    false_alarms: List[Dict[str, Any]] = []
    for a, b, expected in CORPUS:
        flagged, sim = flag(a, b)
        if expected and flagged:
            tp += 1
        elif expected:
            fn += 1
            misses.append({"a": a, "b": b, "similarity": round(sim, 3),
                           "candidate_cosine": candidate_score(a, b)})
        elif flagged:
            fp += 1
            false_alarms.append({"a": a, "b": b, "similarity": round(sim, 3)})
        else:
            tn += 1
    positives, negatives = tp + fn, tn + fp
    return {
        "corpus": len(CORPUS), "positives": positives, "negatives": negatives,
        "tp": tp, "fn": fn, "tn": tn, "fp": fp,
        "fn_rate": round(fn / positives, 3) if positives else 0.0,
        "fp_rate": round(fp / negatives, 3) if negatives else 0.0,
        "misses": misses, "false_alarms": false_alarms,
        "sidecar_available": any(m["candidate_cosine"] is not None
                                 for m in misses),
        "note": "embeddings retrieve candidates only; they never gate a claim",
    }
