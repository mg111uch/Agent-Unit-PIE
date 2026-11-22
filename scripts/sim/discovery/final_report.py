"""Consolidated H12 report.

    conda run -n myenv python scripts/sim/discovery/final_report.py
    conda run -n myenv python scripts/sim/discovery/final_report.py --run-id <id> --json
    conda run -n myenv python scripts/sim/discovery/final_report.py --out data/reports/final_report.json

One page for: per-dimension welfare, dual-target flags, binder sequence, claim
tier, data-driven versus assumed links, and the Delhi backcast/held-out errors.
Welfare is `MECHANISTIC_SCENARIO`; backcast numbers are `DATA_VALIDATION` and
never become anchors.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.model_discovery import (backcast, holdout, registry as registry_mod,
                                     reproducibility)  # noqa: E402
from modules.model_discovery.graph import RelationshipGraph  # noqa: E402


def _load(path: str) -> Optional[Dict[str, Any]]:
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / target
    return json.loads(target.read_text()) if target.is_file() else None


def newest_delhi_run() -> str:
    for run_id in run_store.list_runs():
        try:
            config = json.loads(
                (run_store.load_run(run_id).directory / "config.json").read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            continue
        if config.get("city") in ("delhi", "delhi_ua"):
            return run_id
    return reproducibility.DEFAULT_RUN


def _link_table() -> List[Dict[str, Any]]:
    graph = RelationshipGraph()
    reg = registry_mod.ModelRegistry()
    rows = []
    for edge in graph.edges():
        evidence = list(edge.get("evidence") or [])
        models = []
        for ref in evidence:
            model_id, _, version = str(ref).partition("@")
            record = reg.record(model_id, version or None)
            if record is not None:
                models.append({"model_id": model_id,
                               "version": record["version"],
                               "status": record["status"],
                               "validation": (record.get("validation_set") or {}
                                              ).get("status"),
                               "error": record.get("prediction_error")})
        forms = [m for m in models if m.get("error")]
        rows.append({
            "source": edge.get("source"), "target": edge.get("target"),
            "relation": edge.get("relation"),
            "functional_form": edge.get("functional_form"),
            "kind": edge.get("kind"), "confidence": edge.get("confidence"),
            "evidence": evidence,
            "classification": "data_driven" if forms else "assumed",
            "models": models,
        })
    return rows


def _assumed_links() -> List[Dict[str, Any]]:
    """Scenario assumptions that are not fitted edges in the graph."""
    from modules.simulators.popula_dyn.ext import population

    path = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
            / "ext" / "params" / "model_city.json")
    cfg = json.loads(path.read_text())
    rows = []
    for name in (cfg.get("population") or {}).get("mechanisms") or []:
        rows.append({
            "source": "population", "target": "fertility_multiplier",
            "relation": "modifies", "functional_form": "mechanism",
            "kind": "assumed", "confidence": None, "evidence": ["H03 config"],
            "classification": "assumed",
            "tag": (population.MECHANISMS.get(name) or {}).get("tag", "assumed"),
            "mechanism": name,
            "models": [],
        })
    return rows


def _backcast_rows(report: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not report:
        return []
    rows = []
    for field, body in (report.get("fields") or {}).items():
        for seg in body.get("segments") or []:
            err = seg.get("scored_error") or {}
            rows.append({"field": field, "window": seg.get("window"),
                         "truth": seg.get("scored_truth"),
                         "n": err.get("n"), "mae": err.get("mae"),
                         "mape": err.get("mape"), "bias": err.get("bias"),
                         "verdict": seg.get("verdict")})
    return rows


def _holdout_rows(report: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not report:
        return []
    rows = []
    for table in ("fitted_links", "outcome_links"):
        for name, entry in (report.get(table) or {}).items():
            loco = entry.get("loco") or {}
            rows.append({"link": name, "table": table,
                         "form": entry.get("form"),
                         "status": entry.get("loco_status"),
                         "mae": loco.get("mae"), "mape": loco.get("mape"),
                         "per_tier": entry.get("per_tier") or {}})
    return rows


def _gates_section(report: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return {"stamp": (report or {}).get("stamp"),
            "headline": (report or {}).get("headline"),
            "rows": [{"name": r.get("name"), "title": r.get("title"),
                      "status": r.get("status"), "metric": r.get("metric"),
                      "detail": r.get("detail")}
                     for r in (report or {}).get("rows") or []],
            "label": "MECHANISTIC_SCENARIO"}


def build(run_id: str, *, backcast_report: Optional[Dict[str, Any]] = None,
          holdout_report: Optional[Dict[str, Any]] = None,
          gates_report: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    outputs = run_store.load_outputs(run_id) or {}
    summary = outputs.get("summary") or {}
    regraded = reproducibility.regrade(run_id)
    config = json.loads(
        (run_store.load_run(run_id).directory / "config.json").read_text())
    rows = summary.get("rows") or []
    return {
        "version": "final-report-v1",
        "run_id": run_id,
        "city": config.get("city"),
        "policy": summary.get("policy") or (config.get("policy") or {}).get("name"),
        "dual_target": {
            "final_multiple": summary.get("final_multiple"),
            "sustainable": summary.get("sustainable"),
            "dual_pass_100x": summary.get("dual_pass_100x"),
            "dual_pass_1000x": summary.get("dual_pass_1000x"),
        },
        "binder_sequence": [
            {"year": r.get("year"), "binder": r.get("binder")} for r in rows],
        "welfare": {
            "dimensions": regraded.get("dimensions"),
            "claim_strength": regraded.get("claim_strength"),
            "claims": regraded.get("claims"),
            "source": regraded.get("source"),
            "label": "MECHANISTIC_SCENARIO",
        },
        "links": _link_table() + _assumed_links(),
        "backcast": {
            "label": "DATA_VALIDATION",
            "window_requested": list(backcast.WINDOW_REQUESTED),
            "summary": (backcast_report or {}).get("summary"),
            "rows": _backcast_rows(backcast_report),
            "failures": backcast.failures(backcast_report or {}),
        },
        "holdout": {
            "minimum_loco_cities": (holdout_report or {}).get(
                "minimum_loco_cities"),
            "rows": _holdout_rows(holdout_report),
        },
        "gates": _gates_section(gates_report),
        "open_items": [
            "Delhi population backcast over-predicts after 2001; the cause of "
            "slower growth is not identified.",
            "LOCO for the fitted firms link is refused (two cities).",
            "PM2.5 and municipal budget are missing in every tier.",
            "Six carried fields from MERGE_PROCEDURE.md are still unmapped.",
        ],
    }


def render(report: Dict[str, Any]) -> str:
    dual = report["dual_target"]
    lines = [f"FINAL REPORT — {report['city']} ({report['policy']}), "
             f"run {report['run_id']}", "",
             f"dual target: {dual['final_multiple']:.1f}x | sustainable "
             f"{dual['sustainable']} | 100x {dual['dual_pass_100x']} | "
             f"1000x {dual['dual_pass_1000x']}",
             "binder: " + " -> ".join(
                 f"{r['year']}:{r['binder']}" for r in report["binder_sequence"]),
             f"claim tier: {', '.join(report['welfare']['claim_strength'] or [])}",
             "", "WELFARE (MECHANISTIC_SCENARIO)"]
    for name, row in (report["welfare"]["dimensions"] or {}).items():
        lines.append(f"  {name:20} {row['start']:.3f} -> {row['end']:.3f} "
                     f"({row['change']:+.3f})")
    lines += ["", f"LINKS ({len(report['links'])})"]
    for link in report["links"]:
        label = (f"{link['source']} -> {link['target']} "
                 f"[{link['kind']}, {link['classification']}]")
        if link.get("mechanism"):
            label += f" ({link['mechanism']})"
        lines.append(f"  {label}")
    lines += ["", "BACKCAST (DATA_VALIDATION)"]
    for row in report["backcast"]["rows"]:
        mape = "—" if row["mape"] is None else f"{row['mape']:.1%}"
        lines.append(f"  {row['field']:30} {row['window']} {row['truth']:9} "
                     f"n={row['n']:<3} MAPE {mape:>7}  {row['verdict']}")
    lines += ["", "HELD-OUT CITIES"]
    for row in report["holdout"]["rows"]:
        mape = "—" if row["mape"] is None else f"{row['mape']:.1%}"
        lines.append(f"  {row['link']:28} {row['status']:>9} MAPE {mape}")
    stamp = (report.get("gates") or {}).get("stamp") or {}
    lines += ["", f"STYLIZED-FACT GATES (MECHANISTIC_SCENARIO): "
                  f"{stamp.get('gates_passed', 'not run')} passed"]
    for row in (report.get("gates") or {}).get("rows") or []:
        lines.append(f"  {row['name']:3} {row['status']:11} {row['title']}")
    lines += ["", "OPEN ITEMS"]
    lines += [f"  - {item}" for item in report["open_items"]]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--backcast", default="data/reports/backcast.json")
    ap.add_argument("--holdout", default="data/reports/holdout.json")
    ap.add_argument("--gates", default="data/reports/gates.json")
    ap.add_argument("--out", default="data/reports/final_report.json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    run_id = args.run_id or newest_delhi_run()
    report = build(run_id, backcast_report=_load(args.backcast),
                   holdout_report=_load(args.holdout),
                   gates_report=_load(args.gates))
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(report, indent=1) if args.json else render(report))
    if not args.json:
        print(f"\nstored: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
