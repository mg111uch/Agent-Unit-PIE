"""Governor interface and the H15 governor set.

`observe` applies information delay and measurement noise; `act` returns a list
of proposal envelopes from `actions.py`. Governors never write to economy or
FireFlow. `NullGovernor` is the no-governance control and must reproduce the
H14 baseline exactly.
"""
from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import aggregate, packs, transformation
from modules.simulators.popula_dyn.ext.governance import actions
from modules.simulators.popula_dyn.ext.governance import config as gov_config

OBSERVATION_FIELDS = ("year", "output", "multiple", "population",
                      "unemployment_rate", "welfare", "inequality",
                      "fiscal_capacity", "legitimacy", "implementation_gap",
                      "institutional_capacity", "binder")


@dataclass
class Observation:
    year: int = 0
    output: float = 0.0
    multiple: float = 1.0
    population: float = 0.0
    unemployment_rate: float = 0.0
    welfare: Dict[str, float] = field(default_factory=dict)
    inequality: float = 0.0
    fiscal_capacity: float = 0.0
    legitimacy: float = 0.5
    implementation_gap: float = 0.0
    institutional_capacity: float = 0.5
    binder: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class Governor:
    name = "base"

    def __init__(self, *, delay: int = 0, noise: float = 0.0,
                 seed: int = 0) -> None:
        self.delay = max(0, int(delay))
        self.noise = max(0.0, float(noise))
        self.rng = np.random.default_rng(seed)
        self._history: List[Dict[str, Any]] = []
        self.active = True

    def observe(self, state: Mapping[str, Any]) -> Observation:
        self._history.append(dict(state))
        idx = max(0, len(self._history) - 1 - self.delay)
        delayed = copy.deepcopy(self._history[idx])
        if self.noise:
            for key in ("output", "multiple", "population",
                        "unemployment_rate", "fiscal_capacity",
                        "legitimacy", "inequality"):
                if isinstance(delayed.get(key), (int, float)):
                    delayed[key] = max(0.0, float(delayed[key]) * (
                        1.0 + self.noise * float(self.rng.standard_normal())))
        return Observation(**{k: delayed.get(k, getattr(Observation(), k))
                              for k in OBSERVATION_FIELDS})

    def act(self, obs: Observation, rng: np.random.Generator) -> list:
        raise NotImplementedError


class NullGovernor(Governor):
    """No actions and no coordination overlay: the H14 baseline control."""
    name = "null"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.active = False

    def act(self, obs: Observation, rng: np.random.Generator) -> list:
        return []


