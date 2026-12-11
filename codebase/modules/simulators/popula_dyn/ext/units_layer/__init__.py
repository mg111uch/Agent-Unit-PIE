"""H58 units & dimensional-consistency layer (boundary-only).

Pint is used at boundaries (start-state build, gate comparison, reporting)
via `boundaries`; engine inner loops stay bare NumPy with units attached by
contract. Quantities/conversions are declared from fetched metadata
(anchors.json, param registry provenance, init_from_vault rows) — never
from memory. Undeclared conversions live in `gaps`, not in guesses.
"""
from . import audit, boundaries, conversions, gaps, quantities

__all__ = ["audit", "boundaries", "conversions", "gaps", "quantities"]
