"""Age-structured demography extension (H28).

Lazy imports keep the aggregate engine's import graph acyclic: ``system``
imports the H03 fertility module, while the engine imports ``system`` only
through a small hook. All runs are ``MECHANISTIC_SCENARIO``; observed panels
are used to fit and test mechanisms, never to tune a gate.
"""
from __future__ import annotations

from modules.simulators.popula_dyn.ext.demography import cohort, data, \
    fertility, sustainability, system

DemographySystem = system.DemographySystem

__all__ = ["cohort", "data", "fertility", "sustainability", "system",
           "DemographySystem"]
