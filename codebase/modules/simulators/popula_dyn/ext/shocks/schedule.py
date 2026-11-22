"""Seeded exogenous shocks over the aggregate engine (H25 task 2).

A shock is a hit to one of five targets: `capital` (stock destruction),
`productivity` (log TFP), `demand`, `population` and `supply` (energy and
materials stocks). Each event records the episode class it was drawn from, so a
stressed run can be traced back to the library.

Two modes are supported; the default is `none`, which is a strict no-op (the
legacy pins reproduce the pre-H25 numbers):

* `draw` — per-scenario events drawn from a calibration block produced by
  `library.report()`. Frequency is episodes per country-year, depth and duration
  come from the empirical distributions, and the class mix sets which targets
  are hit. Same seed => same events.
* `fixed` — an explicit event list, used by tests and by replaying a known
  episode.

Transmission ratios (how much of the observed output loss reaches each target)
are hypotheses, not data; they are named here and reported with every run.

    from modules.simulators.popula_dyn.ext.shocks import schedule
    system = schedule.ShockSystem(config, n=128)
    system.apply(model, year)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

MODES = ("none", "draw", "fixed")
TARGETS = ("capital", "productivity", "demand", "population", "supply")
STOCK_TARGETS = ("capital", "population")
TRANSMISSION = {"capital": 1.0, "productivity": 0.5, "demand": 1.0,
                "population": 0.10, "supply": 0.50}
#: a class hits these targets; `crisis`/global add the two structural ones
BASE_TARGETS = ("capital", "productivity", "demand")
STRUCTURAL_TARGETS = BASE_TARGETS + ("population", "supply")
MAX_HIT = 0.95


def _targets_for(class_name: str, regime: str) -> Sequence[str]:
    if regime in ("global", "pandemic"):
        return STRUCTURAL_TARGETS
    return STRUCTURAL_TARGETS if class_name == "crisis" else BASE_TARGETS


class ShockSystem:
    def __init__(self, config: Mapping[str, Any], n: int):
        block = dict(config.get("shocks") or {})
        self.mode = str(block.get("mode", "none"))
        if self.mode not in MODES:
            raise ValueError(f"unknown shock mode {self.mode!r}; choose {MODES}")
        self.n = int(n)
        self.seed = int(block.get("seed", 0))
        self.regime = str(block.get("regime", "recession"))
        self.horizon = int(config.get("horizon_years", 50))
        self.hypothesis = dict(block.get("transmission") or TRANSMISSION)
        self.events: List[Dict[str, Any]] = []
        self.last_hit = np.full(self.n, -1, dtype=int)
        self.first_hit = np.full(self.n, -1, dtype=int)
        self.applied = 0
        if self.mode == "draw":
            self._draw(block)
        elif self.mode == "fixed":
            self._fixed(block)

    # --- construction ----------------------------------------------------
    def _fixed(self, block: Mapping[str, Any]) -> None:
        for i, item in enumerate(block.get("events") or []):
            magnitudes = dict(item.get("magnitudes") or {})
            unknown = set(magnitudes) - set(TARGETS)
            if unknown:
                raise ValueError(f"unknown shock target(s) {unknown}")
            self.events.append({
                "id": i, "start": int(item.get("start", item.get("year", 1))),
                "duration": max(1, int(item.get("duration", 1))),
                "class": str(item.get("class", "recession")),
                "scenarios": list(range(self.n)),
                "magnitudes": {k: float(np.clip(v, 0.0, MAX_HIT))
                               for k, v in magnitudes.items()},
                "source": str(item.get("source", "fixed")),
            })

    def _draw(self, block: Mapping[str, Any]) -> None:
        calib = dict(block.get("calibration") or {})
        depths = [float(d) for d in calib.get("depths") or [] if d > 0]
        durations = [int(d) for d in calib.get("durations") or [] if d > 0]
        if not depths or not durations:
            return  # an empty library produces an empty schedule, not an error
        rate = float(calib.get("rate") or 0.0)
        mix = dict(calib.get("class_mix") or {})
        classes = [k for k, v in mix.items() if v > 0] or ["recession"]
        weights = np.asarray([mix.get(k, 1) for k in classes], dtype=float)
        weights = weights / max(weights.sum(), 1e-12)
        rng = np.random.default_rng(self.seed)
        event_id = 0
        for scenario in range(self.n):
            count = int(rng.poisson(max(rate, 0.0) * self.horizon))
            for _ in range(count):
                start = int(rng.integers(1, max(2, self.horizon)))
                duration = int(rng.choice(durations))
                duration = max(1, min(duration, self.horizon - start + 1))
                class_name = str(rng.choice(classes, p=weights))
                depth = float(rng.choice(depths))
                targets = _targets_for(class_name, self.regime)
                self.events.append({
                    "id": event_id, "start": start, "duration": duration,
                    "class": class_name, "scenarios": [scenario],
                    "magnitudes": {t: float(min(MAX_HIT,
                                                  depth * float(self.hypothesis.get(t, 0.0))))
                                   for t in targets},
                    "source": f"library:{self.regime}:{class_name}",
                })
                event_id += 1

    # --- application -----------------------------------------------------
    def apply(self, model: Any, t: int) -> None:
        if self.mode == "none" or not self.events:
            return
        for event in self.events:
            if not event["start"] <= t < event["start"] + event["duration"]:
                continue
            first = t == event["start"]
            for target, magnitude in event["magnitudes"].items():
                if target in STOCK_TARGETS and not first:
                    continue
                self._hit(model, target, magnitude, event["scenarios"])
            idx = np.asarray(event["scenarios"], dtype=int)
            self.last_hit[idx] = t
            self.first_hit[idx] = np.where(self.first_hit[idx] < 0, t,
                                           self.first_hit[idx])
            self.applied += 1

    @staticmethod
    def _hit(model: Any, target: str, magnitude: float, idx: Sequence[int]) -> None:
        keep = 1.0 - float(magnitude)
        if target == "capital":
            model.state["capital"][idx] *= keep
            if hasattr(model, "legacy"):
                # the transformation engine recomputes the aggregate stock from
                # its buckets, so a persistent capital hit must resize them all
                for name in model.legacy:
                    if name != "energy":
                        model.legacy[name][idx] *= keep
                        model.futuristic[name][idx] *= keep
        elif target == "productivity":
            model.productivity.log_tfp[idx] -= float(magnitude)
        elif target == "demand":
            model.demand[idx] *= keep
        elif target == "population":
            model.population[idx] *= keep
        elif target == "supply":
            for name in ("energy", "materials"):
                if name in model.state:
                    model.state[name][idx] *= keep
            if hasattr(model, "legacy"):
                model.legacy["energy"][idx] *= keep
                model.futuristic["energy"][idx] *= keep

    def describe(self) -> Dict[str, Any]:
        by_target: Dict[str, int] = {}
        by_class: Dict[str, int] = {}
        for event in self.events:
            by_class[event["class"]] = by_class.get(event["class"], 0) + 1
            for target in event["magnitudes"]:
                by_target[target] = by_target.get(target, 0) + 1
        shocked = int(np.sum(self.last_hit >= 0))
        return {
            "mode": self.mode, "seed": self.seed, "regime": self.regime,
            "horizon": self.horizon, "events": len(self.events),
            "scenarios_shocked": shocked,
            "share_scenarios_shocked": round(shocked / max(self.n, 1), 4),
            "by_target": by_target, "by_class": by_class,
            "mean_events_per_scenario": round(
                len(self.events) / max(self.n, 1), 4),
            "transmission": dict(self.hypothesis),
            "transmission_note": ("target shares of the observed output-loss "
                                  "depth are hypotheses; frequency and depth "
                                  "are observed"),
            "last_hit": self.last_hit.tolist(),
            "first_hit": self.first_hit.tolist(),
        }


__all__ = ["MODES", "STOCK_TARGETS", "TARGETS", "TRANSMISSION", "ShockSystem"]
