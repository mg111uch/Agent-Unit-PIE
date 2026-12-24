# Gemini follow-up prompt — architecture + optimization + dev tools (paste-ready)

Paste order in Gemini chat:
1. `system_devpt_reports/sim_twn/batch_authoring/COMMON_INSTRUCTION.md` (whole file)
2. Upload ONE `.md` only (web-agent limit). Build it locally first by
   concatenating, in this order, into a single file `PIE-GEMINI-OPT-<date>.md`:
   a) Fresh Context pack (Operator Console → Context → Claude Authoring
      Input → Build pack → Download) — replaces Batch-11 pack
      `PIE-CTX-AUTH-FFA5C57D48`; must include FULL `PLAN_STATE.md` head
      (H85–H89 rows, not the old H27–H33 tail excerpt).
   b) `runs/batch11/G_ARCH_REVIEW.md` (your own Batch-11 output — for continuity)
   c) `runs/batch11/M_ARCH_REVIEW.md` §Questions for Gemini/Grok (3 questions
      you were asked but Batch 11 never collected your answers to)
   d) `runs/batch11/MCP_UNDERUSE_ANALYSIS.md`
   e) `runs/batch11/ARCH_D.md` (ARCH-D01…D07) · `OPTIMIZATION_B11.md`
      (OPT-D01…D08 + M1–M10) · `NOV_D.md` (NOV-D01…D08) · `FORM_D.md`
      (FORM-D01…D08) · `TOOL_CARD.md`
   f) `runs/batch11/DATA_INVENTORY.md` + `system_devpt_reports/sim_twn/DATA_POLICY.md`
   g) `system_devpt_reports/agent_core/TOOL_CATALOG.md` (generated catalog;
      exposure counts) + `tool_usage_stats.md` if present (dormancy evidence)
   h) `data/workflows/council_cycle.json` + `handout_implementation.json`
      + `evidence_sweep.json` (graph form of the process)
   i) One-page outcome note added by operator: D_006 attribution
      (commit `787545e`, mode-default switch), D_008 fix, D_010 applied;
      Phase-1/2 items already built (exposure.py, lazy DB handles,
      replay-parity CI gate, catalog-stamp, ledger parity 88=88,
      graph_projection_check, gen_plan_state sidecar, data_budget_check).
      State explicitly which NOV/OPT/ARCH items are ALREADY APPLIED so
      Gemini does not re-propose them as new.
   Do NOT attach source code trees or DBs. If a claim needs code, mark `UNK`
   and name the exact file/symbol needed (see §4).
3. Paste the delta below verbatim.

---

Role: G (Gemini), FOLLOW-UP ARCHITECTURE + OPTIMIZATION reviewer.
NOT blind: your Batch-11 pack-only review (AC-G01…G03) and the M/D
optimization rounds above are hypotheses for you to test, not conclusions
to echo. Disagree freely where pack evidence is weak. Produce ONE reply,
≤2,000 words, tables/terse bullets only, in these 4 sections. End:
TURN COMPLETE ARCH-OPT-GEMINI

## 1. Answer M's three uncollected questions (Batch 11, `M_ARCH_REVIEW.md`)
Q1. AC-M01 (engine-drift bisection) vs AC-M03 (one live loop): which first,
    and can the organism learn from reality while its science core cannot
    reproduce H10? (Note operator outcome in attachment §i — judge the
    sequencing rule, not just the outcome.)
Q2. AC-M04: is ACTIVE-upgrading `sim.capability_index` honest at 3/9
    pillar coverage, or is PARTIALLY_ACTIVE correct?
Q3. Any P0 decision (`ORG-D01…D07`) you would force before any Batch-12
    handout touches C1/C5/C2? Name the decision + owner + evidence.

## 2. Independent architecture review (challenge ARCH-D01…D07)
For each ARCH-D item: agree / disagree / UNK, one-line pack evidence
(file + heading, never line numbers), and what evidence would change your
verdict. Then add any architecture risk ARCH-D missed that IS visible in
the pack (e.g. truth split across kernel.db / PLAN_STATE.md / graph JSON /
generated docs; MCP-vs-FastAPI dual surface; silent default changes like
`787545e`; eager DB opens at import; `data/` gravity — 5.5 GiB, `backups`
4.1 GiB; synthesizer duplicating graph state). Respect constraints:
SQLite-only persistence, frozen `popula_dyn/ext`, D2 sink / D8′ strike
discipline, no live money/outreach/DSAR. `NO_CHANGE_REQUIRED` is a valid
verdict per item — never manufacture work.

## 3. Optimization + NEW developer tools (the M/D ritual, for you)
M and D were asked, every round: (a) what slowed this cycle, (b) propose
concrete tools/hooks/chains so the next cycle is cheaper. Do the same,
INDEPENDENTLY, for three distinct users — say which user per tool:
 (i) web council agent (you/X/C: one `.md` attachment, paste-only, no repo,
     no execution) — e.g. pack slicers, citation/hash checkers, turn-bundle
     manifests, evidence digests you can verify by reading;
 (ii) M coordinator (native + pie MCP tools, shell) — e.g. close
     transactions, kickoff gates, probe bundles, ledger parity;
 (iii) D delegated subagent (shell/scripts only, no pie namespace) —
     e.g. read-only bridges, evidence runners, bisect matrices.
Deliverable: ranked table of 5–8 tools. Columns: ID (`OPT-G##`/`NOV-G##`)
| user (i/ii/iii) | problem it kills (cite pack evidence: turns, tokens, manual
re-probes, dormant tools 56/93, pack size ~126k tokens) | input → output |
effort S/M/L | risk if deferred | what proves it unnecessary.
Rules: (1) If a NOV-D/OPT-D item already covers it, mark EXTENDS <id> and
say what changes; do not re-sell applied items as new (see attachment §i).
(2) Prefer extending existing modules/scripts over new engines.
(3) Every tool needs a falsifier/negative control or a probe command.
(4) Separate one-line mechanical hygiene (auto-append receipts, stamps)
from judgement calls (IMP-style) — propose how each is recorded and who
triages it; nothing auto-applies.

## 4. Files you still need (UNK resolution list)
List exact paths/symbols whose absence forced `UNK` above, grouped:
must-have for architecture verdicts vs nice-to-have. Consider at least:
full `PLAN_STATE.md`, `PIE_SNAPSHOT_001.md`, `DECISION_REGISTER.md`,
`codebase/agent_core/tools/harness_tools*.py`, `mcp_server.py` exposure
code, `scripts/ops/ci_local.py` + `freeze_manifest.py`,
`scripts/dev/{packet_probe,council_close_check,replay_parity_check,
ledger_parity_check,graph_projection_check,evidence_run}.py`,
`data/reports/must_be_true_ledger.json`, `system_devpt_reports/00_README_master.md`.
Say for each: which single question it would settle, and whether a
generated excerpt/digest would suffice instead of the raw file.

## 5. What would prove this review wrong
3 bullets max: the specific document, count, or live probe that, if shown,
reverses your top verdict and your top-ranked tool.
