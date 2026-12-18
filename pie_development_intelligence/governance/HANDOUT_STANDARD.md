# Handout Standard

Every new handout uses its author prefix and independent sequence
(`H###` Claude, `C###` ChatGPT, `G###` Gemini, `X###` Grok, `D###` DeepSeek,
`M###` Muse). Do not reuse legacy numbers for a different author.

Required structure:
1. Metadata — Author, Prefix/ID, Batch, Target module, Risk level, Dependencies,
   Related handouts, Snapshot used, Status.
2. Objective.
3. Current Context — cite existing docs; separate facts vs assumptions.
4. Required Changes — expected result, scope boundaries.
5. Architectural Constraints — what must be preserved/not changed.
6. Functional Requirements.
7. Integration Requirements.
8. Documentation Requirements — module READMEs/status/PLAN_STATE updates.
9. Testing Requirements — measurable validation/regression checks.
10. Acceptance Criteria — measurable conditions.
11. Completion Report Requirements.
12. Stop/report conditions — contradictions, missing prerequisites, human gates.

Rules:
- No assumptions presented as code facts; planning agents have no code access.
- Reference existing documentation rather than inventing existing functionality;
  avoid duplicate implementation instructions across handouts.
- Specify expected outcomes, not merely implementation hints.
- Do not authorize scope expansion without human approval.
- Never silently change an accepted architectural decision; submit a decision
  proposal/change request for approval.
- Lifecycle statuses: `PROPOSED → APPROVED → DISPATCHED → IMPLEMENTED → VERIFIED`
  plus `BLOCKED`, `REJECTED`, `SUPERSEDED`. Implementation reported complete is
  not verified until evidence and acceptance criteria are evaluated.
- Coding-lane lifecycle remains `data/workflows/handout_implementation.md`.
