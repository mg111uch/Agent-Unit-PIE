"""H72: mission-pillar re-map (SD-045).

Renames capability `pillars` (owner-group values from H69) to
`owner_group`, adds `mission_pillars` (subset of the nine CCI pillars
in ext/earth/capability_spec.PILLARS, or [UNK]), `serves_as`
(measure|act|support) and `evidence_pointer` to all 69 capabilities;
adds the same mission fields to the 16 non-frozen module descriptors
(popula_dyn stays byte-identical — its fields live in the
mission_coverage overlay). Fills `tbd` inputs/outputs from code APIs
(0-line deprecated stubs become explicit [UNK]). Applies the two
approved deprecations (decision pack #6, all-yes 2026-12-13):
core.package_init, schemas.hypothesis_schema.

Dry-run by default (prints the full change table); --write applies.
Idempotent. Kernel/capability edits are out-of-loop direct patches.

    conda run -n myenv python scripts/dev/remap_mission_pillars.py [--write]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
YAML_PATH = ROOT / "codebase/kernel/capability_registry.yaml"
FROZEN = ROOT / "codebase/modules/simulators/popula_dyn/module.json"
FROZEN_SHA256 = "600b6f23459bfc9d8022571c4ed20d3f2446f36bc0a12835e69c91a3094fbafd"
TODAY = "2026-12-13"

# Capability mission mapping: only genuine pillar service is claimed.
# Generic substrate (memory, persistence, events, retrieval plumbing)
# is UNK — counted, never inflated. Evidence pointers are code paths.
CAP_SCIENTIFIC = {
    "hypothesis.hypothesis_engine", "hypothesis.contradiction_gate",
    "hypothesis.confidence_engine", "patterns.contradiction_detector",
}
CAP_INFRASTRUCTURE = {
    "patterns.pattern_engine", "patterns.trend_detector",
    "patterns.anomaly_detector", "retrieval.relation_retriever",
}
CAP_MEASURE = {
    "sim.capability_index": (
        ["economic_capacity", "human_productivity", "energy_and_resources"],
        ["measure"],
        "codebase/modules/simulators/popula_dyn/ext/earth/capability_spec.py"),
}
DEPRECATE_NOW = {"core.package_init", "schemas.hypothesis_schema"}

# H84 (SD-059): cross_cutting labelling. Infrastructure owner groups serve
# every pillar; deprecated capabilities retire their label (UNK + reason);
# economy-track capabilities claim economic_capacity; twins stay UNK
# pending a human CCI mapping. Keep INFRA set in sync with
# scripts/dev/mission_coverage.py (guard).
INFRA_OWNER_GROUPS = {"core", "config", "schemas", "ontology", "retrieval",
                      "memory", "signals", "utils", "events", "extractors",
                      "persistence", "patterns", "hypothesis", "data",
                      "sim", "ops"}  # H89: governance tooling groups (keep in sync)
H84_TODAY = "2026-12-15"
UNK_MODULE_REASONS = {
    "astro_chart": "standalone chart tooling; no CCI pillar claim sourced (H84)",
    "codebase_atlas": "code-index tooling; no CCI pillar claim sourced (H84)",
    "common": "shared-utility library; no CCI pillar claim sourced (H84)",
    "content_planner": "content tooling; no CCI pillar claim sourced (H84)",
    "graph_editor": "graph editing tooling; no CCI pillar claim sourced (H84)",
    "graph_rag": "retrieval support tooling at module level; capability-level "
                 "labels carry the pillar claims (H84)",
    "orchestrator": "job infrastructure at module level; no CCI pillar claim "
                    "sourced (H84)",
    "recipie_maker": "recipe tooling; no CCI pillar claim sourced (H84)",
    "simulators": "umbrella descriptor; pillar claims live on child modules (H84)",
}

# inputs/outputs fills for rows carrying literal [tbd] (from file APIs).
TBDFILL = {
    "core.package_init": (["UNK"], ["package_exports"]),
    "core.context_builder": (["query", "memory"], None),
    "core.simulator_registry": (["simulator_dirs"], None),
    "config.kernel_config": (["env", "config_files"], None),
    "config.ontology_config": (["UNK"], ["UNK"]),
    "extractors.pattern_extractor": (["UNK"], ["UNK"]),
    "extractors.hypothesis_extractor": (["UNK"], ["UNK"]),
    "hypothesis.confidence_engine": (["signal", "event", "pattern", "hypothesis"], None),
    "hypothesis.validation_engine": (["UNK"], ["UNK"]),
    "memory.pattern_memory": (["UNK"], ["UNK"]),
    "ontology.event_types": (["event_type"], None),
    "ontology.unit_types": (["unit_type"], None),
    "ontology.behavior_types": (["behavior_type"], None),
    "ontology.pattern_types": (["pattern_type"], None),
    "ontology.relation_types": (["relation_type"], None),
    "ontology.signal_types": (["signal_type"], None),
    "ontology.resource_types": (["resource_type"], None),
    "ontology.hypothesis_types": (["UNK"], ["UNK"]),
    "patterns.anomaly_detector": (["signal_series"], None),
    "patterns.causal_engine": (["UNK"], ["UNK"]),
    "persistence.package_init": (["UNK"], ["UNK"]),
    "retrieval.hierarchy_retriever": (["node_id", "topic"], None),
    "schemas.signal_schema": (["signal_data"], None),
    "schemas.pattern_schema": (["pattern_data"], None),
    "schemas.relation_schema": (["relation_data"], None),
    "schemas.hypothesis_schema": (["hypothesis_data"], None),
    "schemas.memory_schema": (["UNK"], ["UNK"]),
    "signals.belief_signal_handler": (None, ["pattern", "working_memory_item"]),
    "utils.ids": (["prefix", "entity_type"], None),
    "utils.logger": (["name", "message"], ["logger"]),
    "utils.paths": (["path_kind", "relative_path"], None),
    "utils.timestamps": (["datetime"], None),
}

MODULE_MAP = {
    "argu_god": (["scientific_capability"], ["support"],
                 "codebase/modules/argu_god/engine/topic_store.py"),
    "astro_chart": (["UNK"], ["support"], "codebase/modules/astro_chart/module.json"),
    "codebase_atlas": (["UNK"], ["support"], "codebase/modules/codebase_atlas/module.json"),
    "common": (["UNK"], ["support"], "codebase/modules/common/module.json"),
    "content_planner": (["UNK"], ["support"], "codebase/modules/content_planner/module.json"),
    "data_vault": (["economic_capacity", "human_productivity",
                    "scientific_capability", "technological_capability",
                    "energy_and_resources", "infrastructure"], ["measure"],
                   "data/vault/manifest.json"),
    "digital_twins": (["infrastructure"], ["act"],
                      "codebase/modules/digital_twins/module.json"),
    "economy": (["economic_capacity"], ["act"],
                "codebase/modules/economy/module.json"),
    "graph_editor": (["UNK"], ["support"], "codebase/modules/graph_editor/module.json"),
    "graph_rag": (["UNK"], ["support"], "codebase/modules/graph_rag/module.json"),
    "model_discovery": (["scientific_capability"], ["support"],
                        "codebase/modules/model_discovery/module.json"),
    "orchestrator": (["UNK"], ["support"], "codebase/modules/orchestrator/module.json"),
    "recipie_maker": (["UNK"], ["support"], "codebase/modules/recipie_maker/module.json"),
    "simulators": (["UNK"], ["support"], "codebase/modules/simulators/module.json"),
    "stock_analyser": (["economic_capacity"], ["measure"],
                       "codebase/modules/stock_analyser/module.json"),
    "virtual_silicon": (["technological_capability"], ["act"],
                        "codebase/modules/virtual_silicon/module.json"),
}


def _cap_pointer(entry: dict) -> str:
    cid, owner = entry["id"], entry.get("owner", "")
    name = cid.split(".", 1)[1] if "." in cid else cid
    if name == "package_init":
        head = cid.split(".", 1)[0]
        base = ROOT / "codebase/kernel"
        cand = base / "__init__.py" if head == "core" else base / "persistence" / "__init__.py"
        return str(cand.relative_to(ROOT)) if cand.exists() else "codebase/kernel"
    if cid == "sim.capability_index":
        return CAP_MEASURE[cid][2]
    parts = owner.split(".")
    if parts and parts[0] == "kernel":
        cand = ROOT / "codebase/kernel" / Path(*parts[1:], name + ".py")
    elif parts and parts[0] == "simulators":
        cand = ROOT / "codebase/modules" / Path(*parts, name + ".py")
    else:
        cand = ROOT / "codebase/kernel" / Path(name + ".py")
    if cand.is_file():
        return str(cand.relative_to(ROOT))
    # owner-group directory fallback (still a real pointer)
    d = cand.parent
    return str(d.relative_to(ROOT)) if d.is_dir() else "codebase/kernel"


def remap_capabilities(entries: list[dict]) -> tuple[list[dict], list[str]]:
    report, out = [], []
    for e in entries:
        e = dict(e)
        changes = []
        owner_group = e.pop("pillars", None) or e.pop("owner_group", None) or ["UNK"]
        e["owner_group"] = owner_group
        if e["id"] in CAP_MEASURE:
            pillars, serves, ptr = CAP_MEASURE[e["id"]]
        elif e["id"] in CAP_SCIENTIFIC:
            pillars, serves, ptr = ["scientific_capability"], ["support"], _cap_pointer(e)
        elif e["id"] in CAP_INFRASTRUCTURE:
            pillars, serves, ptr = ["infrastructure"], ["support"], _cap_pointer(e)
        else:
            pillars, serves, ptr = ["UNK"], ["support"], _cap_pointer(e)
        if e.get("mission_pillars") != pillars:
            changes.append(f"mission_pillars {e.get('mission_pillars')}->{pillars}")
        e["mission_pillars"] = pillars
        e["serves_as"] = serves
        e["evidence_pointer"] = ptr
        if e["id"] in TBDFILL:
            ins, outs = TBDFILL[e["id"]]
            if ins is not None and "tbd" in (e.get("inputs") or []):
                changes.append(f"inputs {e['inputs']}->{ins}")
                e["inputs"] = ins
            if outs is not None and "tbd" in (e.get("outputs") or []):
                changes.append(f"outputs {e['outputs']}->{outs}")
                e["outputs"] = outs
        if e["id"] in DEPRECATE_NOW and e.get("status") != "DEPRECATED":
            e["status"] = "DEPRECATED"
            e["disposition"] = "DEPRECATED"
            e["strategic_value"] = 0
            note = (e.get("note") or "").strip()
            e["note"] = (note + " deprecated H72 per decision pack #6 "
                         "(approved 2026-12-13, reversible)").strip()
            e["strategic_rationale"] = "DEPRECATED; consumers=none; confidence=UNK (H72)"
            changes.append("status->DEPRECATED (decision pack #6)")
        # H84: label remaining UNK capabilities (evidence pointers already set).
        h84 = False
        if pillars == ["UNK"]:
            old_reason = e.get("mission_role_reason")
            og = set(e.get("owner_group") or [])
            if e.get("status") == "DEPRECATED":
                e["mission_role_reason"] = ("deprecated capability; pillar "
                                            "label retired with it (H84)")
            elif og & INFRA_OWNER_GROUPS:
                pillars = ["cross_cutting"]
                changes.append("mission_pillars UNK->cross_cutting (H84 infra)")
                h84 = True
            elif og == {"economy"}:
                pillars = ["economic_capacity"]
                changes.append("mission_pillars UNK->economic_capacity (H84 pilot track)")
                h84 = True
            elif og == {"twins"}:
                e["mission_role_reason"] = ("twin-track capability; CCI pillar "
                                            "mapping is a human decision (H84)")
            else:
                e["mission_role_reason"] = ("no CCI pillar claim sourced; "
                                            "retained UNK with reason (H84)")
            e["mission_pillars"] = pillars
            if pillars == ["UNK"] and e.get("mission_role_reason") != old_reason:
                changes.append("mission_role_reason added (H84)")
                h84 = True
        elif "mission_role_reason" in e:
            del e["mission_role_reason"]
        if changes:
            e["last_verified"] = H84_TODAY if h84 else TODAY
        report.append(f"{e['id']}: {'; '.join(changes) if changes else 'unchanged'}")
        # stable key order matching the existing flow-style entries
        ordered = {}
        for k in ("id", "owner", "inputs", "outputs", "event_triggers", "status",
                  "consumers", "note", "mission_level", "owner_group",
                  "mission_pillars", "serves_as", "evidence_pointer",
                  "mission_role_reason",
                  "disposition", "strategic_value", "strategic_rationale",
                  "evidence_confidence", "last_verified"):
            if k in e:
                ordered[k] = e[k]
        for k in sorted(set(e) - set(ordered)):
            ordered[k] = e[k]
        out.append(ordered)
    return out, report


def _flow(v) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(_flow(x) for x in v) + "]"
    if isinstance(v, str):
        import re as _re
        if (v == "" or any(c in v for c in ":#,[]{}") or v.strip() != v
                or _re.fullmatch(r"\d{4}-\d{2}-\d{2}", v)):
            return "'" + v.replace("'", "''") + "'"
        return v
    return str(v)


def dump_yaml(entries: list[dict]) -> str:
    head = """# capability_registry.yaml — activation registry (read-only inventory, no behavior change).
