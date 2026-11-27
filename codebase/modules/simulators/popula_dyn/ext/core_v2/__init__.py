"""`core_v2`: a small identifiable production/capital core (H31).

The old engine remains `extended_v1`. Selection is by the top-level config key
``core``; no call site changes. All parameter names, units and ranges come from
``ext/params/registry.json`` — this package adds no second parameter store.
"""
from __future__ import annotations

VERSION = "h31-v1"

from modules.simulators.popula_dyn.ext.core_v2 import (  # noqa: E402,F401
    calibration, frontier, model, params)

__all__ = ["VERSION", "calibration", "frontier", "model", "params"]
