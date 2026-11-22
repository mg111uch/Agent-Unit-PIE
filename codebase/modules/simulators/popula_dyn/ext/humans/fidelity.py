"""Cohort-weighted fidelity for agent populations (H09).

A full population is expensive; what usually matters is the distribution over a
few strata. `FidelityModel` groups living agents into cohorts, keeps one
representative per cohort and carries the cohort mass as the representative's
weight. `variance_retained()` reports how much of a field's variance survives,
so the strata can be judged rather than assumed adequate.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext.humans.agents import AgentState

AGE_BANDS: Tuple[str, ...] = ("0-14", "15-29", "30-44", "45-59", "60-74", "75+")
DEFAULT_STRATA = ("age_band", "sex")


def age_band(age: Any) -> np.ndarray:
    age = np.asarray(age, dtype=float)
    edges = np.array([15, 30, 45, 60, 75])
    index = np.digitize(age, edges)
    return np.asarray([AGE_BANDS[i] for i in index])


def sex_label(sex: Any) -> np.ndarray:
    return np.asarray(["female" if int(s) == 1 else "male" for s in np.asarray(sex)])


def effective_sample_size(weights: Any) -> float:
    w = np.asarray(weights, dtype=float)
    denom = float(np.sum(w ** 2))
    return 0.0 if denom <= 0 else float(np.sum(w) ** 2 / denom)


class FidelityModel:
    def __init__(self, state: AgentState,
                 strata: Sequence[str] = DEFAULT_STRATA):
        self.state = state
        self.strata = tuple(strata)
        if "age_band" not in self.strata and "age" in self.strata:
            raise ValueError("use 'age_band' rather than raw age as a stratum")

    def _labels(self) -> np.ndarray:
        parts = []
        for name in self.strata:
            if name == "age_band":
                parts.append(age_band(self.state.age))
            elif name == "sex":
                parts.append(sex_label(self.state.sex))
            elif name == "role":
                from modules.simulators.popula_dyn.ext.humans.agents import ROLE_SLOTS
                parts.append(np.asarray([ROLE_SLOTS[i] if i >= 0 else "none"
                                         for i in self.state.role]))
            else:
                raise ValueError(f"unknown stratum {name!r}")
        return np.asarray(["|".join(row) for row in zip(*parts)])

    def cohorts(self) -> List[Dict[str, Any]]:
        labels = self._labels()
        alive = self.state.alive & (self.state.weight > 0)
        traits = self.state.trait_matrix()
        out: List[Dict[str, Any]] = []
        for key in sorted(set(labels[alive])):
            indices = np.flatnonzero(alive & (labels == key))
            mass = float(self.state.weight[indices].sum())
            centre = np.average(traits[indices], axis=0,
                                weights=self.state.weight[indices])
            distance = np.sum((traits[indices] - centre) ** 2, axis=1)
            representative = int(indices[int(np.argmin(distance))])
            out.append({"key": str(key), "size": int(len(indices)),
                        "mass": mass, "representative": representative,
                        "indices": indices})
        return out

    def representatives(self) -> AgentState:
        cohorts = self.cohorts()
        indices = [c["representative"] for c in cohorts]
        state = self.state.take(indices)
        state.weight = np.asarray([c["mass"] for c in cohorts], dtype=float)
        return state

    def summary(self) -> Dict[str, Any]:
        cohorts = self.cohorts()
        reps = self.representatives()
        return {"strata": list(self.strata), "cohorts": len(cohorts),
                "agents": self.state.n, "living": int(self.state.alive.sum()),
                "population": round(self.state.population, 6),
                "representative_population": round(reps.population, 6),
                "ess_full": round(effective_sample_size(
                    self.state.weight[self.state.alive]), 4),
                "ess_cohorts": round(effective_sample_size(reps.weight), 4),
                "compression": round(len(cohorts) / max(1, self.state.n), 6)}

    def variance_retained(self) -> Dict[str, float]:
        """Between-cohort share of each trait's variance."""
        reps = self.representatives()
        full = self.state.trait_matrix()
        weights = reps.weight
        centre = np.average(reps.trait_matrix(), axis=0, weights=weights)
        between = np.average((reps.trait_matrix() - centre) ** 2, axis=0,
                             weights=weights)
        total = full.var(axis=0)
        names = list(self.state.config.get("traits") or self.state.traits)
        return {name: round(float(b / t), 4) if t > 0 else 0.0
                for name, b, t in zip(names, between, total)}


__all__ = ["AGE_BANDS", "DEFAULT_STRATA", "age_band", "sex_label",
           "effective_sample_size", "FidelityModel"]