# Method (2026-09-15): one entry per .py under codebase/kernel/ (66 files at creation).
# KRN-01 (2026-11-28): DORMANT + consumers=[] + no planned-consumer note -> DEPRECATED.
# Empty stubs with no consumer are archived as DEPRECATED; statuses of capabilities
# activated later (relation retriever, validity, unit schema) are corrected below.
# `kernel/capability_registry.py:report()` reports exact counts for every iteration.
# Status evidence: rg "from kernel\\.|import kernel" over codebase/ + scripts/ (kernel-internal excluded).
# ACTIVE = hot research-loop path; PARTIALLY_ACTIVE = >=1 external importer but peripheral;
# DORMANT = zero external importers, tests-only, or 0-line stub. inputs/outputs best-effort (UNK = not sourced).
# Consumers key: research_loop, agent_loop, argu_god, stock_analyser, simulators, ops_tooling.
# H72 (2026-12-13): mission re-map — `pillars` (owner-group values) renamed to
# `owner_group`; `mission_pillars` = subset of the nine CCI pillars
# (ext/earth/capability_spec.PILLARS) or [UNK] for generic substrate;
# `serves_as` in {measure, act, support}; `evidence_pointer` = code path.
# core.package_init + schemas.hypothesis_schema deprecated per decision pack #6.
# H84 (2026-12-15): `cross_cutting` first-class for infrastructure owner groups
# (guard-enforced); economy-track caps -> economic_capacity; remaining UNK
# carries `mission_role_reason` (deprecated / twins-mapping / unsourced).
"""
    lines = [head]
    for e in entries:
        body = ", ".join(f"{k}: {_flow(v)}" for k, v in e.items())
        lines.append(f"- {{{body}}}")
    return "\n".join(lines) + "\n"


def frozen_ok() -> bool:
    return hashlib.sha256(FROZEN.read_bytes()).hexdigest() == FROZEN_SHA256


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    assert frozen_ok(), "popula_dyn descriptor changed vs H72 baseline!"
    import yaml
    entries = yaml.safe_load(YAML_PATH.read_text())
    new_entries, report = remap_capabilities(entries)
    for line in report:
        print(line)
    mod_report = []
    for slug, (pillars, serves, ptr) in sorted(MODULE_MAP.items()):
        p = ROOT / "codebase/modules" / slug / "module.json"
        d = json.loads(p.read_text())
        reason = UNK_MODULE_REASONS.get(slug) if pillars == ["UNK"] else None
        changed = (d.get("mission_pillars") != pillars or d.get("serves_as") != serves
                   or d.get("evidence_pointer") != ptr
                   or (reason is not None and d.get("mission_role_reason") != reason))
        mod_report.append(f"{slug}: mission_pillars={pillars} serves_as={serves} "
                          f"{'CHANGED' if changed else 'unchanged'}")
        if a.write and changed:
            d["mission_pillars"], d["serves_as"], d["evidence_pointer"] = pillars, serves, ptr
            if reason is not None:
                d["mission_role_reason"] = reason
            d["last_verified"] = H84_TODAY if reason is not None else TODAY
            p.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    for line in mod_report:
        print(line)
    assert frozen_ok(), "popula_dyn descriptor changed during remap!"
    if a.write:
        YAML_PATH.write_text(dump_yaml(new_entries), encoding="utf-8")
        print("written:", YAML_PATH)
    else:
        print("dry-run: nothing written (--write to apply)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
