"""Run the H20 stylized-fact gates and write the gate report.

    conda run -n myenv python scripts/sim/engine/run_gates.py
    conda run -n myenv python scripts/sim/engine/run_gates.py --json

Gates run offline against the vault snapshots and `data/country_accounts.db`.
Every gate cites manifest ids and records its train/test split. The report is
`data/reports/gates.json`; non-passing gates are merged into
`data/reports/model_gaps.json` with a suspected mechanism (never tuned).

The headline restates the H18 100x/1000x and dual-pass results with the gate
stamp, so no conclusion is read without its pass count.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import ledger, run_all  # noqa: E402

OUT = ROOT / "data" / "reports" / "gates.json"
GAPS = ROOT / "data" / "reports" / "model_gaps.json"
H18 = ROOT / "data" / "reports" / "h18_sourcing.json"
H25 = ROOT / "data" / "reports" / "h25_shocks.json"
LEDGER = ROOT / "data" / "reports" / "data_use_ledger.json"

SURVIVES = {
    "growth_frontier": "G1 passes: the urban pack's 20/30/50-year multiples sit "
                       "inside the held-out country band.",
    "100x": "100x remains a scenario proportion, not a forecast: 75.6% reach "
            "under widened draws, 24.1% under sourced ranges.",
    "1000x": "1000x does not survive the sourced ranges: 1.25% widened, 0.0% "
             "hybrid.",
    "dual_pass": "dual pass is 52.8% widened and 19.1% hybrid; both are "
                 "MECHANISTIC_SCENARIO.",
    "materials": "the closed-loop materials claim is not supported by an "
                 "observed recycling series (0.998 required vs 1.3-32.7% "
                 "observed).",
}


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text()) if path.is_file() else {}


def headline(stamp: Dict[str, Any]) -> Dict[str, Any]:
    h18 = _load(H18)
    h25 = _load(H25)
    att = h18.get("attainability") or {}
    rows: List[Dict[str, Any]] = []
    for name in ("all_widened", "hybrid"):
        body = att.get(name) or {}
        rows.append({"parameter_set": name,
                     "reach_100x": body.get("reach_100x"),
                     "reach_1000x": body.get("reach_1000x"),
                     "dual_pass_100x": body.get("dual_pass_100x"),
                     "dual_pass_1000x": body.get("dual_pass_1000x"),
                     "median_multiple": body.get("median_multiple")})
    shock_rows: List[Dict[str, Any]] = []
    for label, regimes in (h25.get("attainability") or {}).items():
        for regime, body in regimes.items():
            shock_rows.append({
                "parameter_set": label, "regime": regime,
                "reach_100x": body.get("reach_100x"),
                "reach_1000x": body.get("reach_1000x"),
                "dual_pass_100x": body.get("dual_pass_100x"),
                "dual_pass_1000x": body.get("dual_pass_1000x"),
                "median_multiple": body.get("median_multiple"),
                "recovery_median_years": (body.get("recovery") or {})
                .get("median_years")})
    survives = dict(SURVIVES)
    current = next((r for r in shock_rows
                    if r["parameter_set"] == "hybrid"
                    and r["regime"] == "recession"), None)
    if current:
        survives["100x"] = (
            f"100x under recession shocks: {current['dual_pass_100x']:.1%} "
            "dual pass (hybrid, current defaults)")
        survives["1000x"] = (
            f"1000x under recession shocks: "
            f"{current['dual_pass_1000x']:.1%} dual pass (hybrid)")
        survives["dual_pass"] = (
            f"dual pass under recession shocks: "
            f"{current['dual_pass_100x']:.1%} at 100x, "
            f"{current['dual_pass_1000x']:.1%} at 1000x (hybrid)")
    dist = stamp.get("distribution") or {}
    return {"label": "MECHANISTIC_SCENARIO", "gates_passed": stamp["gates_passed"],
            "expected_passes": dist.get("expected_passes"),
            "pass_range": dist.get("range"),
            "attainability": rows,
            "shock_adjusted": shock_rows,
            "shock_source": ("data/reports/h25_shocks.json" if shock_rows
                             else None),
            "shock_governors": (h25.get("governors") or {}).get("governors"),
            "required_recycling_widened": att.get("required_recycling_widened"),
            "survives": survives,
            "note": ("the stamp travels with every headline number; a failing "
                     "gate weakens that number, it does not delete it"),
            "stale": True,
            "stale_reason": ("the H18 rows above the shock block are the H18 "
                             "run under the pre-H21 pack defaults and index "
                             "units; the H25 shock rows are current and must "
                             "be quoted instead"),
            "gates_version": stamp.get("version")}


def _seed_distribution() -> Dict[str, Any] | None:
    """H82 seed-set study annotation (reporting only): expected passes +
    range over seeds from data/reports/h82_seed_stability.json, when present.
    The single-run stamp stays the operative record; this says how much it
    wobbles (only G2/G10 consume RNG; G10 pass-rate 0.20, G2 0.0 at study)."""
    path = ROOT / "data/reports/h82_seed_stability.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    base = doc.get("baseline_stamp") or {}
    stoch = {g: (doc.get("gates") or {}).get(g, {}).get("pass_rate")
             for g in ("G2", "G10")}
    return {"expected_passes": base.get("expected_passes"),
            "range": base.get("range"),
            "stochastic_pass_rates": stoch,
            "artifact": "data/reports/h82_seed_stability.json",
            "seeds": len(doc.get("seeds") or [])}


def build() -> Dict[str, Any]:
    report = run_all()
    dist = _seed_distribution()
    if dist is not None:
        report["stamp"]["distribution"] = dist
    ledger.write(report["ledger"]["document"], LEDGER)
    report["headline"] = headline(report["stamp"])
    report["sources"] = {"h18_sourcing": str(H18.relative_to(ROOT)),
                         "accounts": "data/country_accounts.db",
                         "vault": "data/vault"}
    report["gate_rows"] = [
        {"name": r["name"], "title": r["title"], "status": r["status"],
         "metric": r["metric"], "source_ids": r["source_ids"],
         "tolerance": r["tolerance"], "split": r["split"],
         "detail": r["detail"], "units": r.get("units"),
         "slices": r.get("slices"), "valid": r.get("valid", True),
         "control": r.get("control")} for r in report["rows"]]
    return report


def render(report: Dict[str, Any]) -> str:
    stamp = report["stamp"]
    lines = [f"STYLIZED-FACT GATES ({report.get('version')}) — "
             f"{stamp['gates_passed']} passed "
             f"({stamp['failed']} fail, {stamp['unavailable']} unavailable)",
             ""]
    dist = stamp.get("distribution") or {}
    if dist.get("expected_passes") is not None:
        lines.append(f"  seed distribution (H82 study, {dist.get('seeds')} seeds): "
                     f"expected {dist['expected_passes']} passes, "
                     f"range {dist.get('range')} "
                     f"(stochastic pass-rates: {dist.get('stochastic_pass_rates')})")
        lines.append("")
    for row in report["rows"]:
        lines.append(f"  {row['name']:3} {row['status']:11} {row['title']}")
        lines.append(f"      {row['detail'][:220]}")
    lines += ["", "HEADLINE (MECHANISTIC_SCENARIO)"]
    for row in report["headline"]["attainability"]:
        lines.append(
            f"  {row['parameter_set']:12} reach 100x {row['reach_100x']:.1%} "
            f"1000x {row['reach_1000x']:.1%} dual 100x "
            f"{row['dual_pass_100x']:.1%} 1000x {row['dual_pass_1000x']:.1%}")
    shock = report["headline"].get("shock_adjusted") or []
    if shock:
        lines.append("  shock-adjusted (H25, current defaults):")
        for row in shock:
            recovery = row["recovery_median_years"]
            lines.append(
                f"    {row['parameter_set']:12} {row['regime']:9} "
                f"dual 100x {row['dual_pass_100x']:.1%} "
                f"1000x {row['dual_pass_1000x']:.1%} "
                f"recovery {recovery if recovery is not None else 'n/a'}y")
        for name, body in (report["headline"].get("shock_governors")
                           or {}).items():
            lines.append(
                f"    governor {name:20} dual {body['train']['dual']:.2f} "
                f"multiple {body['train']['multiple']:.1f} "
                f"worst {body['worst_dimension']}")
    led = report.get("ledger") or {}
    lines += ["", f"LEDGER {LEDGER.relative_to(ROOT)}: "
                  f"{led.get('sourcing_slices')} sourcing slices, "
                  f"{led.get('gate_slices')} gate slices, "
                  f"{led.get('overlaps')} overlap(s), "
                  f"{'clean' if not led.get('problems') else 'CHECK'}" ]
    lines += [f"  {p}" for p in led.get("problems") or []]
    lines += ["", "MODEL GAPS"]
    lines += [f"  [{g['status']}] {g['id']} — {g['finding'][:180]}"
              for g in report["gaps"]]
    return "\n".join(lines)


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--gaps", default=str(GAPS))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = build()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=float) + "\n")
    gaps = model_gaps.write(report["gaps"], args.gaps, derived=("gate_",))
    print(json.dumps(report, indent=1, default=float) if args.json
          else render(report))
    if report["ledger"]["problems"]:
        print("LEDGER ERRORS:", *report["ledger"]["problems"], sep="\n  ")
    if not args.json:
        print(f"\nstored: {out.relative_to(ROOT)}")
        print(f"model gaps: {gaps['count']} rows "
              f"({gaps['status_counts']})")
    return 1 if report["ledger"]["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
