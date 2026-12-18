# Rotating Intelligence Development System (RIDS)

Status: Stage 1 (manual Markdown coordination), initial scaffold.
Source: `legacy_project_docs/Streamline_agent_devpt.md` Prompts 1–5.

## Model
- **Development Council:** independent planning agents (expandable; prefixes
  H/C/G/X/D/M registered in `council/AGENT_REGISTRY.md`).
- **Human Development Director:** approves priorities, handouts, amendments and
  dispatch. Majority voting is not decision authority.
- **One implementation lane:** one coding agent implements approved batches and
  returns a consolidated evidence-bearing completion report.
- **Shared development memory:** this coordination layer references canonical
  project state; it never forks a second source of truth.

## Agent prefixes (independent number sequences)
- `H###` Claude — engineering architecture / implementation feasibility (reserved)
- `C###` ChatGPT — strategic intelligence / whole-system architecture
- `G###` Gemini — research / innovation / interdisciplinary modelling
- `X###` Grok — independent challenge / alternative approaches
- `D###` DeepSeek — technical reasoning / architecture and implementation review
- `M###` Muse — experimental ideas / creative exploration / critique

An individual agent can be added without changing existing prefixes. The prefix
records the original author permanently; reviewers/implementers never change it.
Each agent entry tracks provider, model/version, strengths, limitations, tools,
availability and last completed turn.

## Rolling baton cycle
1. Prepare/lock the next snapshot from canonical state after report ingestion.
2. Select the next eligible available agent; strategy determines work scope.
3. Agent receives the state packet, reviews intervening work, and outputs any of:
   new handouts, review findings, change requests/amendments, or an explicit
   no-change/no-handout decision.
4. Risk-based review (see `governance/REVIEW_POLICY.md`) and human approval.
5. Coding lane implements the approved batch and returns a completion report.
6. Ingest results, update canonical state if needed, generate next snapshot.
7. Next available agent takes the baton; returning agents receive changes since
   their last turn. No cycle waits for a rate-limited provider.

Original handouts are immutable; corrections are separate `PREFIX-CR###` change
requests and `PREFIX-REVIEW-###` review records with their own history.

## Context packet layers
1. Identity/mission/principles/vision.
2. Current architecture and relevant module docs.
3. Development ledger (IDs, authors, statuses, dependencies, outcomes).
4. Relevant recent completion reports and discoveries.
5. Outstanding state (issues, conflicts, pending approvals, blocked work).
6. Changes since this agent's last turn.

Archive remains complete; packets stay selective. Agents do not inspect source
code; they distinguish verified facts, assumptions, recommendations and open
questions.

## Governance links
- `governance/DEVELOPMENT_RULES.md` — operating rules
- `governance/HANDOUT_STANDARD.md` — handout format and immutability
- `governance/REVIEW_POLICY.md` — risk tiers and review modes
- `governance/COMPLETION_REPORT_STANDARD.md` — evidence bridge
- `governance/DECISION_REGISTER.md` — coordination decisions/amendments
- `council/ROTATION_POLICY.md` + `AGENT_AVAILABILITY.md`

## Progressive automation
Stage 1 manual Markdown; Stage 2 small validation/ingestion/packet scripts;
Stage 3 automated snapshots and packets; Stage 4 dependency graph, conflict
detection and review scheduling; Stage 5 PIE development council module with
provider integration. Human approval gates remain at every stage.
