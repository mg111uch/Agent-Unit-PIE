"""Analysis tools (H10): sensitivity, regimes, conditions, ablations, runs.

All modules are read-only over the H03/H04 engines and the H09 human core. A
result is stored as a report dict; scripts add persistence through
`modules.common.run_store`.
"""
from __future__ import annotations

from . import ablations, agent_runs, must_be_true, regimes, sensitivity, transformation_report

__all__ = ["ablations", "agent_runs", "must_be_true", "regimes",
           "sensitivity", "transformation_report"]
