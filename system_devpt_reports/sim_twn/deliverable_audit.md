# Deliverable-Existence Audit (H85, generated — do not hand-edit)

Regenerate: `conda run -n myenv python scripts/dev/check_deliverables.py` · Guard: `--check` (rule CLM-01).

References examined: **650** (0 ⇒ red). By outcome: {'EXISTS': 197, 'MOVED': 358, 'UNVERIFIABLE': 90, 'MISSING': 5}. By type: {'FILE': 411, 'JOB': 91, 'COMMAND': 9, 'RULE': 120, 'ARTEFACT': 16, 'TEST': 1, 'MODULE': 2}.

## MISSING items (severity → proposed resolution: see deliverable_resolutions.json)

- `Age5GroupSex_Medium.csv` [FILE] (H68 s10 line 77) severity S3 — not found: Age5GroupSex_Medium.csv
- `downloads.json` [FILE] (H68 s10 line 76) severity S3 — not found: downloads.json
- `economy_pre_h57_20261210T143142Z.db` [FILE] (H57 s10 line 81) severity S3 — not found: economy_pre_h57_20261210T143142Z.db
- `human_inputs.json` [FILE] (H70 s10 line 85) severity S3 — not found: human_inputs.json
- `human_inputs.json` [FILE] (H75 s10 line 24) severity S3 — not found: human_inputs.json

## MOVED (358 unique refs shown first 40)

- `smoke_kernel.py` → found at scripts/kernel/smoke_kernel.py (H40)
- `plugin_routes.py` → found at codebase/agent_core/server/plugin_routes.py (H40)
- `backup.py` → found at scripts/ops/backup.py (H40)
- `check_db_copy.py` → found at scripts/ops/check_db_copy.py (H40)
- `silent_fallbacks.md` → found at system_devpt_reports/silent_fallbacks.md (H40)
- `master_handout.md` → found at system_devpt_reports/sim_twn/pie_batch9_handouts/master_handout.md (H40)
- `check_db_copy.py` → found at scripts/ops/check_db_copy.py (H40)
- `PROJECT_RULES.md` → found at system_devpt_reports/sim_twn/PROJECT_RULES.md (H40)
- `kernel/README.md` → found at EXTERNAL ../reddit-clone/README.md (H40)
- `kernel/usage.md` → found at system_devpt_reports/kernel/usage.md (H40)
- `03_loopholes_and_suggestions.md` → found at system_devpt_reports/03_loopholes_and_suggestions.md (H40)
- `PLAN_STATE.md` → found at system_devpt_reports/sim_twn/PLAN_STATE.md (H40)
- `backend/package.json` → found at EXTERNAL ../reddit-clone/package.json (H41)
- `middleware/auth.js` → found at EXTERNAL ../reddit-clone/backend/routes/auth.js (H41)
- `agentAuth.js` → found at EXTERNAL ../reddit-clone/backend/middleware/agentAuth.js (H41)
- `lib/secrets.js` → found at EXTERNAL ../reddit-clone/backend/lib/secrets.js (H41)
- `secrets.test.js` → found at EXTERNAL ../reddit-clone/backend/tests/secrets.test.js (H41)
- `lib/roles.js` → found at EXTERNAL ../reddit-clone/backend/lib/roles.js (H41)
- `roles.test.js` → found at EXTERNAL ../reddit-clone/backend/tests/roles.test.js (H41)
- `roles_migration.test.js` → found at EXTERNAL ../reddit-clone/backend/tests/roles_migration.test.js (H41)
- `middleware/requestLog.js` → found at EXTERNAL ../reddit-clone/backend/middleware/requestLog.js (H41)
- `backend/SECURITY_CHECKLIST.md` → found at EXTERNAL ../reddit-clone/backend/SECURITY_CHECKLIST.md (H41)
- `database/updated_at.js` → found at EXTERNAL ../reddit-clone/backend/database/updated_at.js (H41)
- `roadmap.md` → found at EXTERNAL ../reddit-clone/roadmap.md (H41)
- `fireflow_app/README.md` → found at EXTERNAL ../reddit-clone/README.md (H41)
- `routes/businesses.js` → found at EXTERNAL ../reddit-clone/backend/routes/businesses.js (H41)
- `fireflow_app/roadmap.md` → found at EXTERNAL ../reddit-clone/roadmap.md (H41)
- `master_handout.md` → found at system_devpt_reports/sim_twn/pie_batch9_handouts/master_handout.md (H41)
- `PROJECT_RULES.md` → found at system_devpt_reports/sim_twn/PROJECT_RULES.md (H41)
- `PLAN_STATE.md` → found at system_devpt_reports/sim_twn/PLAN_STATE.md (H41)
- `modules/economy/outreach.py` → found at codebase/modules/economy/outreach.py (H42)
- `backend/outreach_policy.md` → found at EXTERNAL ../reddit-clone/backend/outreach_policy.md (H42)
- `tests/outreach_h42.test.js` → found at EXTERNAL ../reddit-clone/backend/tests/outreach_h42.test.js (H42)
- `outreach_policy.md` → found at EXTERNAL ../reddit-clone/backend/outreach_policy.md (H42)
- `tests/outreach_transport.test.js` → found at EXTERNAL ../reddit-clone/backend/tests/outreach_transport.test.js (H42)
- `reddit_clone-2026-12-05T08-08-27-333Z.db` → found at EXTERNAL ../reddit-clone/backend/backups/reddit_clone-2026-12-05T08-08-27-333Z.db (H42)
- `roadmap.md` → found at EXTERNAL ../reddit-clone/roadmap.md (H42)
- `backend/outreach_policy.json` → found at EXTERNAL ../reddit-clone/backend/outreach_policy.json (H42)
- `economy/README.md` → found at EXTERNAL ../reddit-clone/README.md (H42)
- `fireflow_app/README.md` → found at EXTERNAL ../reddit-clone/README.md (H42)

## H42 outreach-policy trace

Documents exist as `../reddit-clone/backend/outreach_policy.md` + `.json` (+ `backend/lib/outreach_policy.js`) in the sibling FireFlow repo; no copy exists in this repository (find + backup-manifest search 2026-12-15). H42 §10 claimed `backend/outreach_policy.md` delivered — true in the FireFlow repo, absent here. Classification: MOVED (external repo). Proposed correction (not applied): cite the external path in PIE docs/registry; generate counsel-facing copies only on human approval.
