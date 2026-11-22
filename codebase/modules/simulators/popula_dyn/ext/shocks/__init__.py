"""Shock library (H25): empirical episodes, seeded shocks, stressed targets.

`library` reads the H19 country accounts; `schedule` is the engine-side system
that applies hits; `stress` (imported explicitly by the report script) reruns
the dual-target sets and the governor harness under shocks. `__init__` imports
nothing so the aggregate engine can import `schedule` without pulling the
account/analysis stack, which would be circular.
"""
__all__ = ["library", "schedule", "stress"]