class RuleGovernor(Governor):
    """Planner / market / mixed allocation tables from config."""

    def __init__(self, archetype: str = "mixed", *,
                 table: Optional[Mapping[str, Any]] = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.table = dict(table) if table else gov_config.archetype(archetype)
        self.name = f"rule_{self.table.get('name', archetype)}"

    def act(self, obs: Observation, rng: np.random.Generator) -> list:
        allocation = self.table["allocation"]
        policy = actions.allocation_policy(
            allocation, finance_share=obs.fiscal_capacity,
            adoption_pace=self.table.get("adoption_pace", "balanced"))
        policy.update({"tax_rate": self.table.get("tax_rate", 0.2),
                       "fee_rate": self.table.get("fee_rate", 0.1),
                       "migration_rule": self.table.get("migration_rule",
                                                         "managed"),
                       "transfers": self.table.get("transfers", 0.1)})
        budget = obs.fiscal_capacity * max(obs.output, 1.0) * 100.0
        return [actions.make_action(
            objective="raise dual-target welfare under a governance archetype",
            action="set_budget",
            budget_paise=budget,
            risk=self.table.get("risk", "medium"),
            expected_outcome={"policy": policy,
                              "metric": "dual_pass_100x",
                              "archetype": self.table.get("name", "mixed")},
            required_capabilities=["budget_execution"])]


class OptimizerGovernor(Governor):
    """One-step receding-horizon planner.

    `search="archetypes"` (H15) scores the archetype tables. `search="continuous"`
    samples continuous allocation shares and scores each candidate on the
    transformation engine at a short horizon. The search space is reported with
    every action; it is not tuned on held-out variants.

    Candidates are evaluated with an internal model whose substitution
    elasticity is distorted by `mismatch` on the archetype path.
    """

    BOUNDS = {
        "investment_share": (0.10, 0.45),
        "retraining_share": (0.20, 0.80),
        "finance_share": (0.30, 0.80),
        "legacy_upkeep_share": (0.0, 1.0),
        "upgrade_share": (0.0, 1.0),
        "new_futuristic_share": (0.0, 1.0),
    }

    def __init__(self, candidates: Optional[Sequence[str]] = None, *,
                 mismatch: float = 0.15, horizon: int = 50,
                 search: str = "archetypes", n_samples: int = 48,
                 **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.candidates = list(candidates or gov_config.ARCHETYPES)
        self.mismatch = float(mismatch)
        self.horizon = int(horizon)
        self.search = str(search)
        if self.search not in ("archetypes", "continuous"):
            raise ValueError("search must be 'archetypes' or 'continuous'")
        self.n_samples = max(1, int(n_samples))
        self.name = "optimizer"

    def search_space(self) -> Dict[str, Any]:
        return {"mode": self.search, "bounds": dict(self.BOUNDS),
                "n_samples": self.n_samples,
                "note": "continuous share search; actual allocation is normalised"}

    def _predict(self, table: Mapping[str, Any]) -> float:
        cfg = packs.build("urban")[0]
        cfg["horizon_years"] = self.horizon
        params = dict(cfg["params"])
        sigma = float(params.get("substitution_sigma", 0.1))
        params["substitution_sigma"] = float(np.clip(
            sigma * (1.0 - self.mismatch), 0.0, 1.0))
        model = aggregate.AggregateModel(cfg, params)
        result = model.run()
        return float(result["final_multiple"][0])

    def _predict_policy(self, policy: Mapping[str, Any]) -> float:
        cfg = packs.build("urban")[0]
        cfg["horizon_years"] = int(min(self.horizon, 20))
        cfg["record_every_years"] = 1
        result = transformation.TransformationModel(cfg, policy=policy).run()
        return float(result["final_multiple"][0])

    def _sample_policy(self, rng: np.random.Generator) -> Dict[str, Any]:
        b = self.BOUNDS
        shares = rng.dirichlet(np.ones(3))
        policy = {
            "investment_share": float(rng.uniform(*b["investment_share"])),
            "retraining_share": float(rng.uniform(*b["retraining_share"])),
            "finance_share": float(rng.uniform(*b["finance_share"])),
            "legacy_upkeep_share": float(shares[0]),
            "upgrade_share": float(shares[1]),
            "new_futuristic_share": float(shares[2]),
        }
        transformation.make_policy(policy)
        return policy

    def _allocation_policy(self, table: Mapping[str, Any],
                           obs: Observation) -> Dict[str, Any]:
        policy = actions.allocation_policy(
            table["allocation"], finance_share=obs.fiscal_capacity,
            adoption_pace=table.get("adoption_pace", "balanced"))
        policy.update({"tax_rate": table.get("tax_rate", 0.2),
                       "fee_rate": table.get("fee_rate", 0.1),
                       "migration_rule": table.get("migration_rule", "managed"),
                       "transfers": table.get("transfers", 0.1)})
        return policy

    def act(self, obs: Observation, rng: np.random.Generator) -> list:
        if self.search == "continuous":
            best_policy, best_score = None, None
            for _ in range(self.n_samples):
                policy = self._sample_policy(rng)
                score = self._predict_policy(policy)
                if best_score is None or score > best_score:
                    best_policy, best_score = policy, score
            assert best_policy is not None
            budget = obs.fiscal_capacity * max(obs.output, 1.0) * 100.0
            return [actions.make_action(
                objective="continuous allocation search on the transformation engine",
                action="set_budget", budget_paise=budget, risk="medium",
                expected_outcome={"policy": best_policy,
                                  "metric": "final_multiple",
                                  "predicted_multiple": round(float(best_score), 4),
                                  "search_space": self.search_space()},
                required_capabilities=["budget_execution"])]
        best = None
        for name in self.candidates:
            table = gov_config.archetype(name)
            score = self._predict(table)
            if best is None or score > best[0]:
                best = (score, table)
        assert best is not None
        table = best[1]
        policy = self._allocation_policy(table, obs)
        budget = obs.fiscal_capacity * max(obs.output, 1.0) * 100.0
        return [actions.make_action(
            objective="maximize predicted output multiple under model mismatch",
            action="set_budget", budget_paise=budget,
            risk="medium",
            expected_outcome={"policy": policy,
                              "metric": "final_multiple",
                              "predicted_multiple": round(best[0], 4),
                              "search_space": self.search_space(),
                              "mismatch": self.mismatch},
            required_capabilities=["budget_execution"])]


class AgentGovernorHook(Governor):
    """Externally supplied callable; disabled by default."""

    def __init__(self, fn: Optional[Callable] = None, *, enabled: bool = False,
                 **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.fn = fn
        self.enabled = bool(enabled)
        self.name = "agent_hook"

    def act(self, obs: Observation, rng: np.random.Generator) -> list:
        if not self.enabled or self.fn is None:
            return []
        raw = self.fn(obs.as_dict(), rng) or []
        out = []
        for item in raw:
            action = dict(item)
            check = actions.validate_action(action)
            if not check["ok"]:
                raise ValueError(f"agent hook produced an invalid action: {check}")
            out.append(action)
        return out


class HumanApprovalStub:
    """File-based approval gate (disabled unless a JSON file is provided)."""

    def __init__(self, path: Optional[str | Path] = None,
                 threshold: str = "high", budget_share: float = 0.5) -> None:
        self.path = Path(path) if path else None
        self.threshold = threshold
        self.budget_share = float(budget_share)

    def required(self, action: Mapping[str, Any], fiscal_capacity: float,
                 output: float) -> bool:
        risk_rank = {"low": 0, "medium": 1, "high": 2}
        risk = str(action.get("risk", "low"))
        high = risk_rank.get(risk, 2) >= risk_rank.get(self.threshold, 2)
        budget = float(action.get("budget_paise", 0.0) or 0.0)
        return bool(high or budget > self.budget_share * max(
            fiscal_capacity * output * 100.0, 1.0))

    def check(self, action: Mapping[str, Any], fiscal_capacity: float,
              output: float) -> Dict[str, Any]:
        need = self.required(action, fiscal_capacity, output)
        if not need:
            return {"required": False, "approved": True, "reason": "below gate"}
        if self.path is None or not self.path.is_file():
            return {"required": True, "approved": False,
                    "reason": "approval file absent"}
        try:
            doc = json.loads(self.path.read_text())
        except (OSError, ValueError) as exc:
            return {"required": True, "approved": False,
                    "reason": f"approval file unreadable: {type(exc).__name__}"}
        approved = bool(doc.get("approved"))
        pid = doc.get("proposal_id")
        match = not pid or pid == action.get("proposal_id")
        return {"required": True, "approved": bool(approved and match),
                "reason": "approved by file" if approved and match
                else "approval missing or proposal mismatch"}


__all__ = ["OBSERVATION_FIELDS", "Observation", "Governor", "NullGovernor",
           "RuleGovernor", "OptimizerGovernor", "AgentGovernorHook",
           "HumanApprovalStub"]
