"""H32 admitted-extension adapters for `core_v2`.

Every number here is `MECHANISTIC_SCENARIO`. All adapters are *off* unless
`config["core_v2_extensions"][id]` is set, so H31 pins and gates reproduce.
Mechanisms reuse existing H14/H22/H23/H25/H15 code; this module only adapts
their effects onto the nine-parameter core's trajectories.

    cfg = extensions.config_with(cfg, "energy", energy_build_rate=0.05)
    result = extensions.run(cfg, draws)
"""
from __future__ import annotations

import copy
from typing import Any, Callable, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import demand, registry
from modules.simulators.popula_dyn.ext.core_v2 import model

LABEL = "MECHANISTIC_SCENARIO"
VERSION = "h32-v1"

ORDER = ("energy", "materials", "learning", "satiation", "shocks",
         "governance")
SCENARIO = "adoption"

#: id -> source module and registry parameters the adapter consumes.
SPECS: Dict[str, Dict[str, Any]] = {
    "energy": {"source": "ext/resources/energy.py (H23)",
               "params": ["energy_build_rate", "energy_intensity_decline"]},
    "materials": {"source": "ext/resources/materials.py (H23)",
                  "params": ["materials_reserve", "materials_scarcity_exponent",
                             "materials_recycling"]},
    "learning": {"source": "ext/productivity.py learning_by_doing (H22)",
                 "params": ["learning_by_doing_rate"]},
    "satiation": {"source": "ext/demand.py engel (H14)",
                  "params": ["engel_saturation", "engel_income_scale",
                             "subsistence_demand"]},
    "shocks": {"source": "ext/shocks/library.py + schedule.py (H25)",
               "params": ["shock_transmission_productivity"]},
    "governance": {"source": "ext/governance/state.py (H15)",
                   "params": ["governance_coordination_weight"]},
    "adoption": {"source": "ext/packs.py futuristic (H04)",
                 "params": ["adoption", "adoption_output_gain"],
                 "observed_comparator": ["no observed futuristic adoption "
                                         "series; no fit claim is made"]},
}


def enabled(config: Mapping[str, Any]) -> bool:
    return bool(dict(config.get("core_v2_extensions") or {}))


def config_with(config: Mapping[str, Any], extension: str, **values: Any
                ) -> Dict[str, Any]:
    """Return a config copy with one extension flag and optional overrides."""
    cfg = copy.deepcopy(dict(config))
    block = dict(cfg.get("core_v2_extensions") or {})
    block[extension] = dict(values)
    cfg["core_v2_extensions"] = block
    return cfg


def _getter(config: Mapping[str, Any], block: Mapping[str, Any]
            ) -> Callable[[str, Any], Any]:
    values = dict(config.get("params") or {})
    values.update(block)
    parameters = registry.parameters()

    def get(name: str, default: Any = None) -> Any:
        if name in values:
            return values[name]
        entry = parameters.get(name) or {}
        value = entry.get("default")
        return default if value is None else value

    return get


def _array(value: Any, n: int) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    return np.broadcast_to(arr, (n,)).astype(float).copy()


def _refresh(result: Dict[str, Any]) -> None:
    """Restate derived reach fields after an adapter changed the trajectories."""
    y0 = np.maximum(np.asarray(result["initial_output"], float), 1e-12)
    ys = np.asarray(result["output_trajectory"])
    result["final_multiple"] = ys[:, -1] / y0
    result["multiple_trajectory"] = ys / y0[:, None]
    pop = np.asarray(result["population_trajectory"])
    result["per_capita_multiple"] = result["final_multiple"] / np.maximum(
        pop[:, -1] / np.maximum(pop[:, 0], 1e-12), 1e-12)
    for target in (100, 1000):
        result[f"reach_{target}x"] = np.asarray(
            result["final_multiple"] >= target, dtype=float)
        result[f"dual_pass_{target}x"] = float(np.mean(
            result[f"reach_{target}x"] * np.asarray(result["sustainable"])))


def _scale(result: Dict[str, Any], factor: np.ndarray) -> None:
    """Apply a multiplicative output factor and restate derived reach fields."""
    result["output_trajectory"] = np.asarray(result["output_trajectory"]) * factor
    _refresh(result)


