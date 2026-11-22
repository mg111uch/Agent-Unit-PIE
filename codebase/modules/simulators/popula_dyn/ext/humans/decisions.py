"""Vectorized bounded-rationality decision rules (H09).

Each rule is a logistic propensity built from named traits plus an optional
context array, with Gumbel noise scaled by `1 - rationality`. Rules are
illustrative hypotheses, not calibrated estimates; coefficients live in
`LOADINGS` so they can be replaced without editing logic.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

DECISIONS = ("work", "save", "invest", "move", "cooperate", "trade", "reproduce")

INTERCEPTS = {"work": 0.4, "save": -0.3, "invest": -0.6, "move": -1.0,
              "cooperate": -0.1, "trade": -0.2, "reproduce": -0.8}

LOADINGS: Dict[str, Dict[str, float]] = {
    "work": {"effort": 1.2, "conformity": 0.3, "time_preference": 0.2},
    "save": {"time_preference": 0.9, "effort": 0.2, "risk_tolerance": -0.3},
    "invest": {"risk_tolerance": 0.8, "time_preference": 0.6, "trust": 0.4},
    "move": {"risk_tolerance": 0.7, "effort": 0.4, "trust": -0.2},
    "cooperate": {"cooperativeness": 1.1, "trust": 0.5,
                  "fairness_sensitivity": 0.4, "conformity": 0.2},
    "trade": {"trust": 0.7, "risk_tolerance": 0.4, "cooperativeness": 0.3},
    "reproduce": {"time_preference": -0.4, "cooperativeness": 0.4,
                  "trust": 0.3},
}

CONTEXT_KEYS = {"work": "employment", "move": "safety", "reproduce": "security",
                "invest": "capital", "trade": "market_access"}


def _logistic(x: Any) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(np.asarray(x, dtype=float), -60.0, 60.0)))


def bounded_rationality(rationality: float) -> float:
    """Clamp rationality to `[0, 1]`; 1 is fully consistent, 0 is noisy."""
    return float(np.clip(float(rationality), 0.0, 1.0))


def propensities(state: Any, context: Optional[Mapping[str, Any]] = None, *,
                 rationality: float = 0.9, temperature: float = 0.6,
                 rng: Optional[np.random.Generator] = None,
                 seed: Optional[int] = None) -> Dict[str, np.ndarray]:
    """Per-agent propensity in `[0, 1]` for every decision."""
    rng = rng or np.random.default_rng(0 if seed is None else int(seed))
    context = dict(context or {})
    noise_scale = max(0.0, float(temperature)) * (1.0 - bounded_rationality(rationality))
    n = state.n
    out: Dict[str, np.ndarray] = {}
    for decision in DECISIONS:
        score = np.full(n, float(INTERCEPTS[decision]))
        for trait, weight in LOADINGS[decision].items():
            if trait not in state.traits:
                raise KeyError(f"decision {decision!r} needs trait {trait!r}")
            score = score + float(weight) * np.asarray(state.traits[trait], float)
        key = CONTEXT_KEYS.get(decision)
        if key and key in context:
            score = score + 0.8 * np.asarray(context[key], dtype=float)
        if noise_scale > 0:
            score = score + rng.gumbel(0.0, noise_scale, n)
        out[decision] = _logistic(score)
    return out


def choose(propensities_: Mapping[str, Any],
           rng: Optional[np.random.Generator] = None,
           seed: Optional[int] = None) -> Dict[str, np.ndarray]:
    """Draw boolean actions from propensities (deterministic given a seed)."""
    rng = rng or np.random.default_rng(0 if seed is None else int(seed))
    return {name: rng.random(np.asarray(values).shape) < np.asarray(values, float)
            for name, values in propensities_.items()}


def expected_counts(state: Any, context: Optional[Mapping[str, Any]] = None,
                    **kwargs: Any) -> Dict[str, float]:
    props = propensities(state, context, **kwargs)
    return {name: round(float(np.mean(values) * state.n), 4)
            for name, values in props.items()}


def explain() -> Dict[str, Any]:
    return {"decisions": list(DECISIONS), "intercepts": dict(INTERCEPTS),
            "loadings": {k: dict(v) for k, v in LOADINGS.items()},
            "context_keys": dict(CONTEXT_KEYS),
            "note": "hypothesis coefficients, not fitted effects"}


__all__ = ["DECISIONS", "INTERCEPTS", "LOADINGS", "CONTEXT_KEYS",
           "bounded_rationality", "propensities", "choose", "expected_counts",
           "explain"]
