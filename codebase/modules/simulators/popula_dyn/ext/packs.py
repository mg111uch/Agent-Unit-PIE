"""Aggregate parameter packs: agrarian, urban, futuristic (H04).

A pack is a config overlay on the H03 aggregate model, not a new engine.
`urban` is the H03 model-city baseline; `agrarian` is a rough low-capital,
land-heavy hypothesis pack; `futuristic` interpolates from `urban` to a
theory-driven target with one `adoption` parameter in [0, 1].

    cfg, params = packs.build("futuristic", adoption=0.4)
    model = AggregateModel(cfg, params)

The critical regression is `build("futuristic", 0.0) == build("urban")` at the
aggregate level: all overlays are applied as `urban + adoption * (target - urban)`.
Packs are tagged `hypothesis`; futuristic is tagged `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np

PACK_NAMES = ("agrarian", "urban", "futuristic")
_ALIASES = {"agriculture": "agrarian", "rural": "agrarian",
            "city": "urban", "industrial": "urban", "future": "futuristic"}
_BASE_PATH = Path(__file__).with_name("params") / "model_city.json"

PACK_META: Dict[str, Dict[str, Any]] = {
    "agrarian": {"truth": "hypothesis", "tag": "hypothesis", "not_data": True},
    "urban": {"truth": "hypothesis", "tag": "hypothesis", "not_data": True},
    "futuristic": {"truth": "hypothesis", "tag": "MECHANISTIC_SCENARIO",
                   "not_data": True},
}

# Futuristic target. Keys not in the base params use `_BASE_DEFAULTS`; the
# target values are theory-driven scenario assumptions, never data.
FUTURISTIC_TARGET: Dict[str, float] = {
    # transport: cheaper trips, larger effective city, less congestion
    "land_density_effect": 0.0,
    "coordination_congestion": 0.0,
    "coordination_scale_elast": 0.15,
    "coordination_scale_reference": 500000.0,
    # automation: robots substitute labor; capital and labor become easier to
    # substitute, and fewer workers are needed per unit of output
    "substitution_sigma": 0.95,
    "need_labor": 0.08,
    # logistics: lower inventory/delivery cost, near-closed material loops
    "materials_recycling": 0.98,
    "materials_extraction": 200.0,
    "materials_service_rate": 1.5,
    "need_materials": 0.02,
    # energy and compute: built as capital, cheaper with learning
    "energy_capex_share": 0.5,
    "energy_learning_rate": 0.25,
    # technology: more learning, faster catch-up, agglomeration and automation
    "learning_by_doing_rate": 0.2,
    "catch_up_absorption": 0.02,
    "agglomeration_exponent": 0.05,
    "automation_rate": 0.03,
    "automation_substitution": 0.5,
    "energy_service_rate": 1.5,
    "need_energy": 0.15,
    # ownership: broader claims keep wages linked to demand
    "wage_share": 0.55,
    "profit_share": 0.5,
    "ownership_broadness": 0.9,
    "savings_rate": 0.2,
    # capital composition
    "need_capital": 0.4,
}

_BASE_DEFAULTS: Dict[str, float] = {
    "need_labor": 0.3, "need_materials": 0.03, "need_energy": 0.2,
    "need_capital": 0.5, "materials_service_rate": 1.0,
    "energy_service_rate": 1.0,
}

AGRARIAN_OVERRIDES: Dict[str, Any] = {
    "constraints": {
        "capital": {"stock": 40.0, "need": 0.6, "depreciation": 0.04},
        "energy": {"stock": 8.0, "need": 0.25, "depreciation": 0.03},
        "demand": {"stock": 200000.0},
        "labor": {"need": 0.5},
        "land": {"stock": 300.0, "need": 0.02},
        "materials": {"stock": 80.0, "need": 0.12},
        "finance": {"need": 0.5},
        "coordination": {"stock": 500.0, "need": 0.002},
    },
    "params": {
        "substitution_sigma": 0.05, "capital_reinvest_rate": 0.25,
        "capital_learning_rate": 0.0, "energy_capex_share": 0.05,
        "energy_learning_rate": 0.0, "materials_recycling": 0.3,
        "materials_extraction": 2.0, "wage_share": 0.5,
        "profit_share": 0.3, "ownership_broadness": 0.3,
        "savings_rate": 0.1, "coordination_growth": 0.005,
        "coordination_congestion": 0.2, "land_density_effect": 0.0,
    },
    "population": {
        "population": 200000.0, "area_km2": 500.0, "birth_rate": 0.022,
        "death_rate": 0.009, "labor_participation": 0.6,
        "mechanisms": ["density_stress"],
    },
}


def resolve(name: str = "") -> str:
    key = str(name or "urban").strip().lower()
    key = _ALIASES.get(key, key)
    if key not in PACK_NAMES:
        raise ValueError(f"unknown pack {name!r}; choose {PACK_NAMES}")
    return key


DEFAULTS_MODES = ("sourced", "legacy")


def _registry_defaults(mode: str) -> Dict[str, float]:
    """Sourced medians (H21) or the pre-H21 pack values, from the registry."""
    from modules.simulators.popula_dyn.ext import registry
    key = "default" if mode == "sourced" else "legacy_default"
    return {name: float(entry[key])
            for name, entry in registry.parameters().items()
            if entry.get(key) is not None}


def apply_defaults(config: Dict[str, Any], mode: str = "sourced"
                   ) -> Dict[str, Any]:
    """Put registry defaults into `config['params']` (and mark legacy units)."""
    if mode not in DEFAULTS_MODES:
        raise ValueError(f"unknown defaults mode {mode!r}; choose {DEFAULTS_MODES}")
    params = config.setdefault("params", {})
    for name, value in _registry_defaults(mode).items():
        params[name] = value
    if mode == "legacy":
        config["meta"] = {**dict(config.get("meta") or {}), "units": "index"}
        # pre-H22 runs had no productivity mechanisms; pins must reproduce them
        config.setdefault("productivity", {})["mechanisms"] = []
        # pre-H23 runs built energy and materials from fixed flows
        config["resources"] = {"energy_mode": "legacy",
                               "materials_mode": "legacy"}
    return config


def base_config(mode: str = "sourced") -> Dict[str, Any]:
    return apply_defaults(json.loads(_BASE_PATH.read_text()), mode)


def _deep_update(base: Dict[str, Any], overlay: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (overlay or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_update(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _avail(name: str, config: Dict[str, Any]) -> float:
    if name in config.get("params", {}):
        return float(config["params"][name])
    constraint = name[len("need_"):] if name.startswith("need_") else ""
    if constraint and constraint in config.get("constraints", {}):
        return float(config["constraints"][constraint].get("need", 1.0))
    if name in _BASE_DEFAULTS:
        return float(_BASE_DEFAULTS[name])
    raise KeyError(f"no base value for futuristic parameter {name!r}")


def _slice(adoption: Any) -> Tuple[np.ndarray, bool]:
    values = np.asarray(adoption, dtype=float)
    scalar = values.ndim == 0
    values = np.atleast_1d(np.clip(values, 0.0, 1.0))
    return values, scalar


def futuristic_params(adoption: Any = 0.0,
                      base: Dict[str, Any] | None = None
                      ) -> Dict[str, Any]:
    """Adoption-interpolated parameter overrides (scalar or per-scenario)."""
    base = base or base_config()
    values, scalar = _slice(adoption)
    out: Dict[str, Any] = {}
    for name, target in FUTURISTIC_TARGET.items():
        start = _avail(name, base)
        out[name] = float(start + values[0] * (target - start)) if scalar \
            else start + values * (target - start)
    return out


def build(name: str = "urban", adoption: Any = 0.0, *,
          defaults: str = "sourced"
          ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Return `(config, params_overrides)` for a pack and adoption level.

    `defaults="sourced"` uses the registry's sourced medians (H21 task 4);
    `defaults="legacy"` restores the pre-H21 pack values and index units.
    """
    key = resolve(name)
    config = base_config(defaults)
    if key == "agrarian":
        config = _deep_update(config, AGRARIAN_OVERRIDES)
        config["meta"] = {**config.get("meta", {}), **PACK_META[key],
                          "pack": key}
        return config, {}
    if key == "urban":
        config["meta"] = {**config.get("meta", {}), **PACK_META[key],
                          "pack": key}
        return config, {}

    params = futuristic_params(adoption, config)
    values, scalar = _slice(adoption)
    config["meta"] = {**config.get("meta", {}), **PACK_META[key],
                      "pack": key,
                      "adoption": float(values[0]) if scalar
                      else [float(v) for v in values]}
    if not scalar:
        config["scenarios"] = int(values.size)
    return config, params


def describe() -> list:
    return [{"name": name, **PACK_META[name]} for name in PACK_NAMES]


__all__ = ["AGRARIAN_OVERRIDES", "DEFAULTS_MODES", "FUTURISTIC_TARGET",
           "PACK_META", "PACK_NAMES", "apply_defaults", "base_config", "build",
           "futuristic_params", "resolve"]