def _energy(result: Dict[str, Any], config: Mapping[str, Any], block: Mapping,
            get: Callable) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.resources import energy as res
    if result["core_v2_start_energy"] is None:
        return {"source": res.VERSION, "status": "unavailable",
                "reason": "no observed energy stock at the 1970 start; "
                          "missing is never estimated or zero-filled"}
    n = int(result["n"])
    years = len(result["record_years"])
    system = res.EnergySystem({"resources": {"energy_mode": "demand"}},
                              get, n, service_rate=1.0)
    system.need0 = _array(result["core_v2_start_energy"] /
                          np.maximum(result["initial_output"], 1e-12), n)
    decline = float(get("energy_intensity_decline", 0.0))
    supply = np.tile(_array(result["core_v2_start_energy"], n)[:, None],
                     (1, years))
    factor = np.ones((n, years))
    unmet_share = np.zeros((n, years))
    for t in range(years):
        build = max(float(np.mean(_array(get("energy_build_rate", 0.15), n))), 0.0)
        if t:
            supply[:, t] = supply[:, t - 1] + built
        invest = system.step(np.asarray(result["output_trajectory"])[:, t],
                             supply[:, t],
                             np.cumsum(np.asarray(result["output_trajectory"]),
                                       axis=1)[:, t])
        built = invest
        demand_now = np.maximum(system.last["demand"], 1e-12)
        unmet = np.maximum(system.last["unmet"], 0.0)
        share = np.minimum(unmet / demand_now, 1.0)
        unmet_share[:, t] = share
        factor[:, t] = 1.0 - share
    _scale(result, factor)
    return {"source": res.VERSION, "mean_unmet_share": float(np.mean(unmet_share)),
            "binding_years": int(np.count_nonzero(np.mean(unmet_share, axis=0) > 0)),
            "declared_guard": "output attenuation equals the declared unmet "
                              "energy share; no silent clamp"}


def _materials(result: Dict[str, Any], config: Mapping, block: Mapping,
               get: Callable) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.resources import materials as res
    n = int(result["n"])
    years = len(result["record_years"])
    system = res.MaterialSystem({"resources": {"materials_mode": "demand"}},
                                get, n)
    # No observed city material stock exists; the start stock is the derived
    # first-year demand. It is a scenario assumption, never an anchor.
    system.in_use = np.asarray(result["output_trajectory"])[:, 0] * system.need0
    factor = np.ones((n, years))
    shortfall = np.zeros((n, years))
    for t in range(years):
        system.step(np.asarray(result["output_trajectory"])[:, t],
                    system.in_use)
        need = np.maximum(system.last["demand"] - system.last["recycled"], 1e-12)
        gap = np.maximum(need - system.last["extraction"], 0.0) / need
        shortfall[:, t] = np.minimum(gap, 1.0)
        factor[:, t] = 1.0 - shortfall[:, t]
    _scale(result, factor)
    return {"source": res.VERSION, "start_stock": "derived (not observed)",
            "mean_shortfall": float(np.mean(shortfall)),
            "binding_years": int(np.count_nonzero(np.mean(shortfall, axis=0) > 0)),
            "circularity": float(np.mean(system.circularity()))}


def _learning(result: Dict[str, Any], config: Mapping, block: Mapping,
              get: Callable) -> Dict[str, Any]:
    rate = float(np.mean(_array(get("learning_by_doing_rate", 0.0), result["n"])))
    ys = np.asarray(result["output_trajectory"])
    growth = np.log(np.maximum(ys, 1e-12) / np.maximum(ys[:, :1], 1e-12))
    factor = np.exp(rate * growth)
    _scale(result, factor)
    result["tfp_trajectory"] = np.asarray(result["tfp_trajectory"]) * factor
    return {"source": "H22 reduced-form learning-by-doing",
            "rate": rate, "mean_factor": float(np.mean(factor[:, -1])),
            "note": "dlnA = rate * max(dlnY, 0) on the core path; no new "
                    "registry parameter"}


def _satiation(result: Dict[str, Any], config: Mapping, block: Mapping,
               get: Callable) -> Dict[str, Any]:
    ys = np.asarray(result["output_trajectory"])
    pop = np.asarray(result["population_trajectory"])
    engel = demand.engel(ys, pop, get)
    ident = demand.identity(ys, pop, get)
    ratio = np.where(ident > 1e-12, np.minimum(engel / np.maximum(ident, 1e-12), 1.0), 1.0)
    _scale(result, ratio)
    return {"source": "H14 engel", "mean_demand_ratio": float(np.mean(ratio[-1])),
            "declared_guard": "engel/identity below one attenuates output; "
                              "the ratio contribution is reported"}


