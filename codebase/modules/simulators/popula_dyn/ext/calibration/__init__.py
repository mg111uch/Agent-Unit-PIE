"""Joint calibration and parsimony (H26).

Four modules, one job each:

* `targets` -- observed targets on free data slices, one instance per country;
* `simulate` -- engine projections for those instances under a parameter draw;
* `history_matching` -- Sobol screen, ridge emulator, implausibility, ABC;
* `identifiability` -- shrinkage, sensitivity, classification, budget, freeze;
* `ensemble` -- gates on the posterior, regenerated headline, H22 re-run.

    from modules.simulators.popula_dyn.ext.calibration import history_matching
    doc = history_matching.run()
"""
from __future__ import annotations

VERSION = "h26-v1"

__all__ = ["VERSION"]
