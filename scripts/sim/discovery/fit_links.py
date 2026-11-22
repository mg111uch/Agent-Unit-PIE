"""Fit the first H08 link, emit code, register a candidate, add graph edges.

    conda run -n myenv python scripts/sim/discovery/fit_links.py --dry-run
    conda run -n myenv python scripts/sim/discovery/fit_links.py
    conda run -n myenv python scripts/sim/discovery/fit_links.py --json

Default writes `model_discovery/generated/<link>_v1.py`, a candidate in
`data/discovery/models.json`, and correlational graph edges. Nothing is
promoted: the H07 gate requires held-out evidence that thin links do not have.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.store import VaultStore  # noqa: E402
from modules.model_discovery import codegen, fit, validation_lab  # noqa: E402
from modules.model_discovery.graph import RelationshipGraph, seed_field_nodes  # noqa: E402
from modules.model_discovery.registry import ModelRegistry  # noqa: E402


def _metadata(report: Dict[str, Any], dataset: fit.Dataset,
              store: VaultStore) -> Dict[str, Any]:
    winner = report.get("winner") or {}
    loco = winner.get("loco") or {}
    confidence = (sum(r["target_confidence"] for r in dataset.rows) / len(dataset.rows)
                  if dataset.rows else None)
    assumptions = [
        "cross-sectional association only; no time ordering or natural experiment",
        "target is derived as industrial_units / population * 1000",
        "state-scope income is matched through the city's UA/state alias",
        "tier effects are fitting aids, not causal controls",
    ]
    limitations = [
        f"only {report.get('n_cities', 0)} cities have city-scope industrial_units",
        "leave-one-city-out is refused below 4 cities",
        "candidate is not promoted",
    ]
    return {"source_rows": [f"{r['city_id']}:{r.get('target_year') or 'na'}"
                            for r in dataset.rows],
            "truth_tier": report.get("truth"),
            "confidence": round(float(confidence), 4) if confidence is not None else None,
            "fit_error": {"in_sample_mae": (winner.get("in_sample") or {}).get("mae"),
                          "in_sample_mape": (winner.get("in_sample") or {}).get("mape"),
                          "holdout_mae": loco.get("mae") if loco.get("status") in ("ok", "partial") else None,
                          "kind": "in_sample" if loco.get("status") != "ok" else "loco"},
            "manifest_version": store.manifest_version(),
            "assumptions": assumptions, "limitations": limitations,
            "uncertainty": {"method": "ridge with tier effects" if winner.get("family") == "linear"
                            else "nonlinear least squares with tier effects",
                            "loco": loco, "noise": winner.get("noise")},
            "experiment_log_ids": []}


def _add_graph(graph: RelationshipGraph, report: Dict[str, Any],
               version: str) -> List[str]:
    seed_field_nodes(graph)
    link = report["link_id"]
    if graph.node(link) is None:
        graph.add_node(link, kind="variable", source="derived_h08",
                       unit=report.get("unit"), description=report.get("description"))
    added = []
    model_ref = f"{link}@{version}"
    for feature in report["features"]:
        existing = graph.edges(source=feature, target=link)
        if existing:
            continue
        graph.add_edge(feature, link, relation="correlates_with",
                       functional_form=(report.get("winner") or {}).get("form", "unknown"),
                       direction="unknown", evidence=[model_ref],
                       confidence=0.5, kind="correlational",
                       notes="H08 data-driven association; not causal")
        added.append(feature)
    return added


def run(store: Optional[VaultStore] = None, link: fit.LinkSpec = fit.FIRST_LINK, *,
        dry_run: bool = False, generated_dir: Optional[Path] = None,
        discovery_root: Optional[Path] = None, version: str = "v1",
        min_cities: int = validation_lab.MIN_LOCO_CITIES) -> Dict[str, Any]:
    store = store or VaultStore()
    dataset = fit.load_dataset(store, link)
    report = fit.fit_link(dataset)
    report = validation_lab.select(report, dataset, min_cities=min_cities)
    report["kind"] = "data_driven" if report.get("winner") else "assumed"
    winner = report.get("winner")
    if winner is None:
        report["registered"] = False
        return report
    params = fit.deployable_params(dataset, winner["form"])
    defaults = fit.feature_defaults(dataset)
    metadata = _metadata(report, dataset, store)
    report["deployable_params"] = params
    report["metadata"] = metadata
    if dry_run:
        report["dry_run"] = True
        return report
    emitted = codegen.emit(link.link_id, winner["form"], params,
                           features=link.features, metadata=metadata,
                           defaults=defaults, version=version,
                           generated_dir=generated_dir)
    registry = ModelRegistry(root=discovery_root)
    registration = codegen.register_candidate(registry, report, emitted,
                                              version=version)
    graph = RelationshipGraph(root=discovery_root)
    added = _add_graph(graph, report, version)
    report.update({"emitted": emitted, "registration": registration,
                   "graph_edges_added": added,
                   "candidate_status": (registration.get("record") or {}).get("status")})
    return report


def _num(value: Optional[float]) -> str:
    return "—" if value is None else f"{value:.4g}"


def render(report: Dict[str, Any]) -> str:
    winner = report.get("winner") or {}
    loco = winner.get("loco") or {}
    coverage = report.get("coverage") or {}
    lines = [f"H08 LINK REPORT — {report['link_id']}",
             f"target: {report.get('target')} ({report.get('unit')})",
             f"features: {', '.join(report.get('features') or [])}",
             f"rows: {report.get('n_rows')} | cities: {report.get('n_cities')} | "
             f"truth: {report.get('truth')}",
             f"coverage: {json.dumps(coverage.get('missing') or {}, sort_keys=True)}",
             "",
             f"{'link':22} {'kind':12} {'truth':9} {'cities':>6} {'rows':>5} "
             f"{'form':12} {'in-sample MAE':>13} {'LOCO':>16}",
             "-" * 104]
    loco_text = (f"{loco.get('mae'):.4g}" if loco.get("status") in ("ok", "partial")
                 else f"refused ({report.get('n_cities')} < {validation_lab.MIN_LOCO_CITIES})")
    lines.append(f"{report['link_id']:22} {report.get('kind', '?'):12} "
                 f"{str(report.get('truth')):9} {report.get('n_cities', 0):>6} "
                 f"{report.get('n_rows', 0):>5} {winner.get('form', '—'):12} "
                 f"{_num((winner.get('in_sample') or {}).get('mae')):>13} {loco_text:>16}")
    lines += ["", "CANDIDATE FORMS"]
    for candidate in report.get("candidates") or []:
        in_sample = candidate.get("in_sample") or {}
        loco_row = candidate.get("loco") or {}
        lines.append(f"  {candidate['form']:12} {candidate.get('status', '?'):14} "
                     f"BIC {_num(candidate.get('bic')):>10} "
                     f"MAE {_num(in_sample.get('mae')):>10} "
                     f"LOCO {loco_row.get('status', '—')}")
    lines += ["", "FAMILIES"]
    for family, status in (report.get("families") or {}).items():
        lines.append(f"  {family:28} {status}")
    for ref in report.get("reference_candidates") or []:
        lines.append(f"  {ref['family']:28} {ref.get('status')} "
                     f"BIC {_num(ref.get('bic'))}")
    if winner:
        lines += ["", f"selected by: {report.get('selected_by')}",
                  f"validation: {report.get('validation_status')}",
                  f"equation: {winner.get('equation')}",
                  f"candidate status: {report.get('candidate_status', 'dry-run/not registered')}"]
        if report.get("emitted"):
            lines.append(f"emitted: {report['emitted'].get('relative')} "
                         f"({'written' if report['emitted'].get('written') else 'identical'})")
        if report.get("registration"):
            lines.append(f"registered: {report['registration'].get('registered')}")
        if report.get("graph_edges_added"):
            lines.append("graph edges added: " + ", ".join(report["graph_edges_added"]))
    for note in report.get("notes") or []:
        lines.append(f"note: {note}")
    lines.append(f"falsification: {(report.get('falsification') or {}).get('status')} "
                 f"({(report.get('falsification') or {}).get('reason')})")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=None, help="vault root (default data/vault)")
    ap.add_argument("--discovery-root", default=None)
    ap.add_argument("--generated-dir", default=None)
    ap.add_argument("--link", default=fit.FIRST_LINK.link_id)
    ap.add_argument("--version", default="v1")
    ap.add_argument("--min-cities", type=int, default=validation_lab.MIN_LOCO_CITIES)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    link = fit.LINK_CATALOG.get(args.link)
    if link is None:
        print(f"unknown link: {args.link}; choose {sorted(fit.LINK_CATALOG)}",
              file=sys.stderr)
        return 2
    report = run(VaultStore(args.root), link, dry_run=args.dry_run,
                 generated_dir=Path(args.generated_dir) if args.generated_dir else None,
                 discovery_root=Path(args.discovery_root) if args.discovery_root else None,
                 version=args.version, min_cities=args.min_cities)
    print(json.dumps(report, indent=1, default=str) if args.json else render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
