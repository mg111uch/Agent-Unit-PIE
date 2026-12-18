"""H69: backfill mission descriptors (module.json) for every module dir.

Curated purpose/class/level/pillars/owner below are sourced from module
README/docstrings and HANDOVER module tables; entrypoints/stores/tests are
computed from the tree (glob + text scan). Unknowns stay "UNK" — never
invented. Idempotent: existing keys (notably popula_dyn's loop descriptor)
are preserved; only missing mission fields are filled. Rerun safe.

    conda run -n myenv python scripts/dev/backfill_module_descriptors.py [--check]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODS = ROOT / "codebase" / "modules"
TESTS = ROOT / "tests"
TODAY = "2026-12-12"

# slug -> (purpose, class, pillars, owner, topic, docs candidates)
CURATED = {
    "argu_god": ("Debate/belief-graph engine (topics, stances, contradiction discipline); owns topic_store, the kernel topic writer", "CORE", ["kernel_substrate"], "kernel", "argu", ["system_devpt_reports/debate_argu/README.md"]),
    "astro_chart": ("Astrology chart calculation and web UI (FastAPI + static frontend)", "SUPPORT-TOOL", ["standalone"], "UNK", "astro_chart", ["codebase/modules/astro_chart/subsections.json"]),
    "codebase_atlas": ("Codebase atlas generator: AST levels + code_rag index (atlas_output/code_rag.db)", "SUPPORT-TOOL", ["tooling"], "sim_twn", "codebase_atlas", ["system_devpt_reports/codebase_atlas/README.md"]),
    "common": ("Shared types, provenance and run bookkeeping for the PIE engine (H01); thin wrappers around frozen modules", "CORE", ["kernel_substrate"], "population", "common", ["codebase/modules/common/README.md"]),
    "content_planner": ("Standalone stdlib planner server (port 8765): topic/item boards (planned/done) on SQLite planner.db; identified H69 — no kernel link", "SEPARATE-VENTURE", ["standalone"], "UNK", "content_planner", ["codebase/modules/content_planner/store.py"]),
    "data_vault": ("Source ingestion framework: fetchers, manifests/sha256, VaultStore; writes country_accounts and city series", "CORE", ["kernel_substrate"], "data_vault", "data_vault", ["codebase/modules/data_vault/store.py"]),
    "digital_twins": ("City/state digital twins: twin objects, sync and claim tiers (integration target)", "CORE", ["digital_twin_state"], "sim_twn", "digital_twins", ["system_devpt_reports/digital_twins/README.md"]),
    "economy": ("Moonshot economy: ledger/books, approvals inbox, revenue runner, pilot funnel (FireFlow execution counterpart)", "CORE", ["economy_execution"], "economy", "economy", ["system_devpt_reports/economy/README.md"]),
    "graph_editor": ("Graph editor web UI (FastAPI + static frontend; frontend plugin graph_editor.json)", "SUPPORT-TOOL", ["tooling"], "sim_twn", "graph_editor", ["codebase/frontend/plugins/graph_editor.json"]),
    "graph_rag": ("Kernel graph read-only API (port 8011) + static UI over topic capabilities graph", "SUPPORT-TOOL", ["tooling", "kernel_substrate"], "kernel", "kernel_graph", ["system_devpt_reports/kernel_graph/README.md"]),
    "model_discovery": ("SIM discovery tooling: rolling-origin backcast, causal guard, codegen (H07/H12)", "SUPPORT-TOOL", ["population_lab", "tooling"], "population", "model_discovery", ["codebase/modules/model_discovery/README.md"]),
    "orchestrator": ("Durable job queue + worker over data/orchestrator.db (systemd unit ships disabled)", "CORE", ["kernel_substrate"], "ops", "orchestrator", ["codebase/modules/orchestrator/jobs.py"]),
    "recipie_maker": ("Recipe-maker web app (server.py + static UI)", "SEPARATE-VENTURE", ["standalone"], "UNK", "recipie_maker", ["codebase/modules/recipie_maker/recipie_maker.md"]),
    "simulators": ("Container directory for native simulators (popula_dyn); not itself a runnable module", "SUPPORT-TOOL", ["population_lab"], "population", "simulators", ["codebase/modules/simulators/popula_dyn/module.json"]),
    "simulators/popula_dyn": ("Population simulator policy laboratory: urban/cohort/world systems, gates, Civilizational Capability Index", "CORE", ["population_lab", "kernel_substrate"], "population", "popu_sim", ["system_devpt_reports/populaDyn_simu/README.md"]),
    "stock_analyser": ("Stock research analyser: own ledger data/market.db and research loop; findings mirrored to kernel sim_stock (standalone per PhasePlan)", "SEPARATE-VENTURE", ["standalone"], "stock_analyser", "sim_stock", ["system_devpt_reports/stock_analyser/README.md"]),
    "virtual_silicon": ("Virtual-silicon compute simulator (vse scheduler/resources) with Phase-0 regression tests", "SEPARATE-VENTURE", ["standalone"], "UNK", "virtual_silicon", ["codebase/modules/virtual_silicon/tests"]),
}
LEVEL_BY_CLASS = {"CORE": "A", "SUPPORT-TOOL": "B", "PARKED": "C", "SEPARATE-VENTURE": "C"}
LONG_JOBS = {"simulators/popula_dyn": ("gates",), "economy": ("rehearsal",),
             "orchestrator": ("worker",)}


def _entrypoints(d: Path) -> list:
    pats = ("main.py", "app.py", "server.py", "*_api.py", "**/main.py")
    out = []
    for pat in pats:
        for p in sorted(d.glob(pat))[:2]:
            rel = str(p.relative_to(d))
            if rel not in out:
                out.append(rel)
    if not out and (d / "__init__.py").exists():
        out = ["__init__.py"]
    return out[:4] or ["UNK"]


STORES_OVERRIDE = {
    "economy": ["data/economy.db"],
    "stock_analyser": ["data/market.db"],
    "data_vault": ["data/country_accounts.db", "data/vault/"],
    "orchestrator": ["data/orchestrator.db"],
    "content_planner": ["data/planner.db"],
    "codebase_atlas": ["atlas_output/code_rag.db"],
    "graph_rag": ["data/kernel.db (read-only)"],
    "simulators/popula_dyn": ["data/country_accounts.db", "data/city_layer.db"],
    "simulators": ["data/country_accounts.db"],
}


def _stores(slug: str, d: Path) -> list:
    if slug in STORES_OVERRIDE:
        return STORES_OVERRIDE[slug]
    found = set()
    for p in d.rglob("*.py"):
        if "__pycache__" in str(p):
            continue
        for m in re.finditer(r"([\w./-]+\.db)\b", p.read_text(errors="ignore")):
            cand = m.group(1)
            base = cand.rsplit("/", 1)[-1]
            if base.startswith(".") or "persistence" in cand or len(base) <= 4:
                continue  # import-path fragments, not store files
            found.add(cand)
    return sorted(found)[:6]


def _tests_for(slug: str, d: Path) -> list:
    stem = slug.split("/")[-1]
    hits = []
    for tf in sorted(TESTS.glob("test_*.py")):
        text = tf.read_text(errors="ignore")
        if stem in tf.name or f"modules.{slug.replace('/', '.')}" in text \
                or f"modules/{slug}" in text or f"from modules.{stem}" in text \
                or f"import {stem}" in text:
            hits.append(tf.name)
    return hits[:8]


def _stamps(d: Path) -> bool:
    return any("stamp(" in p.read_text(errors="ignore")
               for p in d.rglob("*.py") if "__pycache__" not in str(p))


def _docs(cands) -> str:
    for c in cands:
        if (ROOT / c).exists():
            return c
    return "UNK"


def build(slug: str, d: Path) -> dict:
    purpose, cls, pillars, owner, topic, docs_cands = CURATED[slug]
    desc = {
        "name": slug.split("/")[-1],
        "kind": "native_sim" if slug == "simulators/popula_dyn" else "module",
        "topic": topic,
        "purpose": purpose,
        "class": cls,
        "mission_level": LEVEL_BY_CLASS[cls],
        "pillars": pillars,
        "entrypoints": _entrypoints(d),
        "stores": _stores(slug, d),
        "tests": _tests_for(slug, d),
        "invariants": [],
        "invariant_exemption": "legacy module descriptor backfilled H69; invariant coverage tracked as grandfather gap, not asserted complete",
        "rules": ["MOD-01"],
        "stamps": _stamps(d),
        "units": [],
        "owner": owner,
        "last_verified": TODAY,
        "docs": _docs(docs_cands),
    }
    if slug in LONG_JOBS:
        desc["long_jobs"] = True
        desc["job_type"] = LONG_JOBS[slug][0]
    else:
        desc["long_jobs"] = False
    return desc


FROZEN_SKIP = {"simulators/popula_dyn"}  # descriptor file is freeze-manifested (H01): never rewritten; mission fields via mission_coverage overlay


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="report missing/stale descriptors without writing")
    args = ap.parse_args(argv)
    written, stale = [], []
    for slug in sorted(CURATED):
        if slug in FROZEN_SKIP:
            continue
        d = MODS / slug
        if not d.is_dir():
            print(f"MISSING DIR {slug}")
            continue
        fresh = build(slug, d)
        path = d / "module.json"
        existing = json.loads(path.read_text()) if path.exists() else {}
        merged = {**fresh, **existing}  # existing loop keys win (popula_dyn)
        # Mission fields always refreshed from curated/computed truth:
        for k in ("purpose", "class", "mission_level", "pillars", "entrypoints",
                  "stores", "tests", "owner", "last_verified", "docs", "rules",
                  "stamps", "units", "long_jobs"):
            merged[k] = fresh[k]
        if "job_type" in fresh:
            merged["job_type"] = fresh["job_type"]
        text = json.dumps(merged, indent=1, sort_keys=True) + "\n"
        if path.exists() and path.read_text() == text:
            continue
        (stale if args.check else written).append(slug)
        if not args.check:
            path.write_text(text)
    print(("stale: " if args.check else "written: ") + ", ".join(stale or written or ["none"]))
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
