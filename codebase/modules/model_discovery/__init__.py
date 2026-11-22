"""SMDE model discovery core (H07) and generator (H08).

Public surface:

- `RelationshipGraph`, `HypothesisLab`, `ModelRegistry` — H07 state.
- `promotion`, `causal_guard`, `roles`, `loop` — H07 gates and stages.
- `mechanisms`, `fit`, `validation_lab`, `experiments`, `codegen` — H08
  candidate forms, fitting, validation, experiments and emitted models.
"""
from __future__ import annotations

from . import (causal_guard, codegen, experiments, fit, loop, mechanisms,
               promotion, roles, validation_lab)
from .graph import RelationshipGraph, seed_field_nodes
from .hypotheses import HypothesisLab
from .loop import DiscoveryLoop
from .registry import ModelRegistry

__all__ = ["RelationshipGraph", "seed_field_nodes", "HypothesisLab",
           "ModelRegistry", "DiscoveryLoop", "promotion", "causal_guard",
           "roles", "loop", "mechanisms", "fit", "validation_lab",
           "experiments", "codegen"]
