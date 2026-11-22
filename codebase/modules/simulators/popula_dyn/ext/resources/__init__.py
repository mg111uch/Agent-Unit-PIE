"""Resource systems: energy and materials tied to service demand (H23).

`energy.EnergySystem` builds capacity against demand with a declining energy
intensity and a fossil/renewable cost mix. `materials.MaterialSystem` ties
in-use stock, extraction and recycling to demand, with the CMUR definition and a
rising extraction cost.

Both systems carry a `mode`: `"demand"` is the H23 rule, `"legacy"` reproduces
the pre-H23 flows exactly, so an old run can be pinned without editing call
sites.
"""
from modules.simulators.popula_dyn.ext.resources.energy import (EnergySystem,
                                                                available)
from modules.simulators.popula_dyn.ext.resources.materials import MaterialSystem

__all__ = ["EnergySystem", "MaterialSystem", "available"]