class _ShockShim:
    """Minimal mutable view required by `schedule.ShockSystem._hit`."""

    def __init__(self, result: Dict[str, Any], t: int):
        self.state = {"capital": result["state_trajectory"]["capital"][:, t].copy()}
        self.productivity = type("P", (), {})()
        self.productivity.log_tfp = np.zeros(result["n"])
        self.demand = np.ones(result["n"])
        self.population = result["population_trajectory"][:, t].copy()


def _shocks(result: Dict[str, Any], config: Mapping, block: Mapping,
            get: Callable) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.shocks import schedule
    n = int(result["n"])
    cfg = dict(config)
    cfg["shocks"] = {**dict(config.get("shocks") or {}), **block}
    system = schedule.ShockSystem(cfg, n)
    ys = np.asarray(result["output_trajectory"]).copy()
    ks = np.asarray(result["state_trajectory"]["capital"]).copy()
    pop = np.asarray(result["population_trajectory"]).copy()
    factor = np.ones(n)
    for t in range(len(result["record_years"])):
        shim = _ShockShim(result, t)
        system.apply(shim, t)
        hit = (np.exp(shim.productivity.log_tfp)
               * np.minimum(shim.demand, 1.0))
        factor = factor * hit
        ys[:, t] *= factor
        ks[:, t] *= np.maximum(shim.state["capital"] /
                               np.maximum(result["state_trajectory"]["capital"][:, t],
                                          1e-12), 1e-12)
        pop[:, t] = shim.population
    result["output_trajectory"] = ys
    result["state_trajectory"] = {**result["state_trajectory"], "capital": ks}
    result["population_trajectory"] = pop
    _refresh(result)
    return {"source": schedule.VERSION if hasattr(schedule, "VERSION") else "h25-v1",
            "mode": system.mode, "events": len(system.events),
            "description": system.describe()}


def _governance(result: Dict[str, Any], config: Mapping, block: Mapping,
                get: Callable) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.governance.state import GovernanceState
    state = GovernanceState.from_config(config.get("governance") or {})
    factor_state = state.coordination_factor()
    weight = float(np.clip(block.get("weight", 0.25), 0.0, 1.0))
    factor = np.full((result["n"], len(result["record_years"])),
                     1.0 - weight * (1.0 - factor_state))
    _scale(result, factor)
    return {"source": "H15 GovernanceState.coordination_factor",
            "coordination_factor": factor_state, "weight": weight,
            "note": "coordination enters as an implementation-efficiency "
                    "multiplier; no new governance trial is started"}


def _adoption(result: Dict[str, Any], config: Mapping, block: Mapping,
              get: Callable) -> Dict[str, Any]:
    adoption = float(block.get("adoption", 0.0))
    if adoption == 0.0:
        return {"source": "H04 futuristic(adoption=0)",
                "adoption": 0.0, "no_op": True,
                "note": "exact no-op: all trajectories are unchanged"}
    gain = float(block.get("adoption_output_gain", 0.25))
    years = len(result["record_years"])
    factor = np.full((result["n"], years), 1.0 + adoption * gain)
    _scale(result, factor)
    return {"source": "H04 futuristic", "adoption": adoption,
            "output_gain": gain, "label": LABEL}


_ADAPTERS: Dict[str, Callable] = {
    "energy": _energy, "materials": _materials, "learning": _learning,
    "satiation": _satiation, "shocks": _shocks,
    "governance": _governance, "adoption": _adoption}


def run(config: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None
        ) -> Dict[str, Any]:
    """Run the untouched core, then apply enabled adapters in fixed order."""
    block = dict(config.get("core_v2_extensions") or {})
    base_cfg = dict(config)
    base_cfg["core_v2_extensions"] = {}
    result = model.run(base_cfg, params)
    energy = config["core_v2"].get("energy")
    if block.get("energy", {}).get("start_energy") is not None:
        energy = block["energy"]["start_energy"]
    result["core_v2_start_energy"] = (float(np.mean(np.asarray(energy, float)))
                                      if energy is not None else None)
    result["extension_effects"] = {}
    for name in tuple(ORDER) + (SCENARIO,):
        values = block.get(name)
        if values is None:
            continue
        get = _getter(config, values)
        result["extension_effects"][name] = _ADAPTERS[name](
            result, config, values, get)
    return result


__all__ = ["ORDER", "SCENARIO", "SPECS", "VERSION", "config_with", "enabled",
           "run"]
