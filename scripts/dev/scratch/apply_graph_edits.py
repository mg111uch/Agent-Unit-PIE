#!/usr/bin/env python3
"""Session formalization graph edits (2026-12-19): annotations + stock manual branch.
Surgical, topology-preserving except stock_analyser_dev manual branch."""
import json
from pathlib import Path

W = Path("/home/manigupt/Hello/Agentic_Unit_PIE/data/workflows")

def load(name):
    p = W / name
    return p, json.loads(p.read_text())

def save(p, d):
    p.write_text(json.dumps(d, indent=2) + "\n")

def node(d, nid):
    return next(n for n in d["nodes"] if n.get("id") == nid)

# --- 1. handout_implementation: receipt-sample verify + server_smoke edge annotation ---
p, d = load("handout_implementation.json")
v = node(d, "verify")
v.setdefault("actions", []).append(
    "verify_mode: receipt-sample first (probe_stamp/evidence_run receipts, "
    "hash-check + re-run ONE sampled probe); full rerun only on sample "
    "failure or auth/security-critical changes [pitfall: double-verification "
    "of subagent test runs — audit 2026-12-19 sink #1]")
v["mcp"] = ["pie.handout_step(compact)", "pie.gate_triage",
            "pie.check_before_edit", "probe_stamp check_run"]
for e in d["edges"]:
    if e[0] == "implement" and e[1] == "verify":
        e[3] = list(e[3]) + [
            "tool:server_smoke — ephemeral boot+probe+kill for server-touching "
            "handouts (skip with recorded reason if server untouched)"]
r = node(d, "recon")
r["mcp"] = ["pie.recon_pack", "pie.file_skeleton", "pie.who_imports",
            "pie.structured_read"]
save(p, d); print("handout_implementation ok")

# --- 2. council_cycle: receipt-sample on execute->close edge; kernel_query hint on blind_reviews ---
p, d = load("council_cycle.json")
b = node(d, "blind_reviews")
b.setdefault("actions", []).append(
    "kernel/stock topics: query facets first (scripts/dev/kernel_query.py "
    "--topic sim_stock --kind strategy_result) before reading prose docs")
for e in d["edges"]:
    if e[0] == "execute" and e[1] == "close":
        e[3] = list(e[3]) + [
            "verify: receipt-sample subagent test receipts (full rerun only "
            "on sample failure)"]
save(p, d); print("council_cycle ok")

# --- 3. stock_analyser_dev: manual branch (screen -> backtest -> review/journal -> MTM -> register) ---
p, d = load("stock_analyser_dev.json")
nodes = {n["id"]: n for n in d["nodes"]}
nodes["ingest"]["next"] = list(nodes["ingest"]["next"]) + ["manual_screen"]
d["nodes"] += [
    {"id": "manual_screen",
     "actions": ["research.manual_screen (P1+P5 candidates only, N500 or all-EQ + rs_pct20/weekly_pass/quality_score)",
                 "kernel_query --topic sim_stock --kind strategy_result (DO NOT re-test falsified strategies)"],
     "next": ["manual_backtest", "manual_review"],
     "pitfall": "screening patterns already falsified in kernel (placebo-dead) wastes journal months",
     "skip": "manual_screen_skipped:<reason>"},
    {"id": "manual_backtest",
     "actions": ["research.pattern_backtest --preregister then --run (frozen params, placebo, trials.jsonl append)",
                 "register strategy_result in sim_stock (verdict from net46+placebo)"],
     "next": ["manual_review"],
     "pitfall": "tuning params after seeing results; lookahead entry; survivorship universe (today's N500 on history)",
     "skip": "backtest_skipped:<reason> — journal-only track stays allowed but unpromoted"},
    {"id": "manual_review",
     "actions": ["frontend Manual tab: chart + pattern overlay (invalidation/target) + hover",
                 "POST /api/paper/manual/journal (take/reject; rejects logged too)"],
     "next": ["paper_mtm"],
     "pitfall": "hindsight cherry-picking — reject rows are mandatory data, not failures",
     "skip": "manual_review_skipped:<reason>"},
    {"id": "paper_mtm",
     "actions": ["research.manual_journal nightly (next-open entry, target/invalidation/time-stop exits, MTM + distance-to-invalidation)",
                 "update strategy_result nodes when journal verdict lands (>=30 closed: expectancy claim allowed)"],
     "next": ["register"],
     "pitfall": "quietly editing entry/exit prices after the fact — engine derives from bars, discretion logged separately",
     "skip": "paper_mtm_skipped:<reason>"},
]
save(p, d); print("stock_analyser_dev ok")

# --- 4. kernel_ops (legacy array format): label-only annotations ---
p, d = load("kernel_ops.json")
nodes = d["nodes"] if isinstance(d, list) else d.get("nodes", [])
changed = 0
for n in nodes:
    if isinstance(n, list) and len(n) > 1 and isinstance(n[1], str):
        if n[1].startswith("ORIENT:"):
            n[1] += "\nkernel_query facets/census before ad-hoc SQL (scripts/dev/kernel_query.py)"
            changed += 1
        if n[1].startswith("DOCTOR:"):
            n[1] += "\n+ registry ageing >90d + default-pins sha lines"
            changed += 1
save(p, d); print("kernel_ops labels changed:", changed)
