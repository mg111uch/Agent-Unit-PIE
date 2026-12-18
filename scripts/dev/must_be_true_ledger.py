"""H83+H88 Must-Be-True Ledger v0.1 generator.

Extracts requirement rows ONLY from existing artefacts (H22/H23/H26 required-
vs-observed reports, final_report attainability, H14 condition bounds in
ARCHITECTURE.md, parameter registry, capability index pace) plus the H83
re-extraction recheck (data/reports/h83_regimes_recheck.json, orchestrator
job-b0938e1677674be6) and the H88 pre-registered reconciliation replays
(data/reports/h88_reconciliation.json). No new modelling, no interpolated
numbers: required / observed values are copied; gap factors are arithmetic
only. Rows that cannot be extracted are NOT AVAILABLE with the run needed
named. v0.1 (H88) adds per-row `sensitivity` + `source_status`, the gate
stamp distribution beside the pace table, and the H14 reconciliation verdict
(UNATTRIBUTED to config; engine-drift residual — see H88 report).

Outputs (deterministic, no timestamps):
  data/reports/must_be_true_ledger.json
  system_devpt_reports/sim_twn/must_be_true_ledger.md
`--check` recomputes and compares byte-for-byte.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "data/reports/must_be_true_ledger.json"
OUT_MD = ROOT / "system_devpt_reports/sim_twn/must_be_true_ledger.md"
FRAMING = ("Requirements implied by the model's assumptions — not forecasts, "
           "not feasibility claims.")
H = "50y horizon (D9 compass); growth identity"


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def sha(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:12]


def art(rel: str, key: str) -> dict:
    return {"path": rel, "sha256": sha(rel), "key": key}


def gap(req, obs):
    return None if req is None or obs in (None, 0) else round(req / obs, 4)


def row(rid, var, definition, req100, req1000, obs, obs_label, unit, tier,
        arts, pillar, status, notes, run_needed=None,
        sensitivity="unknown", source_status="none"):
    return {
        "id": rid, "requirement_variable": var, "definition_unit_basis": definition,
        "required": {"100x": req100, "1000x": req1000, "scenario": H},
        "observed": {"value": obs, "label": obs_label},
        "unit": unit,
        "gap_factor": {"100x": gap(req100, obs), "1000x": gap(req1000, obs),
                       "basis": "required / observed (arithmetic only)"},
        "evidence_tier": tier, "source_artefacts": arts, "pillars": pillar,
        "status": status, "run_needed": run_needed, "notes": notes,
        "sensitivity": sensitivity, "source_status": source_status}


def build() -> tuple[dict, str]:
    h22 = load("data/reports/h22_required_vs_observed.json")
    h23 = load("data/reports/h23_required_dematerialization.json")
    h23s = load("data/reports/h23_sourcing.json")
    h26 = load("data/reports/h26_required_vs_observed.json")
    fr = load("data/reports/final_report.json")
    reg = load("codebase/modules/simulators/popula_dyn/ext/params/registry.json")
    ci = load("data/reports/capability_index.json")
    rc = load("data/reports/h83_regimes_recheck.json")
    h88 = load("data/reports/h88_reconciliation.json")
    gates = load("data/reports/gates.json")
    v88 = {r["variant"]: r for r in h88["variants"] + h88["sensitivity"]}
    epc_obs = v88["A_archived_s7"]["energy_pc_growth"]["all"]["median"]
    q22, q23 = h22["requirements"], h23["requirements"]
    att = fr["gates"]["headline"]["attainability"][0]  # all_widened
    cmur = h23["observed"]["circularity"]
    pace_ind, pace_wld = ci["ind"]["pace"], ci["wld"]["pace"]
    env_breach = any(c.get("id") == "environment" and c.get("effective_breach")
                     for c in (ci["ind"].get("guardrails") or {}).get("concerns", []))
    A = "data/reports/h22_required_vs_observed.json"
    B = "data/reports/h23_required_dematerialization.json"
    F = "data/reports/final_report.json"
    R = "codebase/modules/simulators/popula_dyn/ext/params/registry.json"
    rows = [
        row("R-01", "output_growth_pace",
            "real GDP growth rate implied by target^(1/50)-1 (growth identity)",
            q22[0]["required_output_growth"], q22[1]["required_output_growth"],
            h22["growth_accounting"]["distribution"]["output_growth"]["p90"],
            "PWT 120-country output growth p90, 1990-2014 (top-decile comparator)",
            "yr^-1", "MECHANISTIC_SCENARIO",
            [art(A, "requirements[].required_output_growth"),
             art(A, "growth_accounting.distribution.output_growth.p90"),
             art(A, "growth_accounting.manifest_sha256=" +
                 h22["growth_accounting"]["manifest_sha256"][:12])],
            ["economic_capacity", "scale"], "DERIVED",
            "Median PWT output growth 3.48%/yr also recorded in artefact; "
            "p90 used as the strong-performer comparator, consistent with H22.",
            sensitivity="stable (analytic: closed-form pace identity, no sampling)",
            source_status="sourced (PWT 120-country panel via H22)"),
        row("R-02", "tfp_growth",
            "required TFP growth gA = gY - alpha*gY - (1-alpha)*gL (H22 formulas)",
            q22[0]["required_tfp_growth"], q22[1]["required_tfp_growth"],
            q22[0]["observed_tfp_growth"],
            "PWT tfp_growth top-decile, 1990-2014, 120 countries",
            "yr^-1", "MECHANISTIC_SCENARIO",
            [art(A, "requirements[].required_tfp_growth/observed_tfp_growth")],
            ["human_productivity"], "DERIVED",
            "Ratios computed here equal H22 tfp_ratio (2.76 / 4.50).",
            sensitivity="stable (analytic: H22 formulas on sourced panel)",
            source_status="sourced (PWT top-decile via H22)"),
        row("R-03", "investment_share",
            "required investment share s = (K/Y)*(gY+delta), H22 formulas",
            q22[0]["required_investment_share"], q22[1]["required_investment_share"],
            q22[0]["observed_investment_share"],
            "PWT investment share top-decile, 1990-2014",
            "share of GDP", "MECHANISTIC_SCENARIO",
            [art(A, "requirements[].required_investment_share"),
             art(R, "parameters.capital_reinvest_rate (proxy range, different variable)")],
            ["economic_capacity"], "DERIVED",
            "Engine capital_reinvest_rate registry range [0.70,0.98] (source "
            "pwt_110, source_range [0.122,0.341]) is a different proxy variable; "
            "not substituted into the gap arithmetic.",
            sensitivity="stable (analytic: H22 formulas on sourced panel)",
            source_status="sourced (PWT top-decile via H22)"),
        row("R-04", "learning_rate",
            "Wright learning rate = gA/gY (H22 formulas); productivity-learning proxy",
            q22[0]["required_learning_rate"], q22[1]["required_learning_rate"],
            q22[0]["observed_learning_rate"],
            "H22 Wright fit learning-rate top-decile (kept separate from raw panel)",
            "share", "MECHANISTIC_SCENARIO",
            [art(A, "requirements[].required_learning_rate/observed_learning_rate"),
             art("data/reports/h26_required_vs_observed.json",
                 "requirements[].observed_learning_rate=null (by design: filled from H22, kept separate)")],
            ["technological_capability", "human_productivity"], "DERIVED",
            "H26 lists observed learning null with the note that the value is "
            "filled from H22 — same number, two artefacts; not a contradiction.",
            sensitivity="stable (analytic: H22 Wright fit, no sampling)",
            source_status="sourced (H22 fit via H22/H26)"),
        row("R-05", "materials_recycling",
            "engine materials_recycling necessary condition for dual-pass "
            "(closed-loop share of material use met by recycled material)",
            0.998, None, cmur["median"],
            f"Eurostat CMUR median {cmur['window']}, n={cmur['n']} "
            f"({cmur['source_id']}); p90={cmur['p90']}",
            "share", "MECHANISTIC_SCENARIO",
            [art(F, "gates.headline.attainability[all_widened] + gates materials note (0.998 required vs 1.3-32.7% observed)"),
             art("system_devpt_reports/sim_twn/ARCHITECTURE.md", "H14 entry: materials_recycling >= 0.998 (5/512 H10)")],
            ["energy_and_resources"], "DERIVED",
            f"Single necessary-condition bound in artefacts (not split by "
            f"target); attainability all_widened reach_100x={att['reach_100x']}, "
            f"reach_1000x={att['reach_1000x']}; H83 recheck (n=512, seed 0) "
            f"reached 0 dual-pass, so the bound is NOT reproduced under the "
            f"current config — recorded, not resolved. H88 reconciliation: "
            f"archived H10 config replayed on the current engine also reaches "
            f"0/512 (max multiple 74.1 < 100); config axes exonerated, verdict "
            f"UNATTRIBUTED (engine-drift residual).",
            sensitivity="fragile (H88: 0 dual-pass in variants A-F + seeds 0-2 + n=2048 on current engine)",
            source_status="sourced bound; engine condition (MECHANISTIC_SCENARIO)"),
        row("R-06", "materials_circularity_given_observed_dematerialization",
            "circularity required if dematerialization proceeds at observed "
            "top-decile pace (H23 arithmetic; primary extraction=(1-c)*demand)",
            q23[0]["circularity_at_observed_dematerialization"],
            q23[1]["circularity_at_observed_dematerialization"],
            cmur["median"], "Eurostat CMUR median (same source as R-05)",
            "share", "MECHANISTIC_SCENARIO",
            [art(B, "requirements[].circularity_at_observed_dematerialization"),
             art(B, "observed.circularity")],
            ["energy_and_resources"], "DERIVED",
            "Consistent with R-05 bound (0.92-0.99 vs >=0.998 engine condition).",
            sensitivity="stable (analytic: H23 arithmetic on sourced CMUR)",
            source_status="sourced (Eurostat CMUR via H23)"),
        row("R-07", "materials_intensity_decline",
            "required DMC-per-GDP log decline to hold primary extraction flat "
            "while output grows at required pace (H23)",
            q23[0]["required_dematerialization_flat_primary"],
            q23[1]["required_dematerialization_flat_primary"],
            q23[0]["observed_dematerialization_top_decile"],
            "observed dematerialization top-decile 2013-2023, 35 countries (H23)",
            "yr^-1 (log decline)", "MECHANISTIC_SCENARIO",
            [art(B, "requirements[].required_dematerialization_flat_primary"),
             art("data/reports/h23_sourcing.json", "materials_intensity_decline (eurostat_mfa, median comparator)")],
            ["energy_and_resources"], "DERIVED",
            "Gap ratios equal H23 dematerialization_ratio (2.34 / 3.60).",
            sensitivity="stable (analytic: H23 arithmetic on sourced MFA)",
            source_status="sourced (Eurostat MFA via H23)"),
        row("R-08", "energy_intensity_decline",
            "required energy-per-output log decline to hold energy flat at "
            "required output growth (arithmetic: equals R-01 required pace)",
            q22[0]["required_output_growth"], q22[1]["required_output_growth"],
            h23s["energy_intensity_decline"]["quantiles"]["p90"],
            "energy use pc per real GDP pc log-decline p90 1990-2012 "
            "(WDI EG.USE.PCAP.KG.OE, n=163); median 1.46%/yr also in artefact",
            "yr^-1 (log decline)", "MECHANISTIC_SCENARIO",
            [art("data/reports/h23_sourcing.json", "energy_intensity_decline.quantiles"),
             art(A, "requirements[].required_output_growth")],
            ["energy_and_resources"], "DERIVED",
            "Required value is ledger arithmetic (flat-energy identity), "
            "labelled as such; observed primary comparator is p90.",
            sensitivity="stable (analytic: flat-energy identity on sourced WDI)",
            source_status="sourced (WDI EG.USE.PCAP.KG.OE via H23 sourcing)"),
        row("R-09", "substitution_sigma",
            "CES substitution elasticity necessary condition for dual-pass (engine)",
            0.941, None, None,
            "no observed CES substitution-elasticity series in vault "
            "(registry: source=unsourced, source_range=null)",
            "elasticity", "UNSOURCED",
            [art("system_devpt_reports/sim_twn/ARCHITECTURE.md", "H14 entry: substitution_sigma >= 0.941"),
             art(R, "parameters.substitution_sigma"),
             art("codebase/modules/simulators/popula_dyn/ext/params/h18_sources.json", "substitution_sigma: no fetched estimate")],
            ["industrial_capacity", "technological_capability"], "UNSOURCED",
            "H14-era bound; H83 recheck reached 0 dual-pass (see R-05). "
            "Automation/robots comparator also unavailable (H22/H26). "
            "H88: archived-config replay on current engine also 0/512.",
            sensitivity="fragile (H88: bound not reproduced in any current-engine variant)",
            source_status="unsourced (registry source=unsourced, source_range=null)"),
        row("R-10", "demographic_terms",
            "population/fertility terms required for sustainable 100x-1000x",
            None, None, h22["observed"]["population_growth_median"],
            "PWT population growth median 1990-2014 (context only, no requirement)",
            "yr^-1", "MECHANISTIC_SCENARIO",
            [art(A, "observed.population_growth_median"),
             art(R, "parameters.birth_rate/death_rate (sourced ranges)"),
             art("data/reports/h83_regimes_recheck.json", "what_must_be_true.targets (0 passes)"),
             art("data/reports/h88_reconciliation.json", "variants[E_widened_s7] (birth/death sampled, 0 dual-pass)")],
            ["civilizational_resilience", "human_productivity"], "NOT AVAILABLE",
            "No artefact states a required demographic value. H88 attempted "
            "the extraction: widened variant E samples birth_rate/death_rate "
            "yet reaches 0 dual-pass on the current engine (max multiple "
            "78.1 < 100), so must_be_true conditions are empty in every "
            "envelope tried (A-F, seeds 0-2, n=2048).",
            run_needed="restore a reaching envelope first (engine-drift "
                       "bisection vs the H10-era engine; later handout, "
                       "needs approval), then must_be_true.analyse on "
                       "widened records incl. birth/death params",
            sensitivity="unknown (no required value extracted)",
            source_status="none (no requirement artefact exists)"),
        row("R-11", "energy_per_capita_growth",
            "required energy-per-capita growth at target pace",
            None, None, epc_obs,
            "H88 re-extraction: median per-scenario energy-pc growth over "
            "all 512 sampled scenarios, variant A (context only — no "
            "dual-pass records exist to condition on)",
            "yr^-1", "MECHANISTIC_SCENARIO",
            [art("data/reports/h88_reconciliation.json", "variants[A_archived_s7].energy_pc_growth.all"),
             art("data/reports/h83_regimes_recheck.json", "scenario records do not carry energy-pc growth")],
            ["energy_and_resources"], "NOT AVAILABLE",
            "H88 re-extraction ran (energy_demand/population trajectories "
            "from existing sweep results): observed distribution recorded, "
            "but with 0 dual-pass records no required value can be stated.",
            run_needed="restore a reaching envelope (see R-10), then "
                       "must_be_true.analyse over re-extracted records "
                       "carrying energy-pc growth",
            sensitivity="unknown (no required value extracted)",
            source_status="none for required; observed is model-scenario output, not sourced data"),
        row("R-12", "institutional_finance_terms",
            "finance/institutional terms required at target pace",
            None, None, None,
            "finance_interest_rate sourced range in registry (context only)",
            "share/yr", "UNSOURCED",
            [art(R, "parameters.finance_interest_rate (source wdi_fr_inr_lend)"),
             art("data/reports/governance.json", "coordination (reachable=true, witness in envelope; structural gaps demand/finance/labor)")],
            ["economic_capacity"], "NOT AVAILABLE",
            "No artefact states a required institutional/finance value for "
            "100x/1000x. Governance artefact shows coordination reachable "
            "(best/local share 1.0) with structural gaps demand/finance/"
            "labor, but carries no target-paced requirement; H88 confirms "
            "no dual-pass envelope exists on the current engine to tie a "
            "governance condition to.",
            run_needed="restore a reaching envelope (see R-10), then "
                       "governance/coordination condition extraction tied "
                       "to dual-pass targets (existing governance_report)",
            sensitivity="unknown (no required value extracted)",
            source_status="none for required (finance range sourced, context only)"),
    ]
    # 83-4: sourced/derived rows first (largest 1000x gap first), then
    # UNSOURCED, then NOT AVAILABLE — unsourced-input rows rank below sourced.
    rank = {"DERIVED": 0, "UNSOURCED": 1, "NOT AVAILABLE": 2}
    rows.sort(key=lambda r: (rank[r["status"]],
                             -(r["gap_factor"]["1000x"] or r["gap_factor"]["100x"] or 0),
                             r["id"]))
    pace = {
        "framing": FRAMING,
        "required_pace_pct_yr": {
            "100x": {str(h): round((100 ** (1 / h) - 1) * 100, 2) for h in (50, 100, 200)},
            "1000x": {str(h): round((1000 ** (1 / h) - 1) * 100, 2) for h in (50, 100, 200)}},
        "observed_index_pace_pct_yr": {
            "IND": {"median": round(pace_ind["median"] * 100, 2),
                    "window_range": [round(pace_ind["min"] * 100, 2),
                                     round(pace_ind["max"] * 100, 2)],
                    "windows": pace_ind["windows"]},
            "WLD": {"median": round(pace_wld["median"] * 100, 2),
                    "window_range": [round(pace_wld["min"] * 100, 2),
                                     round(pace_wld["max"] * 100, 2)],
                    "windows": pace_wld["windows"]}},
        "coverage": "3/9 pillars (capability_index coverage_rule)",
        "gate_stamp": {"passed": f"{gates['stamp']['gates_passed']}",
                       "distribution": gates["stamp"].get("distribution"),
                       "source": art("data/reports/gates.json", "stamp")},
        "guardrail_environment_effective_breach": bool(env_breach),
        "source": art("data/reports/capability_index.json", "ind.pace/wld.pace/guardrails")}
    doc = {
        "schema": "must_be_true_ledger/1.1", "handout": "H88", "version": "v0.1",
        "label": "MECHANISTIC_SCENARIO",
        "framing": FRAMING, "pace": pace,
        "reconciliation": {
            "verdict": "UNATTRIBUTED (engine-drift residual)",
            "exonerated": ["K-a productivity/resources keys (A identical to B)",
                           "K-b seed (0/7 same outcome)",
                           "K-c widened envelope (E also 0)",
                           "K-d hybrid sourced ranges (F also 0)"],
            "evidence": "archived H10 config replayed on current engine: "
                        "0/512 dual-pass, max multiple 74.1 < 100 (H10 era: "
                        "5/512, reach100x 76.2%); robust across seeds 0-2 "
                        "and n=2048 (max 79.9)",
            "artefact": art("data/reports/h88_reconciliation.json", "variants+sensitivity"),
            "variants": {n: {"dual100": v88[n]["dual_pass_100x_n"],
                             "dual1000": v88[n]["dual_pass_1000x_n"],
                             "max_multiple": v88[n]["max_multiple"]}
                         for n in ("A_archived_s7", "B_current_s7", "C_current_s0",
                                   "D_archived_s0", "E_widened_s7", "F_hybrid_s7")},
            "jobs": ["job-b9fbba82ca68402b", "job-fa6280e175264ca6"]},
        "recheck": {"job": "job-b0938e1677674be6", "script": "run_regimes.py --n 512 --json",
                    "seed": rc.get("seed"),
                    "dual_pass": {t: {"n_pass": r["n_pass"], "n": r["n"]}
                                  for t, r in (rc.get("what_must_be_true") or {}).get("targets", {}).items()},
                    "artefact": art("data/reports/h83_regimes_recheck.json", "what_must_be_true")},
        "ranking_rule": "83-4: DERIVED (sourced) rows first by largest 1000x gap, "
                        "then UNSOURCED, then NOT AVAILABLE",
        "rows": rows}
    return doc, render_md(doc)


def fmt(v):
    return "NOT AVAILABLE" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v))


def render_md(doc: dict) -> str:
    p = doc["pace"]
    lines = ["# Must-Be-True Ledger v0.1 (H83+H88, generated — do not hand-edit)", "",
             f"> {doc['framing']}", "",
             "Regenerate: `conda run -n myenv python scripts/dev/must_be_true_ledger.py` "
             "(--check = byte-identical). Required values are copied from the cited "
             "artefacts; gap factors are required/observed arithmetic only.", "",
             "## Required vs observed pace", "",
             "| Target | 50y %/yr | 100y %/yr | 200y %/yr |", "|---|---|---|---|",
             f"| 100x | {p['required_pace_pct_yr']['100x']['50']} | "
             f"{p['required_pace_pct_yr']['100x']['100']} | {p['required_pace_pct_yr']['100x']['200']} |",
             f"| 1000x | {p['required_pace_pct_yr']['1000x']['50']} | "
             f"{p['required_pace_pct_yr']['1000x']['100']} | {p['required_pace_pct_yr']['1000x']['200']} |", "",
             f"Observed index pace: IND median {p['observed_index_pace_pct_yr']['IND']['median']}%/yr "
             f"(window range {p['observed_index_pace_pct_yr']['IND']['window_range']}); "
             f"WLD median {p['observed_index_pace_pct_yr']['WLD']['median']}%/yr "
             f"({p['observed_index_pace_pct_yr']['WLD']['window_range']}). "
             f"Coverage {p['coverage']}; guardrail environment effective breach: "
             f"{p['guardrail_environment_effective_breach']}.", "",
             f"Gate stamp: {p['gate_stamp']['passed']} (model gates); seed "
             f"distribution expected {p['gate_stamp']['distribution']['expected_passes']} "
             f"passes, range {p['gate_stamp']['distribution']['range']} "
             f"(20 seeds, data/reports/h82_seed_stability.json via gates.json). "
             f"A ledger built from a model passing {p['gate_stamp']['passed']} gates "
             f"must say so on its face — this line is that statement.", "",
             "## Ledger (ranked: sourced first, largest 1000x gap first)", "",
             "| Rank | ID | Requirement | Req 100x | Req 1000x | Observed | "
             "Gap 100x | Gap 1000x | Tier | Status | Sensitivity | Source status |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(doc["rows"], 1):
        lines.append(
            f"| {i} | {r['id']} | {r['requirement_variable']} | "
            f"{fmt(r['required']['100x'])} | {fmt(r['required']['1000x'])} | "
            f"{fmt(r['observed']['value'])} ({r['unit']}) | "
            f"{fmt(r['gap_factor']['100x'])} | {fmt(r['gap_factor']['1000x'])} | "
            f"{r['evidence_tier']} | {r['status']} | {r['sensitivity']} | {r['source_status']} |")
    lines += ["", "## Row detail (definitions, sources, notes)", ""]
    for r in doc["rows"]:
        lines += [f"### {r['id']} — {r['requirement_variable']} ({r['status']})", "",
                  f"- Definition/unit/basis: {r['definition_unit_basis']} "
                  f"[unit: {r['unit']}]; pillars: {', '.join(r['pillars'])}.",
                  f"- Required ({r['required']['scenario']}): 100x={fmt(r['required']['100x'])}, "
                  f"1000x={fmt(r['required']['1000x'])}.",
                  f"- Observed: {r['observed']['value']} — {r['observed']['label']}.",
                  f"- Gap factor: 100x={fmt(r['gap_factor']['100x'])}, "
                  f"1000x={fmt(r['gap_factor']['1000x'])} (required/observed).",
                  f"- Evidence tier: {r['evidence_tier']}; status: {r['status']}; "
                  f"sensitivity: {r['sensitivity']}; source status: {r['source_status']}."]
        if r.get("run_needed"):
            lines.append(f"- Run needed: {r['run_needed']}.")
        lines.append(f"- Notes: {r['notes']}")
        lines.append("- Source artefacts:")
        for a in r["source_artefacts"]:
            lines.append(f"  - `{a['path']}` sha256:{a['sha256']} — {a['key']}")
        lines.append("")
    rc = doc["recheck"]
    lines += ["## Re-extraction recheck (H83)", "",
              f"Orchestrator job `{rc['job']}` (`{rc['script']}`): dual-pass "
              f"100x {rc['dual_pass'].get('100', {}).get('n_pass')}/"
              f"{rc['dual_pass'].get('100', {}).get('n')}, "
              f"1000x {rc['dual_pass'].get('1000', {}).get('n_pass')}/"
              f"{rc['dual_pass'].get('1000', {}).get('n')} — no passing records, "
              "so necessary conditions could not be re-extracted under the "
              "current config; H14 bounds are recorded with that caveat (R-05/R-09).", ""]
    rec = doc["reconciliation"]
    lines += ["## H14 reconciliation (H88, pre-registered replays)", "",
              f"Verdict: **{rec['verdict']}**. " + rec["evidence"] + ".", "",
              "One-change-at-a-time replays on the current engine (n=512 Sobol "
              "unless stated; full table in the artefact):", "",
              "| Variant | Change vs H10-era | dual100 | dual1000 | max multiple |",
              "|---|---|---|---|---|"]
    for name in ("A_archived_s7", "B_current_s7", "C_current_s0", "D_archived_s0",
                 "E_widened_s7", "F_hybrid_s7"):
        v = rec["variants"][name]
        lines.append(f"| {name} | see preregistration | {v['dual100']} | "
                     f"{v['dual1000']} | {v['max_multiple']} |")
    lines += ["", "Exonerated by replay: " + "; ".join(rec["exonerated"]) + ". "
              "Finer isolation needs engine-history bisection (out of scope, "
              "needs approval). Jobs: " + ", ".join(f"`{j}`" for j in rec["jobs"]) + ".", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="recompute and compare byte-for-byte; exit 1 on drift")
    a = ap.parse_args(argv)
    doc, md = build()
    js = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    if a.check:
        ok = (OUT_JSON.exists() and OUT_JSON.read_text(encoding="utf-8") == js
              and OUT_MD.exists() and OUT_MD.read_text(encoding="utf-8") == md)
        print("must_be_true_ledger --check:", "OK byte-identical" if ok else "DRIFT")
        return 0 if ok else 1
    OUT_JSON.write_text(js, encoding="utf-8")
    OUT_MD.write_text(md, encoding="utf-8")
    print(f"ledger -> {OUT_JSON} + {OUT_MD} ({len(doc['rows'])} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
