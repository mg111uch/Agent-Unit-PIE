# PIE Development Intelligence

External coordination layer for the rotating AI Development Council.
Source proposal: `legacy_project_docs/Streamline_agent_devpt.md` (Prompts 1–5).

## Purpose
Coordinate multiple planning agents (Claude/ChatGPT/Gemini/Grok/DeepSeek/Muse and
future registered agents) that design and review PIE work. One human approves;
one coding lane implements. This directory coordinates planning only: it is not
PIE runtime architecture and does not replace authoritative project documentation.

## Canonical sources (do not duplicate)
- Overall handover: `HANDOVER.md`
- Handout/state ledger: `system_devpt_reports/sim_twn/PLAN_STATE.md`
- Generated state brief: `generated_reports/state_brief.md`
- Decisions: `system_devpt_reports/sim_twn/decisions.json`
- Rules/guards: `system_devpt_reports/sim_twn/rules_registry.json`
- Handout lifecycle: `data/workflows/handout_implementation.md` + `scripts/dev/handout_sm.py`
- Module descriptors/status: `codebase/modules/<m>/module.json`, module READMEs/status docs
- Historical handouts/reports: `system_devpt_reports/sim_twn/pie_batch*`,
  `system_devpt_reports/sim_twn/Handouts_completion_review/`
- Source chat: `legacy_project_docs/Streamline_agent_devpt.md`

## Layout
- `ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md` — governing specification
- `council/` — agent registry, rotation, availability
- `governance/` — rules, handout/report standards, review policy, decision register
- `state/` — pointers/templates for project state, registry, issues, next turn
- `snapshots/` — immutable context snapshots supplied to agents
- `agent_packets/current/` — active turn briefs
- `agent_packets/context/drafts/` — human-review drafts of deterministic Council Context Packs
- `agent_packets/context/published/` — approved, immutable context packs (human-gated publish)
- `organism_architecture/` (repo root) — conceptual organism blueprint docs

## Maturity
Stage 1: manual Markdown coordination. Stage 2+ scripts/module only after the
process is validated. Human approval remains mandatory for every batch.
