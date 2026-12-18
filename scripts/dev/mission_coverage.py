"""H69: Mission Coverage Report (generated).

Reads module descriptors (codebase/modules/*/module.json), the capability
registry YAML and kernel decision nodes (read-only sqlite) and renders
system_devpt_reports/sim_twn/MISSION_MAP.md + a dict consumed by the
State Brief `mission` section. Truthful by construction: unknown fields
surface as UNK/gaps, never invented.

    conda run -n myenv python scripts/dev/mission_coverage.py [--check]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
OUT = ROOT / "system_devpt_reports/sim_twn/MISSION_MAP.md"
BASELINE_SLUGS = ["argu_god", "astro_chart", "codebase_atlas", "common",
                  "content_planner", "data_vault", "digital_twins", "economy",
                  "graph_editor", "graph_rag", "model_discovery", "orchestrator",
                  "recipie_maker", "simulators", "simulators/popula_dyn",
                  "stock_analyser", "virtual_silicon"]


# H69 freeze note: simulators/popula_dyn/module.json is in the H01 freeze
# manifest and must not be rewritten; its mission fields live in this
# overlay (file fields win where present, overlay fills the rest).
POPULA_DYN_OVERLAY = {
    "purpose": ("Population simulator policy laboratory: urban/cohort/world "
                "systems, gates, Civilizational Capability Index"),
    "class": "CORE", "mission_level": "A",
    "pillars": ["population_lab", "kernel_substrate"],
    # H72: CCI mission mapping from overlay only (descriptor file frozen).
    # act: urban pack (firms/parcels/power/water/labour/budget);
    # measure: CCI computation over vault/country_accounts series.
    "mission_pillars": ["economic_capacity", "human_productivity",
                        "industrial_capacity", "energy_and_resources",
                        "infrastructure"],
    "serves_as": ["act", "measure"],
    "evidence_pointer": "codebase/modules/simulators/popula_dyn/ext/earth/capability_spec.py",
    "owner": "population", "last_verified": "2026-12-12",
    "entrypoints": ["__init__.py"], "stores": ["data/country_accounts.db",
                                               "data/city_layer.db"],
    "tests": [], "rules": ["MOD-01"], "stamps": False, "units": [],
    "invariant_exemption": ("legacy module descriptor backfilled H69; "
                            "invariant coverage tracked as grandfather gap"),
    "long_jobs": True, "job_type": "gates",
}


def _descriptors() -> Dict[str, Dict[str, Any]]:
    out = {}
    for slug in BASELINE_SLUGS:
        p = ROOT / "codebase/modules" / slug / "module.json"
        out[slug] = json.loads(p.read_text()) if p.exists() else {}
    merged = dict(out.get("simulators/popula_dyn") or {})
    for k, v in POPULA_DYN_OVERLAY.items():
        merged.setdefault(k, v)
    out["simulators/popula_dyn"] = merged
    return out


def _capabilities() -> List[Dict[str, Any]]:
    import yaml
    raw = (ROOT / "codebase/kernel/capability_registry.yaml").read_text()
    return yaml.safe_load(raw) or []


def _open_decisions() -> List[Dict[str, Any]]:
    db = ROOT / "data/kernel.db"
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT title, metadata_json FROM semantic_nodes "
            "WHERE topic_id='project_history'").fetchall()
    except Exception:  # noqa: BLE001 - brief probe must degrade, never crash
        return []
    finally:
        con.close()
    out = []
    for _title, meta_json in rows:
        try:
            md = json.loads(meta_json or "{}")
        except ValueError:
            continue
        if md.get("kind") == "decision" and md.get("status") in (
                "PROPOSED", "APPROVED", "DEFERRED"):
            out.append({"id": md.get("decision_id"), "status": md.get("status"),
                        "title": md.get("title"), "blockers": md.get("blockers", "")})
    return sorted(out, key=lambda r: str(r["id"]))


CCI_PILLARS = ("economic_capacity", "human_productivity",
               "scientific_capability", "technological_capability",
               "industrial_capacity", "energy_and_resources",
               "infrastructure", "civilizational_resilience",
               "space_capability")
SERVES_AS = ("measure", "act", "support")
# H84: infrastructure owner groups whose capabilities serve every pillar
# (kernel plumbing). `cross_cutting` is allowed only for these (or, for
# modules, alongside >=3 explicit CCI pillars). Keep in sync with
# scripts/dev/remap_mission_pillars.py INFRA_OWNER_GROUPS.
INFRA_OWNER_GROUPS = {"core", "config", "schemas", "ontology", "retrieval",
                      "memory", "signals", "utils", "events", "extractors",
                      "persistence", "patterns", "hypothesis", "data",
                      # H89: system-governance tooling outside kernel/ —
                      # sim engine subsystems (gates/units) and ops scripts
                      # (orchestrator/brief/ledger/audits) serve every pillar.
                      "sim", "ops"}


def pillar_violations(caps: List[Dict[str, Any]],
                      descs: Dict[str, Dict[str, Any]]) -> List[str]:
    """H72/H84 guard (MOD-03): mission attributes use the nine CCI pillars.

    Owner-group values (core/config/...) in mission_pillars fail; missing
    owner_group, bad serves_as, or a non-UNK pillar without an evidence
    pointer also fail. H84: `cross_cutting` only for infrastructure
    capabilities (single-purpose misuse fails); UNK requires a
    mission_role_reason. Negative controls live in tests/test_h72_pillars.py
    and tests/test_h84_self_map.py.
    """
    problems = []
    allowed = set(CCI_PILLARS) | {"UNK", "cross_cutting"}
    for c in caps:
        cid = c.get("id", "?")
        pillars = c.get("mission_pillars") or []
        if not c.get("owner_group"):
            problems.append(f"{cid}: missing owner_group")
        for p in pillars:
            if p not in allowed:
                problems.append(f"{cid}: mission_pillar {p!r} not a CCI pillar")
        for s in c.get("serves_as") or []:
            if s not in SERVES_AS:
                problems.append(f"{cid}: serves_as {s!r} invalid")
        if "cross_cutting" in pillars and not (
                set(c.get("owner_group") or []) & INFRA_OWNER_GROUPS):
            problems.append(f"{cid}: cross_cutting only for infrastructure "
                            "capabilities (owner_group in INFRA_OWNER_GROUPS)")
        if [p for p in pillars if p != "UNK"] \
                and not c.get("evidence_pointer"):
            problems.append(f"{cid}: non-UNK mission_pillars without evidence_pointer")
        if pillars == ["UNK"] and not c.get("mission_role_reason"):
            problems.append(f"{cid}: UNK without mission_role_reason")
        # H89 (89-2): ACTIVE requires use evidence — >=1 named consumer.
        if c.get("status") == "ACTIVE" and not c.get("consumers"):
            problems.append(f"{cid}: ACTIVE without consumers (89-2 evidence rule)")
    for slug, d in descs.items():
        pillars = d.get("mission_pillars") or []
        n_cci = sum(1 for p in pillars if p in CCI_PILLARS)
        for p in pillars:
            if p not in allowed:
                problems.append(f"module {slug}: mission_pillar {p!r} not a CCI pillar")
        for s in d.get("serves_as") or []:
            if s not in SERVES_AS:
                problems.append(f"module {slug}: serves_as {s!r} invalid")
        if "cross_cutting" in pillars and n_cci < 3:
            problems.append(f"module {slug}: cross_cutting requires >=3 explicit "
                            "CCI pillars (serves >=3 pillars)")
        if [p for p in pillars if p != "UNK"] \
                and not d.get("evidence_pointer"):
            problems.append(f"module {slug}: non-UNK mission_pillars without evidence_pointer")
        if pillars == ["UNK"] and not d.get("mission_role_reason"):
            problems.append(f"module {slug}: UNK without mission_role_reason")
    return problems


def _readiness_matrix(caps: List[Dict[str, Any]],
                      descs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """H72 Moonshot Readiness Matrix data (pillar × indicators/caps/modules)."""
    from modules.simulators.popula_dyn.ext.earth import capability_spec as cs
    lineage = {r["indicator"]: r for r in cs.lineage_audit()}
    # H72: availability authority is the v1.3 report (stored series), not
    # registry declarations (e.g. scientific_articles is declared
    # AVAILABLE but has no observation in country_accounts).
    report = {}
    report_path = ROOT / "data/reports/capability_index.json"
    if report_path.is_file():
        try:
            report = json.loads(report_path.read_text())
        except (OSError, ValueError):
            report = {}
    scale_computed = ((report.get("coverage_rule") or {}).get("scale_pillars") or {})
    stored = ((report.get("ind") or {}).get("pillars") or {})
    matrix: Dict[str, Any] = {}
    for pid in CCI_PILLARS:
        indicators = {}
        usable = set((stored.get(pid) or {}).get("indicators") or {})
        for iid in cs.PILLARS[pid]["indicators"]:
            row = lineage.get(iid, {})
            if row.get("review"):
                indicators[iid] = "REVIEW"
            elif report and iid in usable:
                indicators[iid] = "AVAILABLE"
            elif report:
                indicators[iid] = "BLOCKED"
            elif row.get("status") in ("AVAILABLE", "DERIVED"):
                indicators[iid] = "AVAILABLE"
            else:
                indicators[iid] = "BLOCKED"
        avail = sum(1 for v in indicators.values() if v == "AVAILABLE")
        scale_avail = sum(
            1 for iid, v in indicators.items()
            if v == "AVAILABLE" and lineage.get(iid, {}).get("class") == cs.SCALE)
        active_caps = sorted(c["id"] for c in caps
                             if c.get("status") == "ACTIVE"
                             and pid in (c.get("mission_pillars") or []))
        partial_caps = sorted(c["id"] for c in caps
                              if c.get("status") == "PARTIALLY_ACTIVE"
                              and pid in (c.get("mission_pillars") or []))
        modules = {slug: d.get("serves_as") or []
                   for slug, d in sorted(descs.items())
                   if pid in (d.get("mission_pillars") or [])}
        # MEASURED = v1.3 report computes the pillar (scale_pillars);
        # registry-only fallback: >=2 AVAILABLE scale indicators.
        measured = (bool((scale_computed.get(pid) or {}).get("computed"))
                    if scale_computed else
                    scale_avail >= cs.MIN_INDICATORS_PER_PILLAR)
        confidence = ("MEASURED" if measured
                      else "PARTIAL" if avail else "BLIND")
        matrix[pid] = {
            "indicators": indicators, "available": avail,
            "scale_available": scale_avail,
            "total_indicators": len(indicators),
            "active_capabilities": active_caps,
            "partial_capabilities": partial_caps,
            "modules": modules, "confidence": confidence,
            "gaps": [g for g, bad in (
                ("no AVAILABLE indicator", avail == 0),
                ("no ACTIVE capability", not active_caps),
                ("no act/measure module",
                 not any(set(v) & {"act", "measure"} for v in modules.values())),
            ) if bad],
        }
    return matrix


def mission_coverage() -> Dict[str, Any]:
    descs = _descriptors()
    caps = _capabilities()
    import rules_registry as rr
    gaps = rr.grandfather_gaps(ROOT, rr.load_registry())
    by_pillar: Dict[str, Dict[str, int]] = {}
    for c in caps:
        for p in c.get("mission_pillars") or ["UNK"]:
            bucket = by_pillar.setdefault(p, {})
            bucket[str(c.get("status"))] = bucket.get(str(c.get("status")), 0) + 1
    # H72: pillars_no_active now means CCI pillars (the nine) with no
    # ACTIVE capability mapped to them — the H69 owner-group reading is
    # kept separately as owner_groups_no_active (secondary view).
    pillars_no_active = sorted(
        p for p in CCI_PILLARS if not by_pillar.get(p, {}).get("ACTIVE"))
    by_owner: Dict[str, Dict[str, int]] = {}
    for c in caps:
        for p in c.get("owner_group") or ["UNK"]:
            bucket = by_owner.setdefault(p, {})
            bucket[str(c.get("status"))] = bucket.get(str(c.get("status")), 0) + 1
    owner_groups_no_active = sorted(p for p, b in by_owner.items()
                                    if not b.get("ACTIVE"))
    dormant_no_consumer = [c["id"] for c in caps
                           if c.get("status") == "DORMANT" and not c.get("consumers")]
    # H84: cross-cutting vs pillar-specific vs UNK-with-reason accounting.
    cross_cutting = sorted(c["id"] for c in caps
                           if "cross_cutting" in (c.get("mission_pillars") or []))
    unk_caps = [{"id": c["id"], "status": c.get("status"),
                 "reason": c.get("mission_role_reason") or "MISSING"}
                for c in caps if (c.get("mission_pillars") or []) == ["UNK"]]
    low_conf = [c["id"] for c in caps if c.get("evidence_confidence") == "UNK"]
    # H89 (89-3): pillar-specific ACTIVE measure/act accounting (cross_cutting
    # and UNK excluded — they satisfy no pillar, per H84 semantics).
    pa = {}
    for p in CCI_PILLARS:
        mine = [c for c in caps if c.get("status") == "ACTIVE"
                and p in (c.get("mission_pillars") or [])]
        meas = sorted(c["id"] for c in mine if "measure" in (c.get("serves_as") or []))
        act = sorted(c["id"] for c in mine if "act" in (c.get("serves_as") or []))
        pa[p] = {"measure_active": meas, "act_active": act,
                 "measure_n": len(meas), "act_n": len(act),
                 "active_n": len(mine)}
    no_measure = sorted(p for p, v in pa.items() if v["measure_n"] == 0)
    no_act = sorted(p for p, v in pa.items() if v["act_n"] == 0)
    plugins = []
    plug_dir = ROOT / "codebase/frontend/plugins"
    if plug_dir.exists():
        for pf in sorted(plug_dir.glob("*.json")):
            try:
                pj = json.loads(pf.read_text())
            except (OSError, ValueError):
                pj = {}
            plugins.append({"id": pf.stem, "name": pj.get("name") or pf.stem,
                            "entry": pj.get("entrypoint") or pj.get("command") or "UNK"})
    return {
        "modules_total": len(BASELINE_SLUGS),
        "descriptors_present": sum(1 for d in descs.values() if d),
        "descriptor_gaps": gaps,
        "modules_without_mission_link": sorted(
            s for s, d in descs.items()
            if not d.get("pillars") or not d.get("purpose")
            or d.get("purpose") == "UNK"),
        "capabilities_total": len(caps),
        "cross_cutting_capabilities": cross_cutting,
        "unk_capabilities": unk_caps,
        "capabilities_per_pillar": by_pillar,
        "pillars_no_active": pillars_no_active,
        "pillar_active_measure_act": pa,
        "pillars_no_active_measure": no_measure,
        "pillars_no_active_act": no_act,
        "owner_groups_per_status": by_owner,
        "owner_groups_no_active": owner_groups_no_active,
        "readiness_matrix": _readiness_matrix(caps, descs),
        "pillar_violations": pillar_violations(caps, descs),
        "dormant_no_consumer": dormant_no_consumer,
        "low_confidence_capabilities": low_conf,
        "plugins": plugins,
        "open_decisions": _open_decisions(),
        "modules": {s: {"class": d.get("class"), "mission_level": d.get("mission_level"),
                        "pillars": d.get("pillars") or [],
                        "mission_pillars": d.get("mission_pillars") or ["UNK"],
                        "serves_as": d.get("serves_as") or ["support"]}
                    for s, d in sorted(descs.items())},
    }


def render(cov: Dict[str, Any]) -> str:
    lines = ["# Mission Map — PIE (generated by scripts/dev/mission_coverage.py; do not hand-edit)",
             "",
             f"Descriptors: {cov['descriptors_present']}/{cov['modules_total']} module dirs. "
             f"Capabilities: {cov['capabilities_total']}. Open decisions: {len(cov['open_decisions'])}. "
             "Truthfulness: UNK means not sourced from code/docs at backfill; gaps are listed, not hidden.",
             "",
             "## Modules", "",
             "| Module | Class | Level | Mission pillars (CCI) | Serves as | Grandfather gaps |",
             "|---|---|---|---|---|---|"]
    for slug, m in cov["modules"].items():
        gaps = cov["descriptor_gaps"].get(slug) or []
        lines.append(f"| {slug} | {m['class']} | {m['mission_level']} | "
                     f"{', '.join(m['mission_pillars']) or 'UNK'} | "
                     f"{', '.join(m['serves_as'])} | "
                     f"{'; '.join(gaps) if gaps else '—'} |")
    lines += ["", "Note: simulators/popula_dyn mission fields come from the "
              "mission_coverage overlay (its descriptor file is freeze-manifested "
              "and was not rewritten in H69/H72); grandfather gaps for it list the "
              "file-level absences honestly.", "",
              "## Moonshot Readiness Matrix (nine CCI pillars, H72)", "",
              "| Pillar | Indicators AVAILABLE/total | Confidence | ACTIVE capabilities | Modules (act/measure) | Gaps |",
              "|---|---|---|---|---|---|"]
    for pid in CCI_PILLARS:
        m = cov["readiness_matrix"][pid]
        mods = [s for s, roles in m["modules"].items() if set(roles) & {"act", "measure"}]
        lines.append(f"| {pid} | {m['available']}/{m['total_indicators']} | "
                     f"{m['confidence']} | {', '.join(m['active_capabilities']) or '—'} | "
                     f"{', '.join(mods) or '—'} | {'; '.join(m['gaps']) or '—'} |")
    lines += ["", f"**Pillars with no ACTIVE pillar-specific capability:** "
              f"{', '.join(cov['pillars_no_active']) or 'none'}.",
              "**ACTIVE pillar-specific measure/act per pillar (H89):**",
              "| Pillar | ACTIVE measure | ACTIVE act |", "|---|---|---|"]
    for pid in CCI_PILLARS:
        v = cov["pillar_active_measure_act"][pid]
        lines.append(f"| {pid} | {v['measure_n']} ({', '.join(v['measure_active']) or '—'}) "
                     f"| {v['act_n']} ({', '.join(v['act_active']) or '—'}) |")
    lines += [f"**Pillars lacking ACTIVE measure:** {', '.join(cov['pillars_no_active_measure']) or 'none'}.",
              f"**Pillars lacking ACTIVE act:** {', '.join(cov['pillars_no_active_act']) or 'none'}.",
              f"**Pillars with no AVAILABLE indicator:** "
              f"{', '.join(p for p in CCI_PILLARS if cov['readiness_matrix'][p]['available'] == 0) or 'none'}.", "",
              "## Cross-cutting vs pillar-specific vs UNK (H84)", "",
              f"**cross_cutting capabilities ({len(cov['cross_cutting_capabilities'])}):** "
              f"{', '.join(cov['cross_cutting_capabilities']) or 'none'}.",
              f"**UNK capabilities with reason ({len(cov['unk_capabilities'])}):** " +
              ("; ".join(f"{u['id']} ({u['status']}): {u['reason']}"
                         for u in cov['unk_capabilities']) or "none") + ".", "",
              "## Capabilities per owner group × status (secondary view)", "",
              "| Owner group | ACTIVE | PARTIALLY_ACTIVE | DORMANT | DEPRECATED | EXPERIMENTAL |",
              "|---|---|---|---|---|---|"]
    for pillar in sorted(cov["owner_groups_per_status"]):
        b = cov["owner_groups_per_status"][pillar]
        lines.append(f"| {pillar} | {b.get('ACTIVE', 0)} | "
                     f"{b.get('PARTIALLY_ACTIVE', 0)} | {b.get('DORMANT', 0)} | "
                     f"{b.get('DEPRECATED', 0)} | {b.get('EXPERIMENTAL', 0)} |")
    lines += ["", f"**Owner groups with no ACTIVE capability:** "
              f"{', '.join(cov['owner_groups_no_active']) or 'none'}.",
              f"**DORMANT with no consumer ({len(cov['dormant_no_consumer'])}):** "
              f"{', '.join(cov['dormant_no_consumer']) or 'none'}.",
              f"**Low evidence confidence (UNK):** {len(cov['low_confidence_capabilities'])} — "
              f"{', '.join(cov['low_confidence_capabilities'][:12])}…",
              f"**Modules without mission link:** "
              f"{', '.join(cov['modules_without_mission_link']) or 'none'}.",
              "", "## Frontend plugins (existing descriptors)", ""]
    for p in cov["plugins"]:
        lines.append(f"- `{p['id']}` name={p['name']} entry={p['entry']}")
    lines += ["", "## Open decisions (kernel decision ledger)", ""]
    if cov["open_decisions"]:
        for d in cov["open_decisions"]:
            lines.append(f"- {d['id']} [{d['status']}] {d['title']} — blocker: {d['blockers'] or '—'}")
    else:
        lines.append("- none recorded (import scripts/dev/import_decisions.py)")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = render(mission_coverage())
    if args.check:
        ok = OUT.exists() and OUT.read_text() == text
        print(f"mission map {'current' if ok else 'STALE'}")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
