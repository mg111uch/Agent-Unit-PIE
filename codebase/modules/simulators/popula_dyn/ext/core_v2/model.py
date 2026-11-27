"""The `core_v2` equations: a nine-parameter Cobb-Douglas core.

    Y = A K^alpha (h * participation * working_age * P)^(1-alpha)
    K' = (1 - delta) K + s Y
    P' = P (1 + birth - death);  h' = h (1 + g_h)
    log A' = log A + g_A + lambda (log A_frontier - log A)

Energy and materials are *reported* intensities declining at observed rates;
neither binds output. No clamp, no free scale constant: A starts from the
observed Y, K, h and P, and the frontier is the highest TFP level implied by
the same observed start states. Every value is MECHANISTIC_SCENARIO.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs, registry
from modules.simulators.popula_dyn.ext.demography import cohort

EPS = 1e-12
LABEL = "MECHANISTIC_SCENARIO"


def _vec(value: Any, n: int) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.ndim == 0:
        return np.full(n, float(arr))
    return np.broadcast_to(arr, (n,)).astype(float).copy()


def start_states(region: str = "IND", year: int = 1970, *,
                 conn=None) -> Dict[str, Any]:
    """Observed/derived start values through the H21 initialization contract."""
    from modules.simulators.popula_dyn.ext import initialize
    report = initialize.init_from_vault(region, year, conn=conn)
    if report.get("refused"):
        raise ValueError(f"{region} {year}: missing required start variable(s) "
                         f"{report.get('refuse_reasons')}")
    variables = report["variables"]
    return {"output": float(variables["output"]["value"]),
            "capital": float(variables["capital"]["value"]),
            "population": float(variables["population"]["value"]),
            "energy": variables["energy"]["value"],
            "source": f"initialize.init_from_vault({region},{year})",
            "truth": {k: v["truth"] for k, v in variables.items()},
            "source_id": {k: v["source_id"] for k, v in variables.items()}}


def attach_start(config: Mapping[str, Any], region: str, year: int, *,
                 human: Optional[float] = None,
                 frontier: Optional[float] = None, conn=None
                 ) -> Dict[str, Any]:
    """Patch an existing config with observed start state; no builder call."""
    cfg = copy.deepcopy(dict(config))
    start = start_states(region, year, conn=conn)
    if human is None:
        from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
        hc = (ga.panel().get("variables") or {}).get("hc") or {}
        human = (hc.get(region) or {}).get(year)
    if human is None or not np.isfinite(human) or human <= 0:
        raise ValueError(f"{region} {year}: no observed human-capital index; "
                         "missing is never silently estimated")
    cfg.update(core="core_v2")
    cfg["initial_demand"] = start["output"]
    cfg.setdefault("population", {})["population"] = start["population"]
    cfg.setdefault("constraints", {}).setdefault("capital", {})["stock"] = \
        start["capital"]
    cfg["core_v2"] = {
        "start_year": int(year), "region": region, "source": start["source"],
        "truth": start["truth"], "source_id": start["source_id"],
        "energy": start["energy"], "human": float(human),
        "frontier": frontier,
        "working_age_share": float(cohort.DEFAULT_SHARES[1]),
        "energy_intensity_decline": float(registry.entry(
            "energy_intensity_decline").get("default") or 0.0),
        "materials_intensity_decline": float(registry.entry(
            "materials_intensity_decline").get("default") or 0.0),
    }
    cfg["core_v2_params"] = {k: float(v) for k, v in
                             registry_defaults().items()}
    return cfg


def build_config(region: str = "IND", year: int = 1970, *, horizon: int = 50,
                 record_every: int = 1, scenarios: int = 1,
                 human: Optional[float] = None, frontier: Optional[float] = None,
                 conn=None) -> Dict[str, Any]:
    """A `packs.build` config patched with observed country/region start state."""
    cfg, _ = packs.build("urban")
    cfg = attach_start(cfg, region, year, human=human, frontier=frontier,
                       conn=conn)
    cfg.update(horizon_years=int(horizon), record_every_years=int(record_every),
               scenarios=int(scenarios))
    return cfg


def registry_defaults() -> Dict[str, float]:
    from modules.simulators.popula_dyn.ext.core_v2 import params
    return params.defaults()


def run(config: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None
        ) -> Dict[str, Any]:
    """Run the core for every scenario; return the standard engine result keys."""
    # H32: adapters are opt-in through config flags; with no flags this is the
    # untouched H31 core, so its pin and gate stamp reproduce exactly.
    if dict(config.get("core_v2_extensions") or {}):
        from modules.simulators.popula_dyn.ext.core_v2 import extensions
        return extensions.run(config, params)
    block = dict(config.get("core_v2") or {})
    if not block:
        raise ValueError("core_v2.run: config has no 'core_v2' start block")
    # The ambient config carries every extended_v1 parameter; only the nine
    # core names are consumed here. Explicit overrides win over the block.
    from modules.simulators.popula_dyn.ext.core_v2 import params as manifest
    base = dict(config.get("core_v2_params") or {})
    overrides = {k: v for k, v in (params or {}).items()
                 if k in manifest.ROLES}
    values = {**manifest.defaults(), **base, **overrides}

    y0 = _vec(block.get("output", config.get("initial_demand")), 1)
    n = max(int(config.get("scenarios") or 1), len(y0))
    y0 = _vec(block.get("output", config.get("initial_demand")), n)
    capital_cfg = (config.get("constraints") or {}).get("capital") or {}
    k0 = _vec(block.get("capital", capital_cfg.get("stock", 1.0)), n)
    pop_cfg = config.get("population") or {}
    p0 = _vec(block.get("population", pop_cfg.get("population", 1.0)), n)
    h0 = _vec(block.get("human", 1.0), n)
    energy = block.get("energy")
    e0 = _vec(energy, n) / np.maximum(y0, EPS) if energy is not None else None

    p = {name: _vec(values[name], n) for name in manifest.ROLES}
    alpha = 1.0 - p["wage_share"]
    share = float(block.get("working_age_share") or cohort.DEFAULT_SHARES[1])
    eff0 = h0 * p["labor_participation"] * share * p0
    a0 = y0 / np.maximum((k0 ** alpha) * (eff0 ** (1.0 - alpha)), EPS)
    # The frontier is data-derived and draw-independent: the highest TFP level
    # implied by the observed start states at registry-default factor shares.
    # Using the draw's own a0 would make catch-up a parameter artifact.
    ref = manifest.defaults()
    alpha_ref = 1.0 - float(ref["wage_share"])
    eff_ref = h0 * float(ref["labor_participation"]) * share * p0
    data_frontier = y0 / np.maximum(
        (k0 ** alpha_ref) * (eff_ref ** (1.0 - alpha_ref)), EPS)
    frontier = block.get("frontier")
    frontier = float(np.max(data_frontier)) if frontier is None else _vec(
        frontier, n)
    log_a = np.log(np.maximum(a0, EPS))

    horizon = int(config.get("horizon_years") or 50)
    every = max(int(config.get("record_every_years") or 1), 1)
    years = [t for t in range(horizon + 1) if t % every == 0 or t == horizon]
    take = set(years)
    y, k, pop, hum, tfp = [], [], [], [], []
    intensity, peak = [], np.array(p0, dtype=float)
    k_now, p_now, h_now = k0.copy(), p0.copy(), h0.copy()
    for t in range(horizon + 1):
        eff = h_now * p["labor_participation"] * share * p_now
        y_now = np.exp(log_a) * (k_now ** alpha) * (eff ** (1.0 - alpha))
        peak = np.maximum(peak, p_now)
        if t in take:
            y.append(y_now.copy())
            k.append(k_now.copy())
            pop.append(p_now.copy())
            hum.append(h_now.copy())
            tfp.append(np.exp(log_a).copy())
            intensity.append((e0 * (1.0 - float(block.get(
                "energy_intensity_decline") or 0.0)) ** t).copy()
                if e0 is not None else None)
        if t == horizon:
            break
        k_now = (1.0 - p["capital_depreciation"]) * k_now + p["savings_rate"] * y_now
        p_now = p_now * (1.0 + p["birth_rate"] - p["death_rate"])
        h_now = h_now * (1.0 + p["human_capital_rate"])
        gap = np.log(np.maximum(frontier, EPS)) - log_a
        # H22's declared frontier gap is an upper bound, not a fitted knob;
        # without it catch-up would turn a parameter-dependent start level
        # into an artificial growth engine.
        max_gap = float(registry.entry("frontier_gap").get("default") or 3.0)
        gap = np.clip(gap, 0.0, float(np.log(max(max_gap, 1.0 + 1e-9))))
        log_a = log_a + p["frontier_growth"] + p["catch_up_absorption"] * gap

    # records were appended year-major; the engine uses scenario-major arrays
    ys = np.asarray(y).T
    ks = np.asarray(k).T
    pop_arr = np.asarray(pop).T
    hums = np.asarray(hum).T
    tfp_arr = np.asarray(tfp).T
    intensities = (np.asarray(intensity).T if intensity
                   and intensity[0] is not None else None)
    multiple = ys / np.maximum(y0[:, None], EPS)
    final = multiple[:, -1]
    sustainable = pop_arr[:, -1] >= 0.9 * peak
    reach = {t: np.asarray(final >= t, dtype=float) for t in (100, 1000)}
    duals = {t: float(np.mean(reach[t] * sustainable)) for t in reach}
    out = {
        "n": n, "label": LABEL, "core": "core_v2", "version": "h31-v1",
        "horizon_years": horizon, "record_years": years,
        "binder_names": [], "binder_sequence": [], "switch_times": [],
        "multiple_trajectory": multiple, "final_multiple": final,
        "output_trajectory": ys,
        "state_trajectory": {"capital": ks, "energy": None},
        "population_trajectory": pop_arr, "labor_trajectory": pop_arr
        * p["labor_participation"][:, None] * share,
        "human_trajectory": hums, "tfp_trajectory": tfp_arr,
        "labor_share_trajectory": np.full((n, len(years)),
                                          float(np.mean(p["wage_share"]))),
        "energy_intensity_trajectory": intensities,
        # Reported, not binding: zero demand makes G9 `unavailable`, which is
        # the honest status when no observed material stock exists.
        "material_demand_trajectory": np.zeros((n, len(years))),
        "circularity_trajectory": np.zeros((n, len(years))),
        "energy_demand_trajectory": (ys * intensities if intensities
                                     is not None else np.zeros((n, len(years)))),
        "renewable_share_trajectory": np.zeros((n, len(years))),
        "resources": {"energy": {"mode": "reported_intensity"},
                      "materials": {"mode": "unavailable"}},
        "dependency_ratio_trajectory": np.full(
            (n, len(years)),
            (cohort.DEFAULT_SHARES[0] + cohort.DEFAULT_SHARES[2])
            / max(cohort.DEFAULT_SHARES[1], EPS)),
        "dependency_ratio_note": "H28 default three-band shares held fixed; "
                                 "core_v2 does not project age structure",
        "materials_intensity_trajectory": None,
        "materials_intensity_note": "no observed material stock at start; "
                                    "missing is not estimated",
        "initial_output": y0, "final_population": pop_arr[:, -1],
        "peak_population": peak, "sustainable": sustainable,
        "reach_100x": reach[100], "reach_1000x": reach[1000],
        "dual_pass_100x": duals[100], "dual_pass_1000x": duals[1000],
        "per_capita_multiple": final / np.maximum(
            pop_arr[:, -1] / np.maximum(p0, EPS), EPS),
        "population_driven": True, "population_growth_share": None,
        "sustainability": {"basis": "population >= 0.9 x peak",
                           "population_used": "unclamped"},
        "growth_plausibility": {"not_applicable": "no shocks in core_v2"},
        "implausible_growth": np.zeros(n, dtype=bool),
        "diagnostics": {"core": "core_v2", "params": {k: float(np.mean(v))
                                                     for k, v in p.items()},
                        "frontier": (float(np.max(frontier)) if np.ndim(frontier)
                                     == 0 else float(np.max(frontier))),
                        "energy_intensity_decline": float(block.get(
                            "energy_intensity_decline") or 0.0),
                        "materials_intensity_decline": float(block.get(
                            "materials_intensity_decline") or 0.0)},
        "config": dict(config), "params": values,
    }
    return out


__all__ = ["LABEL", "build_config", "registry_defaults", "run", "start_states"]
