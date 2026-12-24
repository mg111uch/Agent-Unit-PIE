#!/usr/bin/env python3
"""Assemble the single-file Gemini attachment (ARCH-OPT follow-up)."""
from pathlib import Path
R = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
OUT = R / "batch_authoring/runs/batch11/PIE-GEMINI-OPT-2026-12-19.md"

HEADER = """# PIE-GEMINI-OPT-2026-12-19 — combined context (ONE attachment)

Purpose: follow-up architecture + optimization review by Gemini (G).
Paste COMMON_INSTRUCTION.md in the chat box, attach THIS file only,
then paste the delta in GEMINI_ARCH_OPT_PROMPT.md.

Assembly note (operator): a fresh Operator-Console Context pack was NOT
regenerated for this file. Instead the pack's core components are bundled
directly below, with one correction Gemini itself flagged in Batch 11:
PLAN_STATE.md is included FULL (not the old 300-line tail excerpt that
showed H27-H33 and hid H40-H89). The old pack PIE-CTX-AUTH-FFA5C57D48 is
superseded by this file for this turn.

## Contents and reading order
1. Outcome note (operator, 2026-12-19) — what Batch 11 actually settled
2. Batch 10 combined report (H85-H89 outcomes)
3. PLAN_STATE.md (full)
4. G_ARCH_REVIEW.md (Gemini's own Batch-11 blind review, AC-G01..G03)
5. M_ARCH_REVIEW.md (incl. the 3 Questions for Gemini/Grok at the end)
6. MCP_UNDERUSE_ANALYSIS.md
7. ARCH_D.md / OPTIMIZATION_B11.md / NOV_D.md / FORM_D.md (M+D rounds)
8. TOOL_CARD.md + TOOL_CATALOG.md + tool_usage_stats.md
9. DATA_INVENTORY.md + DATA_POLICY.md
10. Workflow graphs: council_cycle.json, handout_implementation.json,
    evidence_sweep.json

## 1. Outcome note (operator, 2026-12-19) — read first

Batch 11 is CLOSED. What happened to Gemini's proposals:
- AC-G01 (engine-drift bisection): DONE as D_006, then Packet B D_007/D_009.
  Root cause attributed to commit 787545e: Energy+Material systems default
  to demand mode when config has no `resources` block, replacing legacy
  flows (archived 5/512 -> 0/512). Joint 2x2 ablation restored anchor masks
  EXACTLY (dual1000 mask 18e94dd28cb8a3c0 count 5/512; dual100
  a00ac7cb1faf04ef count 336). Classification: intended H23 subsystem
  introduction with a silent config-compat default switch — not a
  mysterious drift. D_008 fix: energy.py normalize_mode default
  demand->legacy (materials.py shares the import). D_010 attribution
  APPLIED to h88_reconciliation.json. AC-G01 ledger item remains PARKED
  until operator decides fix follow-through / envelope restoration.
- AC-G02 (silent fallback 2024 G5 + K6a design): PARTIAL via D_002 safe
  half + D_007 design. Gate-level hard-fail probe still open under freeze.
- AC-G03 (drift sync / close_handout / RIDS): PARTIAL via D_002 + D_004
  spec/checklist + D_005 register REG-01..REG-26. Many REG dispositions
  recorded 2026-12-19 (REG-01 corrected, REG-02 confirmed, REG-14
  cross_cutting RATIFIED, REG-25 AC-M06 map authored, REG-26 RATIFIED);
  REG-03/13/16/23/24 and C4-owner items remain operator/counsel-gated.

Already APPLIED Phase-1/2 + optimization items (do NOT re-propose as new;
say EXTENDS <id> if you improve one):
- NOV-D01..D08 built: evidence_run, probe_stamp+tool-guard hook,
  delegated_ro bridge, consistency_ledger, bisect_replay,
  turn scope/manifest, md_section_patch, register_table.
- OPT items built: scripted close check (council_close_check.py), kickoff
  gate + decision packet, roster/standby preflight + member_unavailable
  edge, per-run TOOL_CARD, handout_finish/dev_scratch/anchor_read MCP
  tools, pack_probe --ledger-check/--require-field.
- ARCH increments built: tools/exposure.py single source (MCP_ALWAYS/
  NEVER/dormancy all delegate to it); lazy MessageStore/KernelDB handles;
  replay-parity CI gate (replay_parity_check.py in ci_local, live pass);
  GET /api/operator/catalog-stamp + catalog_meta generation counter in
  kernel.db (bumped by kernel_reload); graph-derived EDGE_TOKENS from
  council_cycle.json; kernel rename-node; ledger parity strict 88=88
  (parse_handouts extended to table rows, kernel synced +55 nodes,
  ledger_parity_check.py --strict rc=0); graph_projection_check.py
  (live ok, zero graph/synthesizer drift); data_inventory.py +
  data_budget_check.py (data/ = 5.5 GiB / 5,144 files, backups alone
  4.1 GiB — only flagged entry); gen_plan_state.py sidecar
  PLAN_STATE.generated.md (90 rows, 0 missing vs PLAN_STATE, 10
  section-era kernel-only ids H26-H33) — PLAN_STATE.md remains
  authoritative until migration decision.
- Council SM council_cycle:batch11 = done; handouts D_001..D_010 closed,
  iterations 120-128. Claude Batch-11 review and Batch 12 both HELD by
  operator (Batch 12 kickoff gate correctly fails: ack blank in
  runs/batch12/OPEN_ACTIONS.md).

Constraints still binding: SQLite-only persistence; popula_dyn/ext frozen
(sha 2ad5c0cc...); D8' one pre-registered mechanism per handout, strike-2
WAIT; D2 outreach sink, no live money/DSAR/console actions; high-risk
changes need two independent reviewers + human approval.

"""

