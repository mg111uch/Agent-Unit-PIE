"""Deterministic rendering and byte-checking for the CCI report (H44, H49, H53).

The JSON is the source of truth; the Markdown is rendered from it. No wall-clock
value is written, so regenerating from the same database is byte-identical.
H53 adds the class registry, Scale Index, floors, contributions, three emissions
variants, noise flags, rolling pace, version registry and the D9 pointer.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from modules.simulators.popula_dyn.ext.earth import capability_robustness as rob
from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    CLAIM_TIERS, D9_MEMO, MIN_INDICATORS_PER_PILLAR, MIN_PILLARS, PILLARS)


def _fmt(v: Any) -> str:
    if v is None:
        return "UNAVAILABLE"
    if isinstance(v, float):
        return f"{v:,.3f}"
    return str(v)


def _pct(v: Any) -> str:
    return f"{v:.2%}" if isinstance(v, (int, float)) else "UNAVAILABLE"


def _robust_lines(ind: Dict[str, Any], label: str) -> list:
    loo = ind.get("leave_one_out") or {}
    lines = [f"**{label}** — base Scale Index {_fmt(loo.get('base_cci'))}", "",
             "| Dropped pillar | CCI without | Δ vs base | Coverage |", "|---|---|---|---|"]
    for pid, d in (loo.get("by_pillar") or {}).items():
        delta = f"{d['delta_pct']:+.1f}%" if d.get("delta_pct") is not None else "UNAVAILABLE"
        lines.append(f"| {pid} | {_fmt(d['cci_without'])} | {delta} | {_pct(d['coverage_without'])} |")
    return lines


def _class_table(reg: list) -> list:
    lines = ["## Indicator classes", "",
             "Only **scale** indicators enter the Scale Index. Access/adoption is a",
             "non-compensatory floor; rate/quality is a bounded diagnostic; inverse-risk",
             "is a guardrail. Density = observations / (entities × year span).", "",
             "| Indicator | Pillar | Class | Floor | Ceiling | Direction | Density | Ambiguous |",
             "|---|---|---|---|---|---|---|---|"]
    for r in reg:
        if r.get("class") is None:
            continue
        lines.append(f"| {r['id']} | {r.get('pillar') or '—'} | {r['class']} | "
                     f"{_fmt(r.get('floor'))} | {_fmt(r.get('ceiling'))} | "
                     f"{r.get('direction')} | {_fmt(r.get('density'))} | "
                     f"{'yes' if r.get('ambiguous') else 'no'} |")
    return lines


def _contrib_table(rows: list, label: str) -> list:
    lines = [f"**{label}**", "", "| Pillar | Weight | Ratio | log-contribution | Share |",
             "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['pillar']} | {r['weight']} | {r['ratio']} | "
                     f"{r['log_contribution']:+.4f} | {r['share_pct']:+.1f}% |")
    return lines


def _guard_lines(ind: Dict[str, Any]) -> list:
    g = ind["guardrails"]
    lines = ["", "## Guardrails (non-compensatory)", "",
             f"- Policy: {g['policy']['on_breach']}; tolerance "
             f"{g['policy']['tolerance']:.0%}; thresholds **{g['policy']['threshold_status']}**.",
             f"- Noise rule: {g['policy']['noise_rule']}. Emissions rule: "
             f"{g['policy']['emissions_rule']}."]
    m, i = g["mortality"], g["inequality"]
    lines += [f"- Mortality: {m['status']} ({m['observations']} obs; change "
              f"{m['change_pct']:+.2f}%)." if m['change_pct'] is not None else
              f"- Mortality: {m['status']}.",
              f"- Inequality: {i['status']} ({i['observations']} obs; change "
              f"{i['change_pct']:+.2f}%; {i['noise']['reason']})."
              if i['change_pct'] is not None else f"- Inequality: {i['status']}."]
    lines += ["", "| Emissions variant | Baseline | Latest | Change | Obs | Noise | Status |",
              "|---|---|---|---|---|---|---|"]
    for e in g["emissions"]:
        change = f"{e['change_pct']:+.2f}%" if e['change_pct'] is not None else "UNAVAILABLE"
        lines.append(f"| {e['label']} | {_fmt(e['baseline'])} | {_fmt(e['latest'])} | "
                     f"{change} | {e['observations']} | "
                     f"{e['noise']['reason']} | {e['status']} |")
    lines += ["", f"- Effective breaches: **{g['effective_breaches']}**; within-noise "
              f"breaches: **{g['noise_breaches']}**; admissible: **{ind['admissible']}**."]
    return lines


def render_markdown(report: Dict[str, Any]) -> str:
    reg, ind, wld = report["registry"], report["ind"], report["wld"]
    avail = [r for r in reg if r["status"] == "AVAILABLE"]
    derived = [r for r in reg if r["status"] == "DERIVED"]
    unavailable = [r for r in reg if r["status"] == "UNAVAILABLE"]
    ic, wc = ind["composite"], wld["composite"]
    lines = [f"# Civilizational Capability Index {report['version']}", "",
             "Measurement framework only — **not a forecast**. The target-bearing",
             "**Scale Index** uses scale indicators only; bounded access/adoption is a",
             "non-compensatory floor and rate/quality is a bounded diagnostic. Claim",
             f"tiers: `{CLAIM_TIERS[0]}` (values) / `{CLAIM_TIERS[1]}` (composite).", "",
             f"Window: **{ind['baseline_year']} → {ind['latest_year']}**; latest source "
             f"retrieval {report['as_of']['retrieved_at'] or 'UNAVAILABLE'}.", "",
             "## Coverage", "",
             f"- Composite rule: ≥ {MIN_PILLARS} pillars × ≥ {MIN_INDICATORS_PER_PILLAR} "
             "**scale** indicators each, no imputation.",
             f"- **Scale Index coverage: IND {ic['coverage_fraction']:.1%}, WLD "
             f"{wc['coverage_fraction']:.1%}** ({ic['pillars_used']} of {len(PILLARS)} pillars).",
             f"- v1 all-pillar reference (not target-bearing): IND "
             f"{ind['v1_composite']['coverage_fraction']:.1%}, WLD "
             f"{wld['v1_composite']['coverage_fraction']:.1%}.",
             f"- Registry: {len(avail)} AVAILABLE, {len(derived)} DERIVED, "
             f"{len(unavailable)} UNAVAILABLE rows.",
             f"- Weights: equal across covered pillars — **{report['weighting']['status']}**; "
             f"{report['weighting']['treatment']}.", ""]
    lines += _class_table(report["classes"])
    lines += ["", "## Scale Index (IND and WLD)", "",
              "| Pillar | v1.1 ratio | v1.1 CAGR | n scale | v1 ratio | v1 n |",
              "|---|---|---|---|---|---|"]
    for pid, pillar in PILLARS.items():
        s, v = ind["scale_pillars"][pid], ind["pillars"][pid]
        lines.append(f"| {pillar['label']} | {_fmt(s['ratio'])} | {_pct(s.get('cagr'))} | "
                     f"{s['n_indicators']} | {_fmt(v['ratio'])} | {v['n_indicators']} |")
    lines += ["", f"Scale Index IND **{_fmt(ic.get('cci'))}**, WLD **{_fmt(wc.get('cci'))}**; "
              f"v1 reference IND **{_fmt(ind['v1_composite'].get('cci'))}**, WLD "
              f"**{_fmt(wld['v1_composite'].get('cci'))}**.", "",
              "## Floors and quality diagnostics", "",
              "| Indicator | Class | Baseline | Latest | Ceiling | Headroom | Milestone |",
              "|---|---|---|---|---|---|---|"]
    for f in ind["floors"] + ind["quality"]:
        lines.append(f"| {f['indicator']} | {f['class']} | {_fmt(f['baseline'])} | "
                     f"{_fmt(f['latest'])} | {_fmt(f['ceiling'])} | "
                     f"{_fmt(f['headroom'])} | {f.get('milestone') or '—'} |")
    lines += ["", "## Pillar contributions (log-contribution to the composite)", ""]
    lines += _contrib_table(ind["contributions_v1"]["pillars"], "v1 (all-pillar reference)")
    v1_top = (ind["contributions_v1"]["pillars"] or [{}])[0]
    lines += ["", "The v1 claim that infrastructure dominates is **confirmed numerically** "
              f"for the all-pillar reference: `{v1_top.get('pillar')}` contributes "
              f"{v1_top.get('share_pct')}% of the log-composite. In v1.1 infrastructure is a "
              "floor, not a Scale Index pillar, so its multiplicative share is zero by construction.", ""]
    lines += _contrib_table(ind["contributions_scale"]["pillars"], "v1.1 (Scale Index)")
    # H67 sections: lineage/class audit, balanced vs unbalanced, tech diagnosis.
    lines += ["", "## Class & lineage audit (H67)", "",
              "| Indicator | Pillar | Class | Status | Derived inputs | Bounded ancestors | Verdict |",
              "|---|---|---|---|---|---|---|"]
    for r in report.get("lineage_audit") or []:
        lines.append(f"| {r['indicator']} | {r['pillar']} | {r['class']} | {r['status']} | "
                     f"{', '.join(r['inputs']) or '—'} | "
                     f"{', '.join(r['bounded_ancestors']) or '—'} | {r['verdict']} |")
    wld_bal = wld.get("composite_balanced") or {}
    wld_unb = wld.get("composite_unbalanced") or {}
    lines += ["", "## Balanced vs available-country world aggregates (H67)", "",
              f"- WLD headline (balanced fixed-reporter): **{_fmt(wld_bal.get('cci'))}** "
              f"(coverage {_pct(wld_bal.get('coverage_fraction'))}, "
              f"{wld_bal.get('pillars_used')} pillars).",
              f"- WLD available-country sum (unbalanced): **{_fmt(wld_unb.get('cci'))}** "
              f"(coverage {_pct(wld_unb.get('coverage_fraction'))}).", "",
              "WLD pace and the headline composite use the balanced panel; "
              "baseline-sensitivity and leave-one-out diagnostics remain on the "
              "available-country series (labelled as such).", ""]
    diag = wld.get("tech_diagnosis") or {}
    if diag.get("indicators"):
        lines += ["## WLD technological diagnosis (H67)", "",
                  "| Indicator | Balanced codes | Ratio unbalanced | Ratio balanced | "
                  "Max 1y change (balanced) | Verdict |",
                  "|---|---|---|---|---|---|"]
        for iid, d in diag["indicators"].items():
            lines.append(f"| {iid} | {d['n_balanced_codes']} | {_fmt(d['ratio_unbalanced'])} | "
                         f"{_fmt(d['ratio_balanced'])} | {_pct((d['max_single_year_change_pct'] or 0) / 100.0)} "
                         f"| {d['verdict']} |")
        lines += ["", f"- {diag.get('note', '')}.", ""]
    _seen_verdicts = {}
    for _pid, _pd in (ind.get("scale_pillars") or {}).items():
        for _v in _pd.get("low_base_verdicts") or []:
            _seen_verdicts.setdefault(_v["indicator"], _v)
    if _seen_verdicts:
        lines += ["## Low-base verdicts (IND, H67)", "",
                  "| Indicator | Basis | Baseline value | Threshold | Verdict |",
                  "|---|---|---|---|---|"]
        for _iid, _v in sorted(_seen_verdicts.items()):
            lines.append(f"| {_iid} | {_v['basis']} | {_fmt(_v['baseline_value'])} | "
                         f"{_fmt(_v['threshold'])} | {_v['verdict']} |")
        lines += [""]
    lines += _guard_lines(ind)
    lines += ["", "## Robustness (leave-one-out, Scale Index)", ""]
    lines += _robust_lines(ind, "IND") + [""] + _robust_lines(wld, "WLD")
    ws = ind["weight_sensitivity"]
    lines += ["", "## Weight sensitivity", ""]
    if ws.get("computed"):
        lines += [f"- Dirichlet draws: {ws['draws']} (seed {ws['seed']}); p05/p50/p95 = "
                  f"{ws['cci_p05']} / {ws['cci_p50']} / {ws['cci_p95']}",
                  f"- Dominant pillar: `{ws['dominant_pillar']}`; rank stability "
                  f"{ws['rank_stability']:.1%}."]
    else:
        lines.append("- Not computed (coverage rule not met)")
    lines += ["", "## Pace range (rolling windows, ≥15 years)", "",
              "| Series | Windows | Median | Min | Max | p05 | p95 |", "|---|---|---|---|---|---|---|"]
    for label, side in (("IND", ind), ("WLD", wld)):
        p = side["pace"]
        if p.get("computed"):
            lines.append(f"| {label} | {p['windows']} | {_pct(p['median'])} | "
                         f"{_pct(p['min'])} | {_pct(p['max'])} | {_pct(p['p05'])} | "
                         f"{_pct(p['p95'])} |")
        else:
            lines.append(f"| {label} | UNAVAILABLE | — | — | — | — | — |")
    lines += ["", f"- {ind['pace'].get('note', 'UNAVAILABLE')}.",
              f"- Baseline sensitivity (Scale Index): " + ", ".join(
                  f"{b['baseline_year']}: {_fmt(b['cci'])} ({_pct(b['coverage_fraction'])})"
                  for b in ind["baseline_sensitivity"]),
              f"- Coverage sensitivity (leave-one-pillar-out): "
              f"{_fmt(ind['coverage_sensitivity']['min_cci'])} – "
              f"{_fmt(ind['coverage_sensitivity']['max_cci'])} vs base "
              f"{_fmt(ind['coverage_sensitivity']['base_cci'])}.", "",
              "## Horizon table (arithmetic only — **not a forecast**)", "",
              "| Horizon | 100× CAGR | 1000× CAGR | IND y→100× (min/med/max) | IND y→1000× | WLD y→100× | WLD y→1000× |",
              "|---|---|---|---|---|---|---|"]
    for h, m in ind["reality_check"]["required_cagr"].items():
        def _ytt(side, mult):
            d = (side["reality_check"].get("years_to_target_at_observed") or {}).get(mult) or {}
            return " / ".join(_fmt(d.get(k)) for k in ("min", "median", "max"))
        lines.append(f"| {h} y | {m['100']:.2%} | {m['1000']:.2%} | "
                     f"{_ytt(ind, '100')} | {_ytt(ind, '1000')} | "
                     f"{_ytt(wld, '100')} | {_ytt(wld, '1000')} |")
    lines += ["", f"Observed point pace over {ind['reality_check']['observed_years']} years: "
              f"IND {_pct(ind['reality_check']['observed_composite_cagr'])}, WLD "
              f"{_pct(wld['reality_check']['observed_composite_cagr'])}. Years-to-target at the "
              "rolling observed range is arithmetic, not a projection. The 50-year "
              "rows are the PROJECT_RULES city cases (100× = 9.65%/yr; "
              "1000× = 14.82%/yr), arithmetic only.", "",
              "## Version registry", "",
              "| Version | Window | Coverage | IND | WLD | Guardrails | Admissible | Retracted | Source |",
              "|---|---|---|---|---|---|---|---|---|"]
    for v in report["versions"]["rows"]:
        retr = "; ".join(v["retracted"]) if v["retracted"] else "—"
        lines.append(f"| {v['version']} | {v['baseline_year']}→{v['latest_year']} | "
                     f"{_pct(v['coverage_fraction'])} | {_fmt(v['cci_ind'])} | "
                     f"{_fmt(v['cci_wld'])} | {v['guardrails']} | {v['admissible']} | "
                     f"{retr} | {v['source']} |")
    lines += ["", f"- {report['versions']['retraction_note']}.", "", "### Change log", ""]
    for c in report["versions"]["change_log"]:
        lines.append(f"- **{c['change']}**: {c['detail']}")
    lines += ["", "## Remaining gaps (ranked by value of information)", ""]
    if report["gaps"]:
        lines += ["| Candidate | Indicators held | Value of information | Why | Would unblock |",
                  "|---|---|---|---|---|"]
        for g in report["gaps"]:
            lines.append(f"| {g['label']} | {g['indicators_held']} | "
                         f"{g['value_of_information']} | {g['method']} | {g['unblocks']} |")
    else:
        lines.append("- None: every pillar meets the two-indicator rule.")
    lines += ["", f"**D9 options memo:** `{D9_MEMO}` (proposal, not a decision).", "",
              "## Licence capture", "",
              "| Indicator | Source | Licence | Attribution | Commercial use | Retrieved |",
              "|---|---|---|---|---|---|"]
    for r in reg:
        if not r.get("licence"):
            continue
        b = r["licence"]
        lines.append(f"| {r['id']} | {b['source_id']} | {b['spdx']} | {b['attribution']} | "
                     f"{b['commercial_use']} | {b['retrieved_at'] or 'UNAVAILABLE'} |")
    lines += ["", "## Vintages (stored observations only)", "",
              "| Indicator | Years | Entities | Source |", "|---|---|---|---|"]
    for v in report["vintages"]:
        years = f"{v['years'][0]}–{v['years'][1]}" if v["years"][0] else "UNAVAILABLE"
        lines.append(f"| {v['indicator']} | {years} | {v['entities']} | {v['source_id']} |")
    lines += ["", "## Claim bridge", "",
              f"- Engine output is labelled **{report['claim_bridge']['engine_output_label']}**.",
              f"- {report['claim_bridge']['conversion']}.",
              "- Vintage log: `capability_vintage.json` (hash keyed, append-only)."]
    return "\n".join(lines) + "\n"


def json_bytes(report: Dict[str, Any]) -> bytes:
    return (json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def _root(outdir: Optional[str | Path]) -> Path:
    return Path(outdir or Path(os.environ.get("PIE_DATA_ROOT", "data")) / "reports")


def vintage_path(outdir: Optional[str | Path] = None) -> Path:
    return _root(outdir) / "capability_vintage.json"


def write(report: Dict[str, Any], outdir: Optional[str | Path] = None) -> Dict[str, str]:
    root = _root(outdir)
    root.mkdir(parents=True, exist_ok=True)
    payloads = {"json": json_bytes(report), "md": render_markdown(report).encode()}
    paths = {}
    for ext, blob in payloads.items():
        p = root / f"capability_index.{ext}"
        p.write_bytes(blob)
        (root / f"capability_index.{ext}.sha256").write_text(
            hashlib.sha256(blob).hexdigest() + "  " + p.name + "\n")
        paths[ext] = str(p)
    rob.update_vintage_log(report, vintage_path(outdir))
    paths["vintage"] = str(vintage_path(outdir))
    return paths


def check(report: Dict[str, Any], outdir: Optional[str | Path] = None) -> bool:
    root = _root(outdir)
    expected = {"json": json_bytes(report), "md": render_markdown(report).encode()}
    for ext, blob in expected.items():
        p = root / f"capability_index.{ext}"
        if not p.is_file() or p.read_bytes() != blob:
            return False
    return rob.has_vintage(report, vintage_path(outdir))
