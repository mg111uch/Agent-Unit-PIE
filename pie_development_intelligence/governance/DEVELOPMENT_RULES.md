# Development Rules

1. No agent owns PIE's architecture. All may challenge decisions; challenges use
   explicit proposals/change requests with reasoning.
2. No agent is permanently privileged by provider or specialization.
3. No development cycle waits for a rate-limited/unavailable agent.
4. Every returning agent receives the current snapshot plus changes since its
   last turn.
5. Every agent may review, create, amend or reject proposals; no-change is valid.
6. Original handouts are immutable; amendments are separate traceable change
   requests; rejected ideas are preserved with reasons.
7. One authoritative project state and one active implementation lane initially.
   `PLAN_STATE.md`, State Brief, `decisions.json`, `rules_registry.json` and
   module docs remain canonical; this directory references them, never duplicates
   them as competing sources.
8. No implementation without human approval. Coding agent implements specified
   scope only; discoveries are reported separately.
9. Implementation claims require test/evidence and explicit verification status;
   distinguish COMPLETE/PARTIAL/BLOCKED/FAILED/NOT_STARTED and implementation
   confidence. Planning agents distinguish verified facts, assumptions,
   recommendations and open questions.
10. No handout is required when no valuable work is identified.
11. Planning agents do not inspect source code and must not pretend to; their
    evidence is supplied documentation/reports.
12. Do not create new stores or modules for coordination without classification
    in project store/module registries and an approved handout.
