"""Struct-of-arrays agent state for the human core (H09).

One NumPy array per field, no Python object per person. Arrays are the source of
truth; `traits` is a mapping of named trait arrays so typologies can swap the
sampler without touching plumbing. All ranges are checked by `validate()`.

The frozen `popula_dyn/` package is untouched; this module is new SIM code under
`ext/`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext.humans import welfare

DEFAULT_TRAITS: Tuple[str, ...] = (
    "risk_tolerance", "time_preference", "trust", "cooperativeness",
    "conformity", "effort", "fairness_sensitivity")

NEEDS: Tuple[str, ...] = ("subsistence", "security", "belonging", "esteem",
                          "autonomy")
BELIEFS: Tuple[str, ...] = ("trust_institutions", "efficacy", "optimism")
ROLE_SLOTS: Tuple[str, ...] = ("child", "student", "worker", "caregiver",
                               "elder", "unemployed", "entrepreneur", "civic")
MEMORY_LEN = 8

DEFAULT_CONFIG: Dict[str, Any] = {
    "n": 10_000,
    "max_age": 90,
    "households_per_1000": 250,
    "max_degree": 8,
}


class AgentStateError(ValueError):
    """Agent state failed a shape or range check."""


def _rng(rng: Optional[np.random.Generator], seed: Optional[int]) -> np.random.Generator:
    if rng is not None:
        return rng
    return np.random.default_rng(0 if seed is None else int(seed))


def _streams(rng: Optional[np.random.Generator], seed: Optional[int]
             ) -> Tuple[np.random.Generator, np.random.Generator, np.random.Generator]:
    """Independent streams so a typology cannot perturb the rest of the state."""
    if seed is None:
        seed = int(_rng(rng, None).integers(0, 2 ** 63 - 1))
    parts = np.random.SeedSequence(int(seed)).spawn(3)
    return tuple(np.random.default_rng(part) for part in parts)  # type: ignore[return-value]


def _roles_for(age: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    index = {name: i for i, name in enumerate(ROLE_SLOTS)}
    role = np.full(len(age), index["worker"], dtype=np.int16)
    role[age < 18] = index["student"]
    role[age < 6] = index["child"]
    role[age >= 60] = index["elder"]
    workers = role == index["worker"]
    draw = rng.random(len(age))
    role[workers & (draw < 0.05)] = index["unemployed"]
    role[workers & (draw >= 0.05) & (draw < 0.08)] = index["entrepreneur"]
    role[workers & (draw >= 0.08) & (draw < 0.23)] = index["caregiver"]
    return role


@dataclass
class AgentState:
    """Struct-of-arrays population state.

    `weight` carries fractional mass (expectation mode) or 1.0 (person mode);
    `population` is always the weighted sum of living agents.
    """

    traits: Dict[str, np.ndarray]
    age: np.ndarray
    sex: np.ndarray                 # 0 male, 1 female
    household_id: np.ndarray
    role: np.ndarray                # index into ROLE_SLOTS
    needs: np.ndarray               # (n, len(NEEDS)) in [0, 1]
    welfare: np.ndarray             # (n, len(welfare.DIMENSIONS)) in [0, 1]
    beliefs: np.ndarray             # (n, len(BELIEFS)) in [0, 1]
    memory: np.ndarray              # (n, MEMORY_LEN) short memory
    neighbors: np.ndarray           # (n, k) int, -1 pads
    tie_weight: np.ndarray          # (n, k) float
    alive: np.ndarray               # bool
    weight: np.ndarray              # float mass per agent
    config: Dict[str, Any] = field(default_factory=dict)

    # --- construction ----------------------------------------------------
    @classmethod
    def create(cls, n: int, *, rng: Optional[np.random.Generator] = None,
               seed: Optional[int] = None,
               traits: Sequence[str] = DEFAULT_TRAITS,
               typology: Any = None,
               config: Optional[Mapping[str, Any]] = None) -> "AgentState":
        cfg = {**DEFAULT_CONFIG, **dict(config or {})}
        n = int(n)
        if n <= 0:
            raise AgentStateError("agent count must be positive")
        trait_rng, body_rng, mix_rng = _streams(rng, seed)
        names = tuple(traits)
        if typology is not None:
            trait_values = typology.sample(n, trait_rng)
            missing = [name for name in names if name not in trait_values]
            if missing:
                raise AgentStateError(f"typology missing trait(s): {missing}")
            trait_arrays = {name: np.clip(np.asarray(trait_values[name], float), 0, 1)
                            for name in names}
        else:
            trait_arrays = {name: trait_rng.uniform(0.0, 1.0, n) for name in names}

        max_age = int(cfg["max_age"])
        age = body_rng.integers(0, max_age + 1, n).astype(np.int16)
        sex = body_rng.integers(0, 2, n).astype(np.int8)
        households = max(1, int(n * float(cfg["households_per_1000"]) / 1000.0))
        household_id = body_rng.integers(0, households, n).astype(np.int32)
        max_degree = int(cfg["max_degree"])
        state = cls(
            traits=trait_arrays,
            age=age,
            sex=sex,
            household_id=household_id,
            role=_roles_for(age, body_rng),
            needs=mix_rng.uniform(0.0, 1.0, (n, len(NEEDS))),
            welfare=welfare.as_matrix(welfare.init(n, mix_rng)),
            beliefs=mix_rng.uniform(0.0, 1.0, (n, len(BELIEFS))),
            memory=np.zeros((n, MEMORY_LEN)),
            neighbors=np.full((n, max_degree), -1, dtype=np.int32),
            tie_weight=np.zeros((n, max_degree)),
            alive=np.ones(n, dtype=bool),
            weight=np.ones(n),
            config={**cfg, "traits": list(names), "n": n,
                    "typology": getattr(typology, "name", None)},
        )
        state.validate()
        return state

    # --- properties ------------------------------------------------------
    @property
    def n(self) -> int:
        return int(self.age.shape[0])

    @property
    def population(self) -> float:
        return float(np.sum(self.weight[self.alive]))

    def trait_matrix(self) -> np.ndarray:
        names = list(self.config.get("traits") or self.traits)
        return np.column_stack([self.traits[name] for name in names])

    def welfare_dims(self) -> Dict[str, np.ndarray]:
        return welfare.from_matrix(self.welfare)

    # --- checks ----------------------------------------------------------
    def validate(self) -> "AgentState":
        n = self.n
        if len(self.age) != n or len(self.sex) != n:
            raise AgentStateError("field lengths disagree")
        for name, value in self.traits.items():
            array = np.asarray(value, dtype=float)
            if array.shape != (n,):
                raise AgentStateError(f"trait {name!r} has shape {array.shape}")
            if not np.isfinite(array).all() or array.min() < 0 or array.max() > 1:
                raise AgentStateError(f"trait {name!r} outside [0, 1]")
        if self.age.min() < 0 or self.age.max() > 130:
            raise AgentStateError("age outside [0, 130]")
        if not np.isin(self.sex, (0, 1)).all():
            raise AgentStateError("sex must be 0 or 1")
        if self.role.min() < -1 or self.role.max() >= len(ROLE_SLOTS):
            raise AgentStateError("role index out of range")
        for name, matrix, width in (("needs", self.needs, len(NEEDS)),
                                    ("welfare", self.welfare, len(welfare.DIMENSIONS)),
                                    ("beliefs", self.beliefs, len(BELIEFS)),
                                    ("memory", self.memory, MEMORY_LEN)):
            if matrix.ndim != 2 or matrix.shape != (n, width):
                raise AgentStateError(f"{name} has shape {matrix.shape}")
            if not np.isfinite(matrix).all():
                raise AgentStateError(f"{name} contains NaN/inf")
        if self.welfare.min() < 0 or self.welfare.max() > 1:
            raise AgentStateError("welfare outside [0, 1]")
        if self.neighbors.shape[0] != n or self.tie_weight.shape != self.neighbors.shape:
            raise AgentStateError("tie arrays have inconsistent shapes")
        if self.neighbors.min() < -1 or self.neighbors.max() >= n:
            raise AgentStateError("neighbor index out of range")
        if self.weight.min() < 0 or not np.isfinite(self.weight).all():
            raise AgentStateError("weight must be finite and non-negative")
        return self

    # --- growth ----------------------------------------------------------
    def grow(self, k: int, *, rng: Optional[np.random.Generator] = None,
             seed: Optional[int] = None, age: int = 0,
             trait_sampler: Any = None) -> "AgentState":
        """Return a new state with `k` newborn agents appended."""
        k = int(k)
        if k <= 0:
            return self
        rng = _rng(rng, seed)
        names = tuple(self.config.get("traits") or self.traits)
        newborn = AgentState.create(
            k, rng=rng, traits=names, typology=trait_sampler,
            config={**self.config, "n": k, "max_degree": self.neighbors.shape[1]})
        newborn.age[:] = int(age)
        newborn.role[:] = ROLE_SLOTS.index(
            "child" if age < 6 else "student" if age < 18 else "worker")
        households = max(1, int(self.household_id.max()) + 1) if self.n else 1
        newborn.household_id[:] = rng.integers(0, households, k)
        parts = (self, newborn)
        return AgentState.concat(parts, config=self.config)

    @classmethod
    def concat(cls, parts: Sequence["AgentState"], *,
               config: Optional[Mapping[str, Any]] = None) -> "AgentState":
        parts = [p for p in parts if p is not None and p.n > 0]
        if not parts:
            raise AgentStateError("nothing to concatenate")
        names = list(parts[0].traits)
        return cls(
            traits={name: np.concatenate([p.traits[name] for p in parts])
                    for name in names},
            age=np.concatenate([p.age for p in parts]),
            sex=np.concatenate([p.sex for p in parts]),
            household_id=np.concatenate([p.household_id for p in parts]),
            role=np.concatenate([p.role for p in parts]),
            needs=np.vstack([p.needs for p in parts]),
            welfare=np.vstack([p.welfare for p in parts]),
            beliefs=np.vstack([p.beliefs for p in parts]),
            memory=np.vstack([p.memory for p in parts]),
            neighbors=np.vstack([p.neighbors for p in parts]),
            tie_weight=np.vstack([p.tie_weight for p in parts]),
            alive=np.concatenate([p.alive for p in parts]),
            weight=np.concatenate([p.weight for p in parts]),
            config=dict(config or parts[0].config),
        ).validate()

    # --- selection -------------------------------------------------------
    def take(self, indices: Sequence[int], *, reset_ties: bool = True) -> "AgentState":
        """Subset rows; ties are dropped because neighbour ids would dangle."""
        idx = np.asarray(list(indices), dtype=int)
        if idx.size == 0:
            raise AgentStateError("cannot take an empty selection")
        names = list(self.traits)
        width = self.neighbors.shape[1]
        taken = AgentState(
            traits={name: self.traits[name][idx] for name in names},
            age=self.age[idx], sex=self.sex[idx],
            household_id=self.household_id[idx], role=self.role[idx],
            needs=self.needs[idx], welfare=self.welfare[idx],
            beliefs=self.beliefs[idx], memory=self.memory[idx],
            neighbors=(np.full((len(idx), width), -1, dtype=np.int32)
                       if reset_ties else self.neighbors[idx]),
            tie_weight=(np.zeros((len(idx), width))
                        if reset_ties else self.tie_weight[idx]),
            alive=self.alive[idx], weight=self.weight[idx],
            config={**self.config, "n": int(len(idx))},
        )
        return taken.validate()

    # --- reporting -------------------------------------------------------
    def summary(self) -> Dict[str, Any]:
        role_counts = {name: int(np.sum(self.role == i))
                       for i, name in enumerate(ROLE_SLOTS)}
        return {"n": self.n, "population": round(self.population, 6),
                "traits": list(self.config.get("traits") or self.traits),
                "age_mean": round(float(self.age.mean()), 4),
                "sex_female_share": round(float(self.sex.mean()), 4),
                "roles": role_counts,
                "welfare_dims": list(welfare.DIMENSIONS),
                "mean_degree": round(float((self.neighbors >= 0).sum(axis=1).mean()), 4),
                "weights": "fractional" if not np.allclose(self.weight, 1.0)
                           else "unit"}


__all__ = ["AgentState", "AgentStateError", "DEFAULT_TRAITS", "NEEDS", "BELIEFS",
           "ROLE_SLOTS", "MEMORY_LEN", "DEFAULT_CONFIG"]