PARTS = [
 ("2. Batch 10 combined report (H85-H89)",
  "system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md"),
 ("3. PLAN_STATE.md (FULL — authoritative handout ledger)",
  "system_devpt_reports/sim_twn/PLAN_STATE.md"),
 ("4. G_ARCH_REVIEW.md (Gemini Batch-11 blind review, AC-G01..G03)",
  "batch_authoring/runs/batch11/G_ARCH_REVIEW.md"),
 ("5. M_ARCH_REVIEW.md (Muse architecture review + 3 Questions for Gemini/Grok)",
  "batch_authoring/runs/batch11/M_ARCH_REVIEW.md"),
 ("6. MCP_UNDERUSE_ANALYSIS.md (56/93 tools dormant, causes ranked)",
  "batch_authoring/runs/batch11/MCP_UNDERUSE_ANALYSIS.md"),
 ("7a. ARCH_D.md (D architecture suggestions ARCH-D01..D07)",
  "batch_authoring/runs/batch11/ARCH_D.md"),
 ("7b. OPTIMIZATION_B11.md (merged M+D council-cycle optimization OPT-D01..D08)",
  "batch_authoring/runs/batch11/OPTIMIZATION_B11.md"),
 ("7c. NOV_D.md (D novel tool/hook/chain suggestions NOV-D01..D08)",
  "batch_authoring/runs/batch11/NOV_D.md"),
 ("7d. FORM_D.md (D formalization of workflow graphs FORM-D01..D08)",
  "batch_authoring/runs/batch11/FORM_D.md"),
 ("8a. TOOL_CARD.md (per-run exposed tools + shell equivalents)",
  "batch_authoring/runs/batch11/TOOL_CARD.md"),
 ("8b. TOOL_CATALOG.md (generated full tool catalog)",
  "system_devpt_reports/agent_core/TOOL_CATALOG.md"),
 ("8c. tool_usage_stats.md (dormancy ground truth)",
  "system_devpt_reports/agent_core/tool_usage_stats.md"),
 ("9a. DATA_INVENTORY.md (data/ = 5.5 GiB, backups 4.1 GiB)",
  "batch_authoring/runs/batch11/DATA_INVENTORY.md"),
 ("9b. DATA_POLICY.md (split proposal, retention counsel-gated REG-23)",
  "system_devpt_reports/sim_twn/DATA_POLICY.md"),
 ("10a. council_cycle.json (council workflow graph)",
  "data/workflows/council_cycle.json"),
 ("10b. handout_implementation.json (handout workflow graph)",
  "data/workflows/handout_implementation.json"),
 ("10c. evidence_sweep.json (evidence/bisection workflow graph)",
  "data/workflows/evidence_sweep.json"),
]

out = [HEADER]
for title, rel in PARTS:
    p = R / rel
    body = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else "MISSING ON DISK"
    fence = "json" if rel.endswith(".json") else "markdown"
    out.append(f"\n\n---\n\n# {title}\n\nSource: `{rel}`\n\n```{fence}\n{body}\n```\n")
OUT.write_text("".join(out), encoding="utf-8")
print(f"wrote {OUT} bytes={OUT.stat().st_size} parts={len(PARTS)}")
