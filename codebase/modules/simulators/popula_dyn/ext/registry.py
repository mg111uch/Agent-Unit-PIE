"""Parameter registry loader and enforcement (H14).

`params/registry.json` is the single list of engine, pack, mechanism,
fertility and futuristic parameters. Any parameter name that is not in the
registry is rejected by the engine and the scenario runner, so a new knob
cannot enter silently. Registry entries carry unit, widened range, source
(`unsourced` unless a fetched document is recorded) and a rationale.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional

REGISTRY_PATH = Path(__file__).with_name("params") / "registry.json"
STRUCTURAL_KEYS = {"meta", "constraints", "params", "population", "scoring",
                   "sampling", "ranges", "horizon_years", "record_every_years",
                   "ces_weights", "scenarios", "seed", "method", "n",
                   "mechanisms", "governance"}


def load(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return json.loads(Path(path or REGISTRY_PATH).read_text())


def parameters(path: Optional[str | Path] = None) -> Dict[str, Dict[str, Any]]:
    return load(path).get("parameters") or {}


def entry(name: str, path: Optional[str | Path] = None) -> Dict[str, Any]:
    params = parameters(path)
    if name not in params:
        raise KeyError(f"parameter {name!r} is not in the registry")
    return params[name]


def source_ranges(path: Optional[str | Path] = None) -> Dict[str, list]:
    """Only parameters with a recorded source and a source-based range."""
    return {n: e["source_range"] for n, e in parameters(path).items()
            if e.get("source") != "unsourced" and e.get("source_range")}


def widened_ranges(path: Optional[str | Path] = None) -> Dict[str, list]:
    return {n: e["range"] for n, e in parameters(path).items()
            if e.get("range")}


def unsourced(path: Optional[str | Path] = None) -> list:
    return sorted(n for n, e in parameters(path).items()
                  if e.get("source") == "unsourced")


def validate_names(names: Iterable[str],
                   path: Optional[str | Path] = None) -> None:
    known = set(parameters(path))
    unknown = sorted(set(names) - known)
    if unknown:
        raise KeyError(f"parameter(s) missing from registry: {unknown}")


def validate_config(config: Mapping[str, Any],
                    path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Reject unknown parameters/ranges/mechanisms; return the registry entry map."""
    params = parameters(path)
    used = set((config.get("params") or {}))
    used |= set((config.get("ranges") or {}))
    used |= set(config.get("population") or {})
    used |= set((config.get("futuristic") or {}))
    unknown = [k for k in sorted(used)
               if k not in params and k not in STRUCTURAL_KEYS]
    if unknown:
        raise KeyError(f"config uses parameter(s) missing from registry: {unknown}")
    for name in sorted(used & set(params)):
        if name in (config.get("ranges") or {}):
            lo, hi = config["ranges"][name]
            if lo is None or hi is None:
                raise ValueError(f"registry range for {name} is not sampled")
    mechanisms = (config.get("population") or {}).get("mechanisms")
    if mechanisms is not None:
        from modules.simulators.popula_dyn.ext import population
        population.validate(mechanisms)
    return params


def report(path: Optional[str | Path] = None) -> Dict[str, Any]:
    params = parameters(path)
    total = len(params)
    missing = unsourced(path)
    return {"total": total, "unsourced": len(missing),
            "sourced": total - len(missing),
            "share_unsourced": round(len(missing) / total, 4) if total else None,
            "unsourced_names": missing}
