# Implementation report X001 — AC-X07…X10 (from X_REVIEW.md)

Implementer: M (Muse) · Date: 2026-12-16 · Facts only; verification by C pass 1.

- **AC-X07 (confirm PARK AC-G01):** no action taken; bisection remains
  blocked pending explicit human git-archaeology authorization. Recorded.
- **AC-X08 (behavioural close_prep evidence): DONE at function level.**
  Direct call with title/status/detail/iteration_spec now returns a
  non-empty PLAN_STATE row (`| H99 | Synthetic Fixture | **complete
  (fixture)** | 2026-12-16 | …`), zero warnings, iteration_spec passed
  through. Remaining: MCP catalog exposure needs `opencode service
  restart` (this session's catalog is frozen at start) — after restart,
  re-run one `pie.handout_close_prep` with title to close fully.
- **AC-X09 (gate-probe 2024 INIT_REFUSED): OPEN by design.** Register +
  brief surfacing stand (SF-16); hard-fail inside frozen gate still needs
  unfreeze decision (popula_dyn manifest update) — human gate, not done.
- **AC-X10 (timers):** human enable action (`pie-backup.timer`,
  slow-tier) — not executed by agent; recorded for human gate packet.

Tests: targeted council suites green (pack/turn-init/cycle). No engine,
registry, or store edits in this step. Freeze hash untouched.

TURN COMPLETE IMPL-X001
