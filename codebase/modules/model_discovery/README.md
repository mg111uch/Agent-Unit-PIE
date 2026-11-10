# model_discovery

## Purpose

SMDE core: search a space of candidate model structures, fit and validate them,
and promote a candidate only when it beats the incumbent on held-out evidence.
Generated model code is written to `generated/` and is immutable once
registered; models are versioned, never overwritten.

## Interfaces

None yet. H07 defines the discovery loop; H08 adds the generator and validation
lab. `generated/` is reserved for emitted, versioned model packages — do not
hand-edit files there.

Dependency rule: discovery consumes `modules.common.provenance` (truth tiers,
anchor rule) and the data vault, and talks to SIM only through adapters.

## Handout history

### H01 — skeleton only (2026-11-08)

- Created `__init__.py`, `generated/` and this README. No discovery logic, no
  generated models (out of scope for H01).
- Directory layout recorded here so later handouts do not invent a second
  location; `generated/` files must be versioned and never rewritten in place.

## Open items

- H07: discovery API, candidate representation, search budget.
- H08: generator contract, validation lab, promotion rule vs incumbent.
- Registration format and immutability enforcement for generated models.
