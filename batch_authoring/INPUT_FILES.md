# Batch 11 — Input Files and Run Order

Use this list for the first run. The workflow is reusable: next time change the
batch id, prior-batch pack and handout ids; keep the standards and prompts.

## 0. How each council member receives input

**Primary flow (web chats — Claude/ChatGPT/Gemini/Grok): paste + upload.**
Paste `COMMON_INSTRUCTION.md` in the message box, add the one-line role
delta (author / reviewer-for-H9x / consolidator), and upload **one** context
file: the Context-tab download (`PIE-CTX-B10-<hash>.md`). No per-member files,
no repeated bundles — the same uploaded file serves every member; only the
pasted role line changes. Reviewers work on their one handout inside
`CHATGPT_OUTPUT.md` (paste that handout's text in the message too).

**Fallback flow (single-file-only agents/APIs): bundle.** If an agent accepts
exactly one file and no separate message text, build a bundle (prompt first,
then corpus) and give that file alone:

```bash
# Claude authoring input (built; 33 sources, 0 missing):
conda run -n myenv python scripts/dev/context_pack_sm.py bundle \
  --preset authoring \
  --prompt batch_authoring/CLAUDE_PROMPT.md \
  --out batch_authoring/runs/batch11/CLAUDE_INPUT.md
# -> give CLAUDE_INPUT.md to Claude as the only attachment. Nothing else.

# ChatGPT review input: rebuild AFTER saving CLAUDE_OUTPUT.md, adding it:
conda run -n myenv python scripts/dev/context_pack_sm.py bundle \
  --preset review \
  --prompt batch_authoring/CHATGPT_PROMPT.md \
  --include batch_authoring/runs/batch11/CLAUDE_OUTPUT.md \
  --out batch_authoring/runs/batch11/CHATGPT_INPUT.md
# -> give CHATGPT_INPUT.md only. (The pre-built CHATGPT_INPUT.md without the
#    --include is the standards-only shell; do not send it before step 3.)

# Council turns H90-H94: one bundle per turn, handout via --include:
conda run -n myenv python scripts/dev/context_pack_sm.py bundle \
  --preset council_turn --prompt <turn_prompt.md> \
  --include <the one handout file> --out runs/batch11/TURN_<n>.md
```

Sections 1–7 below remain the corpus definition the presets encode
(`authoring`/`review`/`council_turn` in `council_manifest.py`); the bundle
commands above are how they are delivered.

**Output budget (binding):** Claude free tier truncates per-response output
(and walls after 5h usage). `CLAUDE_PROMPT.md` therefore caps the whole pack
at **≤2,000 words** (aim 1,600–1,900; 200–260/handout) with a named-`PARTIAL`
marker instead of silent truncation. If Claude stalls anyway,
`batch_authoring.json` routes `claude_authoring → author_fallback`: a standby
author (ChatGPT/Gemini/Grok) writes only the remainder. Live status + turn
table: operator console **Council** tab (`GET /api/operator/council`).

## 1. Build the Batch 10 context pack

**Preferred:** Operator Console → `/operator/#context` → **Batch 10 → Next
Batch** → **Download .md**. Save as:

```text
PIE-CTX-B10-<hash>.md
```

**CLI alternative** (writes the review draft, does not publish):

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
conda run -n myenv python scripts/dev/context_pack_sm.py draft \
  --preset batch10 --question "Author Batch 11 in one turn: review Batch 10, analyse the organism architecture and PDI, and propose five compact handouts H90-H94."
```

The command prints `pack_id` and `draft_path`. Use that file.

The pack already contains:

- the H85–H89 Batch 10 combined completion report;
- Architecture Core (blueprint, map, ownership, gaps, decision backlog, roadmap,
  phase-0 reconciliation, vision);
- current coordination state, `state_brief`, rules registry, `decisions.json`;
- the last 300 lines of `PLAN_STATE.md`.

It does **not** contain the governance standards or the agent-core reference;
attach those explicitly.

## 2. Attach to Claude (one message, one response)

Attach in this order, then paste `CLAUDE_PROMPT.md` as the message:

| # | File | Why |
|---|---|---|
| 1 | `PIE-CTX-B10-<hash>.md` | prior batch + architecture + current state |
| 2 | `pie_development_intelligence/governance/HANDOUT_STANDARD.md` | required handout structure and lifecycle |
| 3 | `pie_development_intelligence/governance/COMPLETION_REPORT_STANDARD.md` | completion-report fields |
| 4 | `pie_development_intelligence/governance/REVIEW_POLICY.md` | risk-based review and finding format |
| 5 | `pie_development_intelligence/governance/DEVELOPMENT_RULES.md` | non-negotiable development rules |
| 6 | `pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md` | council roles, turns, authorship |
| 7 | `pie_development_intelligence/README.md` | PDI layout and maturity |
| 8 | `system_devpt_reports/agent_core/README.md` *(recommended)* | orchestrator/tool/provider facts for architecture changes |
| 9 | `legacy_project_docs/Handouts/pie_batch10_handouts/H89_self_map_truth_ii.md` *(optional)* | one real handout as a density reference (Batch 10 handouts archived there 2026-12-16) |

**Do not attach:** the whole repository, `atlas_output/`, live stores, all five
Batch 10 handouts, or every previous combined report. The pack plus standards is
the corpus.

**Budget:** pack ≈99k tokens; standards + PDI + agent core ≈12k; prompt ≈2k.
If the context window is tight, drop #8 and #9 first; the pack + governance is
the minimum.

**Lean fallback** (if the 99k pack exceeds the context window): attach
`system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md`;
`organism_architecture/{organism_blueprint,architecture_map,ownership_interfaces,gaps_uncertainties,decision_backlog}.md`;
`pie_development_intelligence/state/{PROJECT_STATE,NEXT_TURN,OPEN_ISSUES,CONFLICT_REGISTER,HANDOUT_REGISTRY}.md`;
`generated_reports/state_brief.md`;
`system_devpt_reports/sim_twn/{rules_registry.md,decisions.json}`;
plus the governance files #2–#7. Drop vision, roadmap and phase-0 docs.

## 3. Save the Claude output

```text
batch_authoring/runs/batch11/CLAUDE_OUTPUT.md
```

Check before the human gate: exactly H90–H94, five handouts, final marker
present, no truncation.

## 4. Attach to ChatGPT

Attach in this order, then paste `CHATGPT_PROMPT.md`:

| # | File | Why |
|---|---|---|
| 1 | `runs/batch11/CLAUDE_OUTPUT.md` | the pack to review and improve |
| 2 | `pie_development_intelligence/governance/HANDOUT_STANDARD.md` | validate 12-section structure |
| 3 | `pie_development_intelligence/governance/REVIEW_POLICY.md` | review modes and finding ids |
| 4 | `pie_development_intelligence/council/ROTATION_POLICY.md` | who reviews, availability, turn rules |
| 5 | `pie_development_intelligence/council/AGENT_REGISTRY.md` | reviewer names/prefixes |
| 6 | `organism_architecture/architecture_map.md` *(optional)* | fact-check architecture claims |
| 7 | `organism_architecture/gaps_uncertainties.md` *(optional)* | verify gap/`UNK` claims |

ChatGPT does **not** need the 99k pack. Give it the Claude output plus standards.
Attach #6/#7 only if you want independent fact-checking rather than internal
consistency review.

## 5. Save the ChatGPT output

```text
batch_authoring/runs/batch11/CHATGPT_OUTPUT.md
```

It must contain the five improved handouts, the sequential council review table,
one copy-paste reviewer prompt per turn, consolidation rules and the readiness
checklist.

## 6. Council review turns

Run one turn at a time, H90 → H94. Attach to each reviewer only:

- their one handout (from `CHATGPT_OUTPUT.md`);
- the architecture/PDI slice named in their turn prompt;
- the prior accepted decisions that constrain it.

Record each return as:

```text
runs/batch11/council_turn_<n>.json
```

with `{"review_round": {"handout": "H90", "reviewer": "Gemini", "verdict": "...", "findings": [...]}}`.
Do not run the next turn until the previous one is recorded. This is what the
`council_rotation` state enforces.

## 7. What changes next time

Only three variables change: batch id, prior-batch pack, and handout ids. The
prompt templates, standards list, state graph and runbook stay fixed. See
`data/workflows/batch_authoring.md`.

## 8. Module questions (single-module council runs)

For one module at a time, build a shared context pack from a JSON config and
paste a thin per-member delta instead of per-member attachments. Runbook:
`MODULE_QUESTIONS.md`; delta template: `QUESTION_TEMPLATE.md`.
