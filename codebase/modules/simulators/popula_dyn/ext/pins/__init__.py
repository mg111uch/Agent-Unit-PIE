"""Baseline pins (H26 task 1).

A pin is a baseline number that must not move silently. `baseline_pins.json`
holds one row per engine baseline: the 50-year urban multiple, the defaults
mode that reproduces it, and the gate stamp it was recorded under.

Two statuses matter:

* ``pinned``: the number is reproducible by the current code and a test
  recomputes it on every run;
* ``historical``: the number was recorded under an engine version that no
  longer exists, so it is kept for the record and is not recomputed.

A change that moves a ``pinned`` value fails `tests/test_baseline_stability.py`
until the pin file is updated *and* a matching `## <id>` section is added to
`system_devpt_reports/sim_twn/engine_changes.md` (what changed, before/after,
gate stamp before/after).

    from modules.simulators.popula_dyn.ext import pins
    pins.pinned()          # rows the test recomputes
    pins.history()         # every row, newest last
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

VERSION = "h26-v1"
PINS_PATH = Path(__file__).with_name("baseline_pins.json")
STATUSES = ("pinned", "historical", "retired")


def load(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return json.loads(Path(path or PINS_PATH).read_text())


def entries(path: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    return list(load(path).get("pins") or [])


def pinned(path: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    return [row for row in entries(path) if row.get("status") == "pinned"]


def history(path: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    return entries(path)


def gate_stamp(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return dict(load(path).get("gates") or {})


def compute(row: Dict[str, Any]) -> float:
    """Recompute one pin's multiple in the current engine."""
    from modules.simulators.popula_dyn.ext import packs
    from modules.simulators.popula_dyn.ext.aggregate import AggregateModel

    cfg, params = packs.build(str(row.get("pack") or "urban"),
                              defaults=str(row.get("defaults") or "sourced"))
    horizon = int(row.get("horizon") or 50)
    cfg["horizon_years"] = horizon
    cfg["record_every_years"] = horizon
    cfg["scenarios"] = 1
    if row.get("core"):
        from modules.simulators.popula_dyn.ext.core_v2 import model as core
        cfg = core.attach_start(cfg, str(row.get("region") or "IND"),
                                int(row.get("start_year") or 1970))
        cfg["core"] = str(row["core"])
        if row.get("core_v2_params"):
            cfg["core_v2_params"] = dict(row["core_v2_params"])
        if row.get("extensions"):
            from modules.simulators.popula_dyn.ext.core_v2 import extensions
            for name, values in dict(row["extensions"]).items():
                cfg = extensions.config_with(cfg, name, **dict(values))
    run = AggregateModel(cfg, params).run()
    return float(run["final_multiple"][0])


__all__ = ["PINS_PATH", "STATUSES", "VERSION", "compute", "entries",
           "gate_stamp", "history", "load", "pinned"]
