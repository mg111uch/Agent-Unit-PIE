"""Trait typologies as swap-in samplers (H09).

A typology only samples trait vectors. `AgentState.create(..., typology=...)`
plugs one in without changing any other field, which is what the plumbing test
checks.

Zodiac is included as an explicitly **unvalidated** config table, not as a claim
that astrology predicts behaviour. The permutation test measures whether a
label explains behaviour variance beyond a shuffled null; a failed test is a
valid result and is logged honestly. Nothing else in the package imports the
zodiac table.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext.humans.agents import DEFAULT_TRAITS

REPO_ROOT = Path(__file__).resolve().parents[6]
DEFAULT_LOG = REPO_ROOT / "data" / "discovery" / "typology_tests.json"
ALPHA = 0.05

SIGNS: Tuple[str, ...] = (
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio",
    "sagittarius", "capricorn", "aquarius", "pisces")

# Illustrative offsets only. Tagged unvalidated; no effect size is claimed.
ZODIAC_TABLE: Dict[str, Dict[str, float]] = {
    "aries": {"risk_tolerance": 0.03, "effort": 0.02},
    "taurus": {"time_preference": 0.03, "conformity": 0.01},
    "gemini": {"conformity": -0.03, "trust": 0.01},
    "cancer": {"cooperativeness": 0.03, "trust": 0.01},
    "leo": {"fairness_sensitivity": 0.02, "risk_tolerance": 0.01},
    "virgo": {"effort": 0.03, "time_preference": 0.01},
    "libra": {"fairness_sensitivity": 0.03, "cooperativeness": 0.01},
    "scorpio": {"risk_tolerance": 0.02, "trust": -0.02},
    "sagittarius": {"risk_tolerance": 0.03, "effort": -0.01},
    "capricorn": {"time_preference": 0.03, "effort": 0.02},
    "aquarius": {"conformity": -0.03, "fairness_sensitivity": 0.02},
    "pisces": {"cooperativeness": 0.02, "trust": 0.01},
}

# Big Five -> behavioural traits: an illustrative loading matrix, not a
# validated psychometric mapping.
BIG_FIVE = ("openness", "conscientiousness", "extraversion", "agreeableness",
            "neuroticism")
BIG_FIVE_LOADINGS: Dict[str, Dict[str, float]] = {
    "risk_tolerance": {"openness": 0.7, "neuroticism": -0.2},
    "time_preference": {"conscientiousness": 0.8, "neuroticism": -0.3},
    "trust": {"agreeableness": 0.7, "neuroticism": -0.3},
    "cooperativeness": {"agreeableness": 0.9},
    "conformity": {"agreeableness": 0.4, "conscientiousness": 0.3},
    "effort": {"conscientiousness": 0.9},
    "fairness_sensitivity": {"agreeableness": 0.6, "openness": 0.2},
}


class TypologyError(ValueError):
    pass


class Typology:
    """Interface: `sample(n, rng) -> {trait_name: array}`."""

    name = "base"
    tag = "unvalidated"
    version = "v1"

    def sample(self, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
        raise NotImplementedError

    def sample_with_labels(self, n: int, rng: np.random.Generator
                           ) -> Tuple[Dict[str, np.ndarray], Optional[np.ndarray]]:
        return self.sample(n, rng), None

    def describe(self) -> Dict[str, Any]:
        return {"name": self.name, "tag": self.tag, "version": self.version}


def _clip01(x: Any) -> np.ndarray:
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


class NullTypology(Typology):
    """Independent draws around the population mean; the null model."""

    name = "null"
    tag = "null"

    def __init__(self, *, mean: float = 0.5, spread: float = 0.15,
                 traits: Sequence[str] = DEFAULT_TRAITS):
        self.mean = float(mean)
        self.spread = float(spread)
        self.traits = tuple(traits)

    def sample(self, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
        return {name: _clip01(rng.normal(self.mean, self.spread, int(n)))
                for name in self.traits}


class BigFiveTypology(Typology):
    """Five latent factors projected onto the behavioural traits."""

    name = "big_five"
    tag = "unvalidated_proxy"

    def __init__(self, *, traits: Sequence[str] = DEFAULT_TRAITS,
                 loadings: Optional[Mapping[str, Mapping[str, float]]] = None,
                 spread: float = 0.18):
        self.traits = tuple(traits)
        self.loadings = dict(loadings or BIG_FIVE_LOADINGS)
        self.spread = float(spread)

    def sample(self, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
        n = int(n)
        factors = rng.normal(0.0, 1.0, (n, len(BIG_FIVE)))
        out: Dict[str, np.ndarray] = {}
        for name in self.traits:
            row = self.loadings.get(name, {})
            score = sum(float(row.get(factor, 0.0)) * factors[:, i]
                        for i, factor in enumerate(BIG_FIVE))
            out[name] = _clip01(0.5 + self.spread * score)
        return out


class ZodiacTypology(Typology):
    """12 labels mapped to small trait offsets from a config table.

    `tag="unvalidated"`: the table is illustrative and must not be reported as
    evidence that birth month affects behaviour.
    """

    name = "zodiac"
    tag = "unvalidated"

    def __init__(self, *, table: Optional[Mapping[str, Mapping[str, float]]] = None,
                 signs: Sequence[str] = SIGNS, spread: float = 0.15,
                 traits: Sequence[str] = DEFAULT_TRAITS):
        self.table = dict(table or ZODIAC_TABLE)
        self.signs = tuple(signs)
        self.spread = float(spread)
        self.traits = tuple(traits)

    def sample_with_labels(self, n: int, rng: np.random.Generator):
        n = int(n)
        index = rng.integers(0, len(self.signs), n)
        labels = np.asarray([self.signs[i] for i in index])
        out: Dict[str, np.ndarray] = {}
        for name in self.traits:
            offsets = np.asarray([float(self.table.get(str(label), {}).get(name, 0.0))
                                  for label in labels])
            out[name] = _clip01(0.5 + offsets
                                + rng.normal(0.0, self.spread, n))
        return out, labels

    def sample(self, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
        return self.sample_with_labels(n, rng)[0]


class ClusterTypology(Typology):
    """Stub: clustering from observed data arrives with a later handout."""

    name = "cluster"
    tag = "stub"

    def sample(self, n: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
        raise NotImplementedError(
            "ClusterTypology is a stub; fit clusters from observed traits first")


def plumbing_test(factory: Callable[[Typology, int], Any], *,
                  n: int = 64, seed: int = 7) -> Dict[str, Any]:
    """Build a state with two typologies and diff every non-trait field."""
    a = factory(NullTypology(), seed)
    b = factory(ZodiacTypology(), seed)
    changed: List[str] = []
    if a.n != b.n:
        changed.append("n")
    for name in ("age", "sex", "household_id", "role", "needs", "welfare",
                 "beliefs", "memory", "neighbors", "tie_weight", "alive",
                 "weight"):
        if not np.array_equal(getattr(a, name), getattr(b, name)):
            changed.append(name)
    trait_diff = sorted(set(a.traits) | set(b.traits))
    traits_changed = any(not np.array_equal(a.traits[k], b.traits[k])
                         for k in trait_diff if k in a.traits and k in b.traits)
    return {"passed": not changed, "non_trait_fields_changed": changed,
            "traits_changed": bool(traits_changed), "n": int(n),
            "typologies": [a.config.get("typology"), b.config.get("typology")]}


def _eta_squared(labels: np.ndarray, behaviour: np.ndarray) -> float:
    values = np.asarray(behaviour, dtype=float)
    if values.ndim == 1:
        values = values.reshape(-1, 1)
    if values.shape[0] != len(labels):
        raise TypologyError("labels and behaviour must have the same length")
    total = float(np.sum((values - values.mean(axis=0)) ** 2))
    if total <= 0:
        return 0.0
    between = 0.0
    for label in np.unique(labels):
        mask = labels == label
        count = int(mask.sum())
        between += count * float(np.sum(
            (values[mask].mean(axis=0) - values.mean(axis=0)) ** 2))
    return between / total


def permutation_test(labels: Sequence[Any], behaviour: Any, *,
                     n_permutations: int = 1000, seed: int = 0,
                     alpha: float = ALPHA) -> Dict[str, Any]:
    """Does a typology explain behaviour variance beyond a shuffled null?"""
    labels = np.asarray([str(label) for label in labels])
    values = np.asarray(behaviour, dtype=float)
    if len(labels) != (values.shape[0] if values.ndim else len(values)):
        raise TypologyError("labels and behaviour length mismatch")
    if len(np.unique(labels)) < 2:
        raise TypologyError("a typology test needs at least two labels")
    rng = np.random.default_rng(int(seed))
    observed = _eta_squared(labels, values)
    null = np.empty(max(1, int(n_permutations)))
    for i in range(len(null)):
        null[i] = _eta_squared(rng.permutation(labels), values)
    p_value = (1.0 + float(np.sum(null >= observed))) / (len(null) + 1.0)
    supported = bool(p_value <= float(alpha))
    return {"status": "measured", "statistic": "eta_squared",
            "eta_squared": round(float(observed), 6),
            "null_mean": round(float(null.mean()), 6),
            "null_p95": round(float(np.quantile(null, 0.95)), 6),
            "p_value": round(p_value, 6), "alpha": float(alpha),
            "n": int(len(labels)), "n_permutations": int(len(null)),
            "decision": "supported" if supported else "not_supported",
            "explains_variance_beyond_null": supported,
            "tag": "unvalidated", "caveat": "association only; labels are not causal"}


def log_result(result: Mapping[str, Any], *, lab: Any = None,
               path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Send a typology result to the H07 lab when present, else a JSON log."""
    record = {"logged_at": datetime.now(timezone.utc).isoformat(),
              **dict(result)}
    if lab is not None:
        group_id = "typology"
        if lab.group(group_id) is None:
            lab.create_group(group_id, "Do trait typologies explain behaviour?",
                             origin="typology_test")
        statement = (f"Typology eta^2={record.get('eta_squared')} "
                     f"p={record.get('p_value')} -> {record.get('decision')}")
        hypothesis = lab.add(statement, group_id=group_id, origin="typology_test",
                             status=("supported"
                                     if record.get("decision") == "supported"
                                     else "inconclusive"),
                             evidence=[json.dumps(record, sort_keys=True)])
        return {"target": "hypothesis_lab", "hypothesis": hypothesis}
    target = Path(path) if path is not None else DEFAULT_LOG
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = []
    if target.is_file():
        try:
            payload = json.loads(target.read_text())
        except json.JSONDecodeError:
            payload = []
    payload.append(record)
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True))
    tmp.replace(target)
    return {"target": "json", "path": str(target), "count": len(payload)}


__all__ = ["Typology", "TypologyError", "NullTypology", "BigFiveTypology",
           "ZodiacTypology", "ClusterTypology", "plumbing_test",
           "permutation_test", "log_result", "SIGNS", "ZODIAC_TABLE",
           "BIG_FIVE", "BIG_FIVE_LOADINGS", "ALPHA", "DEFAULT_LOG"]
