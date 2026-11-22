"""Aggregate fertility mechanism sets (H03).

Four theory-driven sets, each selectable and combinable. There is **no
default**: the config must name its mechanisms (an explicit empty list means
"baseline only"). Mechanisms multiply the baseline birth rate; none changes the
death rate, so a collapse is visible as declining population.

Tags: A density stress = `hypothesis`; B role/status scarcity = `disputed`
(Calhoun); C demographic transition = `empirical_regularity`; D social
withdrawal = `hypothesis`. These are scenarios, not fitted effects.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext import forms

MECHANISMS: Dict[str, Dict[str, str]] = {
    "density_stress": {
        "tag": "hypothesis",
        "note": "High density lowers fertility (stress/crowding)."},
    "role_status": {
        "tag": "disputed",
        "note": "Calhoun role/status scarcity lowers fertility; disputed."},
    "demographic_transition": {
        "tag": "empirical_regularity",
        "note": "Fertility falls with income, urbanisation, education, autonomy."},
    "social_withdrawal": {
        "tag": "hypothesis",
        "note": "Tie loss lowers fertility and childcare capacity."},
}


def validate(selected: Iterable[str]) -> list:
    chosen = list(selected)
    unknown = [m for m in chosen if m not in MECHANISMS]
    if unknown:
        raise KeyError(f"unknown fertility mechanism(s): {unknown}")
    return chosen


def describe(selected: Iterable[str]) -> list:
    return [{"name": m, **MECHANISMS[m]} for m in validate(selected)]


def _clip01(x):
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


def _income_ratio(per_capita, params, units_mode: str):
    """Income per person relative to the declared reference (H21 anchors).

    `declared` converts the engine index through `anchoring.anchors`, so the
    reference is a currency value per person per year. `index` is the legacy
    path: no conversion, reference in index units, used only to reproduce runs
    recorded before H21.
    """
    if str(units_mode) == "index":
        return per_capita / np.maximum(params("income_reference", 1.0), 1e-9)
    from modules.simulators.popula_dyn.ext.anchoring import anchors
    real = anchors.to_real("output", per_capita)
    return np.asarray(real, dtype=float) / np.maximum(
        params("income_reference", 0.016), 1e-9)


def fertility_multiplier(pop, output, area, labor_need, params,
                         selected: Iterable[str], *,
                         units_mode: str = "declared"
                         ) -> Tuple[Any, Dict[str, Any]]:
    """Multiplicative fertility multiplier plus per-mechanism diagnostics.

    `params(name, default)` returns a scalar or a per-scenario array.
    """
    chosen = validate(selected)
    pop = np.asarray(pop, dtype=float)
    output = np.asarray(output, dtype=float)
    area = np.maximum(np.asarray(area, dtype=float), 1e-12)
    density = pop / area
    mult = np.ones_like(pop)
    diag: Dict[str, Any] = {}

    # Stress signals are always measured so mechanism D can use them even when
    # A/B are not selected; only selected mechanisms change the multiplier.
    density_stress = _clip01(forms.apply(
        params("density_form", "saturating"),
        density / params("density_reference", 10000.0),
        half=params("density_half", 1.0),
        exponent=params("density_exponent", 1.0),
        threshold=params("density_threshold", 0.5),
        sharpness=params("density_sharpness", 8.0)))
    jobs = labor_need * output
    scarcity = 1.0 - (jobs / np.maximum(pop, 1e-9)) \
        / np.maximum(params("employment_target", 0.6), 1e-9)
    role_scarcity = _clip01(forms.apply(
        params("role_form", "saturating"), scarcity,
        half=params("role_half", 0.5),
        exponent=params("role_exponent", 1.0),
        threshold=params("role_threshold", 0.5),
        sharpness=params("role_sharpness", 8.0)))
    income = forms.apply(
        params("transition_form", "saturating"),
        _income_ratio(output / np.maximum(pop, 1e-9), params, units_mode),
        half=params("transition_half", 1.0),
        exponent=params("transition_exponent", 1.0),
        threshold=params("transition_threshold", 0.5),
        sharpness=params("transition_sharpness", 8.0))
    transition = _clip01((np.asarray(income)
                          + params("transition_urbanization", 0.5)
                          + params("transition_education", 0.5)
                          + params("transition_autonomy", 0.5)) / 4.0)
    tie_loss = _clip01(0.5 * density_stress + 0.5 * role_scarcity)

    if "density_stress" in chosen:
        mult = mult * (1.0 - params("density_stress_weight", 0.2)
                       * density_stress)
    if "role_status" in chosen:
        mult = mult * (1.0 - params("role_status_weight", 0.2)
                       * role_scarcity)
    if "demographic_transition" in chosen:
        mult = mult * (1.0 - params("demographic_transition_weight", 0.3)
                       * transition)
    if "social_withdrawal" in chosen:
        mult = mult * (1.0 - params("social_withdrawal_weight", 0.2)
                       * tie_loss)

    mult = _clip01(mult)
    diag = {"density_stress": density_stress,
            "role_scarcity": role_scarcity,
            "demographic_transition": transition,
            "social_withdrawal": tie_loss}
    return mult, diag


__all__ = ["MECHANISMS", "validate", "describe", "fertility_multiplier"]
