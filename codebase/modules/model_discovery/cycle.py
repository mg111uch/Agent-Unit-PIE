"""One continuous-discovery cycle over a failed Delhi population backcast (H12).

The cycle is deliberately small and real:

1. build      -- take the failed 2001 cutoff from `backcast`;
2. simulate   -- fit every H08 form on 1981-1991 and predict 2001;
3. compare    -- the best form must beat the incumbent constant-growth model;
4. locate     -- record the incumbent failure and the candidate;
5. propose    -- open a hypothesis in the H07 lab;
6. independent-- refit on 1981-2001 and predict 2011, which was never used to
                 select the form;
7. promote    -- emit H08 code, register, validate, then run the H07 gate.

Nothing is promoted unless the independent stage validated the candidate. The
cycle result is plain JSON so it can be stored and re-read.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.model_discovery import (backcast, codegen, fit, holdout,
                                     hypotheses, mechanisms, promotion,
                                     registry)
from modules.model_discovery.graph import RelationshipGraph
from modules.data_vault.store import VaultStore

VERSION = "discovery-cycle-v1"
MODEL_ID = "population_trend"
GROUP_ID = "population_backcast_2011"
HELDOUT_GROUP_ID = "heldout_outcome_gaps"
HELDOUT_MAPE = 0.25
CANDIDATE_FORMS = ("linear", "log_log", "saturating", "threshold")
INCUMBENT = "log_log"
INDEPENDENT_MAPE_MAX = 0.10


def _dataset(rows: List[Dict[str, Any]], link: fit.LinkSpec) -> fit.Dataset:
    return fit.dataset_from_rows(link, [
        {"city_id": backcast.CITY, "tier": "tier_1",
         "target": r["value"], "target_truth": r["truth"],
         "features": [float(r["year"])]} for r in rows])


def _error(y: Any, pred: Any) -> Dict[str, Any]:
    return fit.metrics(np.asarray(y, float), np.asarray(pred, float))


def build(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    report = ctx.get("backcast") or backcast.run()
    failed = [f for f in backcast.failures(report) if f["field"] == "population"]
    if not failed:
        raise RuntimeError("no population backcast failure to explain")
    failure = failed[0]
    cutoff = (failure.get("cutoffs") or [failure["window"][1]])[-1]
    rows = [r for r in backcast.series_rows(backcast.CITY, "population")
            if r["truth"] == "observed"]
    train = [r for r in rows if r["year"] <= 1991]
    validation = [r for r in rows if 1991 < r["year"] <= cutoff]
    independent = [r for r in rows if r["year"] > cutoff]
    if not (train and validation and independent):
        raise RuntimeError("population series too short for a rolling cycle")
    return {"failure": failure, "cutoff": cutoff,
            "train_years": [r["year"] for r in train],
            "validation_years": [r["year"] for r in validation],
            "independent_years": [r["year"] for r in independent],
            "train": train, "validation": validation,
            "independent": independent}


def simulate(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    built = ctx["build"]
    link = fit.LinkSpec(MODEL_ID, "population", ("year",),
                        unit="people", truth="derived")
    train = _dataset(built["train"], link)
    validation = _dataset(built["validation"], link)
    candidates = []
    for form in CANDIDATE_FORMS:
        try:
            params = mechanisms.fit_form(form, train.X, train.y)
            pred = mechanisms.predict_form(form, validation.X, params)
        except mechanisms.MechanismError as exc:
            candidates.append({"form": form, "status": "not_applicable",
                               "reason": str(exc)})
            continue
        candidates.append({"form": form, "status": "fitted",
                           "params": params,
                           "predicted": [float(v) for v in np.atleast_1d(pred)],
                           "error": _error(validation.y, pred)})
    return {"candidates": candidates,
            "validation_year": built["validation_years"][-1]}


def compare(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    simulated = ctx["simulate"]
    fitted = [c for c in simulated["candidates"] if c["status"] == "fitted"]
    incumbent = next((c for c in fitted if c["form"] == INCUMBENT), None)
    rivals = [c for c in fitted if c["form"] != INCUMBENT]
    best = min(rivals, key=lambda c: (c["error"]["mape"], c["error"]["mae"])) \
        if rivals else None
    if best is not None:
        # Prefer the simplest form whose validation error is within one
        # percentage point of the best; two-point fits can overfit.
        close = [c for c in rivals
                 if c["error"]["mape"] <= best["error"]["mape"] + 0.01]
        best = min(close, key=lambda c: (mechanisms.complexity(c["form"], 1),
                                         c["error"]["mape"]))
    beats = bool(best and incumbent and
                 best["error"]["mape"] < incumbent["error"]["mape"])
    failures = [{"kind": "backcast_failure",
                 "field": "population", "cutoff": ctx["build"]["cutoff"],
                 "incumbent_mape": (incumbent or {}).get("error", {}).get("mape"),
                 "candidate_form": (best or {}).get("form")}]
    return {"failures": failures, "best": best, "incumbent": incumbent,
            "beats_incumbent": beats}


def locate_failures(ctx: Mapping[str, Any]) -> List[Dict[str, Any]]:
    return list((ctx.get("compare") or {}).get("failures") or [])


def _heldout_hypotheses() -> List[str]:
    """Open one hypothesis per outcome link whose LOCO error is large."""
    report = holdout.run()
    lab = hypotheses.HypothesisLab()
    if lab.group(HELDOUT_GROUP_ID) is None:
        lab.create_group(
            HELDOUT_GROUP_ID,
            "Which city-level mechanisms are missing when aggregate outcomes "
            "fail leave-one-city-out prediction?",
            description="H12 held-out tier check; open hypotheses, no candidate "
                        "has been promoted from them yet.",
            origin="H12_discovery_cycle")
    ids = []
    for link_id, entry in (report.get("outcome_links") or {}).items():
        loco = entry.get("loco") or {}
        mape = loco.get("mape")
        if entry.get("loco_status") != "ok" or mape is None \
                or mape < HELDOUT_MAPE:
            continue
        statement = (f"{link_id} LOCO MAPE {mape:.1%} is too high for a "
                     "city-level association; a missing mechanism is likely.")
        existing = [h for h in lab.records(group_id=HELDOUT_GROUP_ID)
                    if h["statement"] == statement]
        record = existing[0] if existing else lab.add(
            statement, group_id=HELDOUT_GROUP_ID,
            origin="H12_discovery_cycle",
            evidence=[f"LOCO MAPE {mape:.1%}",
                      f"tiers {sorted(entry.get('per_tier') or {})}"])
        ids.append(record["id"])
    return ids


def propose(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    compared = ctx["compare"]
    best = compared.get("best") or {}
    if not best:
        raise RuntimeError("no candidate form to propose")
    lab = hypotheses.HypothesisLab()
    if lab.group(GROUP_ID) is None:
        lab.create_group(
            GROUP_ID,
            "Why does the constant-growth Delhi population backcast overshoot "
            "after 2001, and does an additive trend explain 2011 better?",
            description="H12 rolling-origin failure; 2011 is held out.",
            origin="H12_discovery_cycle")
    statement = (f"Delhi population {best['form']} trend fitted to 1981-1991 "
                 f"predicts 2001 and 2011 better than constant growth.")
    existing = [h for h in lab.records(group_id=GROUP_ID)
                if h["statement"] == statement]
    hypothesis = existing[0] if existing else lab.add(
        statement, group_id=GROUP_ID, linked_model=f"{MODEL_ID}@v1",
        origin="H12_discovery_cycle",
        evidence=[f"validation MAPE {best['error']['mape']}"])
    return {"hypothesis_id": hypothesis["id"], "form": best["form"],
            "params": best["params"], "validation_error": best["error"],
            "heldout_hypothesis_ids": _heldout_hypotheses()}


def test_independent(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    built, proposed = ctx["build"], ctx["propose"]
    link = fit.LinkSpec(MODEL_ID, "population", ("year",),
                        unit="people", truth="derived")
    # Refit without the independent year, then score it once.
    train = _dataset(built["train"] + built["validation"], link)
    test = _dataset(built["independent"], link)
    params = mechanisms.fit_form(proposed["form"], train.X, train.y)
    pred = mechanisms.predict_form(proposed["form"], test.X, params)
    error = _error(test.y, pred)
    inc_params = mechanisms.fit_form(INCUMBENT, train.X, train.y)
    inc_pred = mechanisms.predict_form(INCUMBENT, test.X, inc_params)
    incumbent_error = _error(test.y, inc_pred)
    validated = bool(error["mape"] is not None
                     and error["mape"] <= INDEPENDENT_MAPE_MAX
                     and incumbent_error["mape"] is not None
                     and error["mape"] < incumbent_error["mape"])
    return {"validated": validated, "form": proposed["form"],
            "params": params, "predicted": [float(v) for v in np.atleast_1d(pred)],
            "independent_error": error, "incumbent_error": incumbent_error,
            "independent_years": built["independent_years"],
            "threshold_mape": INDEPENDENT_MAPE_MAX}


def _mark(ctx: Mapping[str, Any], status: str, evidence: str) -> None:
    hypothesis_id = (ctx.get("propose") or {}).get("hypothesis_id")
    if not hypothesis_id:
        return
    lab = hypotheses.HypothesisLab()
    record = lab.get(hypothesis_id)
    if record is not None and record.get("status") == "open":
        lab.set_status(hypothesis_id, status, evidence=[evidence],
                       note="H12 discovery cycle", origin="H12_discovery_cycle")


def _graph(version: str) -> None:
    """Record the time-trend model as a correlational graph edge, once."""
    graph = RelationshipGraph()
    for name, unit, description in (
            ("year", "calendar year", "time index used by the backcast"),
            (MODEL_ID, "people", "rolling-origin population trend")):
        if graph.node(name) is None:
            graph.add_node(name, kind="variable", source="derived_h12",
                           unit=unit, description=description)
    if not graph.edges(source="year", target=MODEL_ID):
        graph.add_edge("year", MODEL_ID, relation="correlates_with",
                       functional_form="linear", direction="unknown",
                       evidence=[f"{MODEL_ID}@{version}"], confidence=0.5,
                       kind="correlational",
                       notes="H12 rolling-origin trend; descriptive, not causal")


def promote(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    tested = ctx["test_independent"]
    reg = registry.ModelRegistry()
    current = reg.current(MODEL_ID)
    if current is not None:
        _graph(current["version"])
        _mark(ctx, "supported",
              f"{MODEL_ID}@{current['version']} is already promoted")
        return {"promote": False, "reason":
                f"{MODEL_ID}@{current['version']} is already promoted; "
                "registry versions are never overwritten"}
    version = codegen.next_version(MODEL_ID)
    train = ctx["build"]["train"] + ctx["build"]["validation"]
    metadata = {
        "source_rows": [f"{backcast.CITY}:{r['year']}" for r in train],
        "truth_tier": "observed",
        "manifest_version": VaultStore().manifest_version(),
        "fit_error": {"holdout_mae": tested["independent_error"]["mae"],
                      "holdout_mape": tested["independent_error"]["mape"],
                      "kind": "rolling_origin"},
        "uncertainty": {"method": "OLS trend refit before the independent year",
                        "incumbent_error": tested["incumbent_error"]},
        "assumptions": [
            "constant additive population trend fitted to census years only",
            "2011 is held out; 2012+ official projections are not used for fitting",
            "a time trend is descriptive, not a causal mechanism",
        ],
        "limitations": [
            "three training points before the independent year",
            "one independent year; this is a weak but honest holdout",
            "does not explain why growth slowed",
        ],
        "experiment_log_ids": [],
    }
    emitted = codegen.emit(MODEL_ID, tested["form"], tested["params"],
                           features=("year",), metadata=metadata,
                           defaults={}, version=version)
    report = {"link_id": MODEL_ID, "n_rows": len(train),
              "cities": [backcast.CITY], "validation_status":
              "rolling_origin", "selected_by": "independent_mape",
              "winner": {"form": tested["form"], "loco": None}}
    registration = codegen.register_candidate(reg, report, emitted,
                                              version=version)
    if not registration.get("registered"):
        return {"promote": False, "reason": registration.get("reason"),
                "registration": registration}
    _graph(version)
    if not tested.get("validated"):
        _mark(ctx, "inconclusive",
              f"independent MAPE {tested['independent_error'].get('mape')}")
        return {"promote": False, "reason":
                "independent test did not validate the candidate",
                "registration": registration}
    reg.validate(MODEL_ID, version, reason="H12 independent 2011 test",
                 experiment_log_ids=[])
    candidate = reg.record(MODEL_ID, version)
    incumbent = {"model_id": "backcast_constant_growth",
                 "version": "assumed",
                 "holdout_mae": tested["incumbent_error"]["mae"]}
    decision = promotion.promote_if_allowed(
        reg, candidate, incumbent,
        falsification=promotion.not_applicable(
            "data-only trend has no simulation levers"),
        reason="H12: additive trend beats constant growth on 2011")
    decision.setdefault("reason", "H07 gate approved the promotion")
    _mark(ctx, "supported" if decision.get("promote") else "inconclusive",
          f"independent MAPE {tested['independent_error'].get('mape')}, "
          f"gate promote={decision.get('promote')}")
    return {**decision, "emitted": emitted, "registration": registration,
            "model_id": MODEL_ID, "version": version}


def run_cycle(backcast_report: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    from modules.model_discovery.loop import DiscoveryLoop

    loop = DiscoveryLoop({
        "build": build, "simulate": simulate, "compare": compare,
        "locate_failures": locate_failures, "propose": propose,
        "test_independent": test_independent, "promote": promote,
    })
    result = loop.run({"backcast": dict(backcast_report or backcast.run())})
    out = result.to_dict()
    out.update({"version": VERSION, "model_id": MODEL_ID,
                "hypothesis_id": ((result.context.get("propose") or {})
                                  .get("hypothesis_id")),
                "heldout_hypothesis_ids": ((result.context.get("propose") or {})
                                           .get("heldout_hypothesis_ids") or []),
                "promoted": result.promoted,
                "validated_on_independent": result.validated_on_independent})
    return out


__all__ = ["VERSION", "MODEL_ID", "CANDIDATE_FORMS", "build", "simulate",
           "compare", "locate_failures", "propose", "test_independent",
           "promote", "run_cycle"]
