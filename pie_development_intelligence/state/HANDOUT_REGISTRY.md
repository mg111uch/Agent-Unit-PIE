# Handout Registry (Coordination View)

Authoritative existing history: `system_devpt_reports/sim_twn/PLAN_STATE.md`
(H01–H89 ledger), `Handouts_completion_review/` (batch reports), and
`pie_batch*/` handout files. Last completed: H89 (Batch 10 complete
2026-12-16). Next: Batch 11 council cycle (G review done 2026-12-16,
implementation in progress; DeepSeek standby-authored handouts
D_001–D_005 — H-series ids are reserved for Claude-authored handouts).

This coordination registry tracks rotating-council artifacts. Stage 1 seeds
rows manually; Stage 2 adds a validator/ingest script. Do not duplicate full
PLAN_STATE rows here.

| ID | Author | Prefix | Snapshot | Status | Risk | Dependencies | Reviews/CRs | Evidence/Report |
|---|---|---|---|---|---|---|---|---|
| H40–H85 | Claude | H | legacy | complete (see PLAN_STATE) | varied | — | historical | batch reports |
| H86–H89 | Claude | H | PIE_SNAPSHOT_001 | complete (Batch 10, 2026-12-15/16) | varied | H85 | council review (H89) | `H85_H89_BATCH10_combined_report.md` |
| D_001–D_005 | DeepSeek (standby; H skipped-unavailable) | D | PIE_SNAPSHOT_001 | D_001–D_005 complete 2026-12-17/18 (see PLAN_STATE, iterations 120–124); Batch 11 council cycle CLOSED 2026-12-18 (selection A-first recorded); D_006 Packet A bisection complete 2026-12-18 (iteration 125; attributed `787545e` demand-mode defaults); D_007 Packet B design complete 2026-12-18 (iteration 126); D_008 resources-mode fix complete 2026-12-19 (iteration 127, parity exact); D_009 Packet B implementation complete 2026-12-19 (iteration 128, fixture loop observed synthetic, cleaned) | TBD | AC-G01…G03 items | M/G/X blind ✓, C synthesis ✓, D review ✓ | `batch_authoring/runs/batch11/DEEPSEEK_OUTPUT.md` |

New artifact naming:
- Handouts: `handouts/<PREFIX>/<ID>_<slug>.md`
- Reviews: `reviews/<PREFIX>/<PREFIX>-REVIEW-<n>.md`
- Change requests: `change_requests/<PREFIX>/<PREFIX>-CR<n>.md`
- Completion reports: `completion_reports/CR<start-end>.md`
- Agent assessments/checkpoints: `agent_assessments/<agent>/`
