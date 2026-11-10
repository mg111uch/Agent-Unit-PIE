"""Selectable functional forms for every H03 mechanism (H03).

A mechanism must name its form (`"form": "saturating"`) instead of hard-coding
one. `apply()` accepts scalars and NumPy arrays and never mutates its input.
"""
from __future__ import annotations

from typing import Any, Callable, Dict

import numpy as np

FORM_NAMES = ("linear", "power_law", "saturating", "threshold")


def linear(x: Any, **_: Any):
    return np.asarray(x, dtype=float)


def power_law(x: Any, exponent: float = 1.0, **_: Any):
    return np.power(np.clip(np.asarray(x, dtype=float), 0.0, None), exponent)


def saturating(x: Any, half: Any = 1.0, **_: Any):
    x = np.clip(np.asarray(x, dtype=float), 0.0, None)
    return x / (x + np.maximum(np.asarray(half, dtype=float), 1e-12))


def threshold(x: Any, threshold: float = 0.5, sharpness: float = 8.0,
              **_: Any):
    """Smooth logistic threshold; high `sharpness` approaches a step."""
    z = (np.asarray(x, dtype=float) - threshold) * sharpness
    return 1.0 / (1.0 + np.exp(-np.clip(z, -60.0, 60.0)))


_REGISTRY: Dict[str, Callable[..., Any]] = {
    "linear": linear,
    "power_law": power_law,
    "saturating": saturating,
    "threshold": threshold,
}


def register(name: str, fn: Callable[..., Any], *, overwrite: bool = False):
    if name in _REGISTRY and not overwrite:
        raise KeyError(f"form already registered: {name}")
    _REGISTRY[name] = fn


def apply(name: str, x: Any, **params: Any):
    try:
        fn = _REGISTRY[name]
    except KeyError:
        raise KeyError(f"unknown form {name!r}; choose from {FORM_NAMES}") from None
    return fn(x, **params)


def available() -> tuple:
    return tuple(sorted(_REGISTRY))


__all__ = ["FORM_NAMES", "linear", "power_law", "saturating", "threshold",
           "register", "apply", "available"]
