# Review Policy

Risk-based review; human approval always required for dispatch.

| Risk | Example | Review requirement |
|---|---|---|
| Low | Isolated docs/tests | Author self-review |
| Medium | New module capability or module integration | One independent reviewer |
| High | Kernel, cross-module architecture, database changes, core interfaces, security, major restructuring, event transport, payments, permissions | Both other independent agents (or two reviewers) before/after as urgency allows; human approval, tests and recovery plan |

Review modes: continuity (dependencies/duplication), independent (design vs
requirements without assuming prior reasoning), red-team (failure modes,
unsupported assumptions, simpler alternatives, existing capability, provider/
database unavailability, reversibility), evolution (new opportunities).

For high-risk work reviewers assess independently before seeing each other's
conclusions. A red-team turn is encouraged to challenge rather than agree.
Findings are recorded as `PREFIX-REVIEW-###` referencing target IDs.
No-change conclusions are valid; no fault invention is required.
