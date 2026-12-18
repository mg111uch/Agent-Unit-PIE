# COMBINED COMPLETION REPORT — Batch 8 — 2026-12-14

Execution mode: silent steps until validate, single session (user choices at initialize, carried per handout; per-handout validate reports ≤200 words). Host notes: one heavy job at a time; `pie.handout_kickoff`/`handout_step`/`close_handout` (dry-run→apply) drove every close; shell `handout_sm.py` remained the SM writer. Execution split: H75/H76 and the H79 close-out in the main session; H77/H78 and H79 Steps A–C by a parallel agent session on 2026-12-14 — all artifacts audited against files/SM/CI records before acceptance (H79 verdict ruled in the main session, see below).

## Summary

| ID | Status | Criteria | Tests at close | Docs updated | Open items |
|---|---|---|---|---|---|
| H75 | PASS | 75-1…75-10 MET | full 743 passed/3 skipped | economy README §6b, runbook, Brief, PLAN_STATE | human review of offer wording/prices; HA26 human_inputs; D2 counsel |
| H76 | PASS | 76-1…76-10 MET | full 749 passed/3 skipped (delta+full) | h76 report, dependency_triage, SEC-01, Brief security, external SECURITY_CHECKLIST | human-run commit plan (external lockfiles); Next-16 + sqlite3-major decisions; register expiry 2027-01-14 |
| H77 | PASS | 77-1…77-10 MET | affected 403 pass (per §10); delta/full PASS | integrity chain, Brief ops.audit_chain, healthcheck red, registry conversions, HANDOVER | pilot_events chain activates on first live event; proposals chaining deferred |
| H78 | PASS | 78-1…78-10 MET | full 764 passed (per addendum) | 9 status docs regenerated, parity gate fix, capability registry +8, twin tiers, validation via embeddings | 14 VERIFY READMEs (one-by-one anchoring); frozen-layer tier overlay caveat |
| H79 | PASS (process); mechanism **FAILURE** | 79-1…79-10 MET as written (79-2 not triggered); verdict FAILURE per pre-registered falsifier | full 772 passed/3 skipped | preregistration, D8′ first-application §5, validation ledger, READMEs, MECH-01, PLAN_STATE | stop-rule strike 1/2; K1 redesign needs age-schedule sourcing; G10 shock variance (K4 card) |

Full-tier gate at batch close (latest record): overall=pass at 2026-12-14T09:36:18+00:00 —
fast tier 148 passed; full not-slow **772 passed, 3 skipped**; fireflow jest+bun pass.
Test-count progression across the batch: 743 (H75) → 749 (H76) → 764 (H78 addendum) →
772 (H79). Every handout closed on its own delta+full evidence (no x-10 PARTIAL
formalities this batch — the Batch 7 pattern was retired by running full tier per handout).

Batch-8 exit outcomes (by handout goal): offers productized with QC/pricing defined but
still PROPOSED pending human inputs (H75) · FireFlow advisories cut 100→49 remaining with
every remainder registered+guarded, no majors taken (H76) · approvals/pilot decision
records hash-chained live and OPS-04 VERIFIED, MANUAL rules 7→3 (H77) · docs self-map
honest (parity 2 PASS/0 FAIL, freshness by generation, twin tiers corrected, embeddings
evaluated without retuning) (H78) · first D8′ mechanism attempted under protocol and
**rejected by its own pre-registered falsifier**, ablation baseline reproduced exactly
(H79).

## Inter-handout changes (user-directed / structural)

- Execution modes per handout: silent-until-validate + single session (initialize choices,
  carried; H77/H78 parallel session kept the same modes).
- Approval uses: H75 "approve H75"; H76/H77/H79 "move to next/H79" (H79 SM decision recorded
  as *let Step A decide*); H77 live approvals migration and H78 `.env`-skip ratification
  recorded explicitly 2026-12-14 after dry-run/evidence.
- No-agent-git rule held all batch: external FireFlow commits left as a human-run plan
  (H76); kernel/registry edits uncommitted by design.
- `close_handout` dry-run→confirm executed every close (section10 + PLAN_STATE + iteration
  record + Brief regen + parity in one transaction); SM still advanced node-by-node
  (9 advances/handout — `handout_drive` formalization remains a Batch 9 candidate).

## Per-handout completion blocks (condensed from §10; full text in each handout file)

### H75 — PASS — 2026-12-14 · Offer productization & human-led pilot kit (SD-050)

Criteria 75-1…75-10 all MET. Third template `catalogue_cleaning_100`; `offers.py` single
source: 3 packs (supplier ₹3,500–5,000; price ₹1,750–2,500; catalogue ₹2,389–3,333.33, all
PROPOSED, margin-gate ok, agent-first+human-QC basis), QC per SKU mapped to `qc.py`
(SLA 90% proposed, redo-once + 50/100% refund ladder; readiness flips only from filled
`human_inputs.json` — tested UNKNOWN), fail-closed `assemble_sku` for all SKUs, 3
hypothesis-tier pricing experiments (min-N 30), 8 pilot-kit docs from one source (opt-out,
D2-pending, D10-manual, nothing sent; banned-claim + ₹-traceability tests). Prospect fit
17 supplier / 1 catalogue / 1 price-lead / 1 unmapped. Brief: offers_ready=3,
qc_defined_proposed=true. Tests: test_h75_offers 12, affected 59, delta+full PASS (743/3).
Open: human wording/price review; HA26; D2.

### H76 — PASS — 2026-12-14 · FireFlow dependency remediation (SD-052)

Criteria 76-1…76-10 all MET. Fresh audit reproduced H51 exactly (50+50; fix-now 30; the 2
unaccounted = `next`+`postcss` defer rows). Grouped non-major `npm audit fix` (backend
jest 87/27 + bun 42; frontend build after a type-only `jest.config.ts` fix for jest-types
drift): backend 50→26, frontend 50→23, both `package.json` byte-identical. 29/30 fix-now
gone (backend `minimatch` deferred into the sqlite3-major chain). Remaining 49 advisories
all in `fireflow_accepted_risks.json` (owner/date/expiry 2027-01-14/reason) guarded by
SEC-01 ENFORCED; Brief dependency_audit + ff_accepted_risks lines. No majors taken
(Next stays 15.5.29; memo updated). Scratch two-key rotation proven (`jws` 3.2.3).
Open: human-run commit plan (external lockfiles, hashes in report); Next-16/sqlite3
decisions; real key rotation.

### H77 — PASS — 2026-12-14 · Audit-chain completion, MANUAL rules & closures (SD-051)

Criteria 77-1…77-10 all MET. `integrity.py` additive SHA-256 chain on `approvals` +
`pilot_events` (tamper/deletion/re-order detected, scratch tests); dry-run documented,
human approval recorded, snapshot taken, live migration applied with row counts unchanged
(approvals live rows 0 at migration; audit_log legacy 471 honestly unlinked). Brief
`ops.audit_chain` per-store status; healthcheck RED on broken link (negative control).
MANUAL→guard conversions: C3-1, C2-4, HI-02, HI-03 (each failing-input control); PR-01/02/03
stay MANUAL with reasons/owners. OPS-04 PARTIAL→**VERIFIED**; burndown 40V/3P/0F (REV-06/D2,
OPS-01/D1 remain). `ci_last_full_record` green. Open: pilot_events chain activates on first
live event; proposals chaining deferred with reasons.

### H78 — PASS — 2026-12-14 · Doc freshness, kernel hygiene & twin-tier audit (SD-053)

Criteria 78-1…78-10 all MET. All 9 status docs regenerated by `render_status.py` with
generation markers; `_doc_freshness` 0 stale/9 current. Doc-parity gate bug fixed (anchored
refs double-counted): **2 PASS / 14 VERIFY / 0 FAIL** (was 0/16). 8 non-kernel capabilities
added (77 total, 68 UNK counted). SEC-02: `.env` skip only when untracked AND gitignored
(tracked-`.env` negative control; human-ratified). Doctor warnings 9→1 (only D1
OFF_MACHINE). Embeddings (sentence-transformers + torch+cpu from supplied cache) evaluated:
FN 4/7, FP 0/3, thresholds not retuned. Twin tiers corrected: Kanpur power
VERIFIED/0.8→REPORTED/0.4 (heatwave-period), press budgets 0.5; coverage 9/9/2 unchanged.
Same-day addenda: graph.json chronology metadata restored (134 nodes), torch hot-reload
bug fixed, contradiction gate chronology exemption (iteration 108 recorded). Open: 14
VERIFY READMEs one-by-one; frozen-layer tier overlay caveat.

### H79 — PASS (process) — 2026-12-14 · First D8′ mechanism: K3 catch-up saturation (SD-054)

Criteria 79-1…79-10 MET as written (79-2 not triggered); **mechanism verdict FAILURE**.
Step A: K1 eliminated (population oracle worsened G5 per-capita 30.9%→33.1% vs ~18% bar;
no age-specific schedules in vault for G11); K3 eligible. Pre-registration hashed
(sha256 ec545669…) before implementation; κ=0.523025 fitted on the train fold only
(leakage-tested). Held-out evaluation once (orchestrator job-90ee5ced09ad473a): G8 primary
PASSED (speed 0.005123 in CI) but G5 per-capita MAPE 31.98% breached the pre-registered
31.4% falsifier (baseline 30.92%) → FAILURE by the hashed rule, no re-tuning. Mechanism
rejected and disabled by default (`catch_up_saturation` frozen at 1.0); ablation gates job
(job-9423d4b5476b4120) reproduced baseline rows bit-for-bit (G5 0.309159, G8 0.0066761;
final stamp 3/11 — G10 flip between runs is shock-draw noise, unattributable). Stop-rule
**strike 1 of 2** recorded. Rule MECH-01 registered ENFORCED; diagnosis regenerated (H73
verdict still SUPPORT). Claims stay MECHANISTIC_SCENARIO. Open: strike-1 awareness for any
next mechanism; K1 redesign needs age-schedule sourcing; G10 variance (K4).

## Full-gate cost & test demotion candidates

Measured 2026-12-14: 777 tests collected across 110 files (`--collect-only`);
full not-slow run (xdist ×4) wall 157.9s, summed phase durations 545.7s.
FAST tier = 19 explicit files / 148 tests (`ci_local.FAST_TESTS`), also inside
full; only 2 tests carry the `slow` marker (already excluded from full).
`legacy_project_docs/tests/` (34 files, `testpaths=tests` excludes it from
collection) is the established demotion target — demoted tests no longer run
in CI and will rot against live imports, so demote only superseded campaigns.

**Tier A — demote whole file** (full-only, heavy, historical campaign;
live paths remain covered by gates/remaining tests):

| File | Tests | Summed duration |
|---|---|---|
| `tests/test_h28_demography.py` | 7 | 52.0s |
| `tests/test_harness_efficiency.py` | 20 | 35.4s |
| `tests/test_h32_extensions.py` | 8 | 30.8s |
| `tests/test_h26_calibration.py` | 9 | 19.7s |
| `tests/test_h31_core_v2.py` | 8 | 18.3s |
| `tests/test_h24_cities.py` | 9 | 15.1s |

Subtotal ≈171s (~31% of summed phases); estimated full wall 158s → ~110s.
Caveats: h28 exercises live cohort code (still covered via the G11 gate);
h31's core_v2 still runs inside aggregate gates — demote only if that
coverage is accepted as sufficient.

**Tier B — keep the file, demote in part** (still guards live code; prefer
`slow` marks or FAST_TESTS removal over moving):
`test_h67_class_integrity.py` 36.9s (report-fixture tests slow; validator
tests cheap), `test_h71_nonvacuity.py` 30.3s + `test_h71_guards.py` 25.6s
(live-probe/subprocess tests slow; H71 safeguards stay guarded),
`test_h21_foundation.py` 42.5s (FAST member — live `run_all`/ledger tests
to slow), `test_h56_mutations.py` 41.7s and `test_h20_gates.py` 33.6s
(FAST members — drop from FAST_TESTS, keep in full; fast tier ~60s → ~25s est.).

**Tier C — do not demote:** the other 16 FAST_TESTS files (core guards:
h17/h18/h19, h55×2, h56 outbox/outreach/tiers, h57, h58, h59, freeze,
integration, graph_editor, human_core, bottleneck), all H70–H79 files
(readiness/integrity/docs/mechanism guards), and kernel/economy unit guards.
Note the fingerprint cache already makes unchanged-input full runs cheap;
demotion pays off on cache-miss (code-change) runs, which is exactly the
per-handout path.

**Executed 2026-12-14 (user: "demote recommended"):** Tier A files moved to
`legacy_project_docs/tests/` (40 files there now); Tier B slow-marks applied
(`test_live_gate_ledger_is_clean`, the 4 h67 report tests,
`test_safeguard_audit_rows_have_evidence`, `test_h71_probes_all_run_live`,
both `test_hi05_*`, `test_mutation_optout_removed_caught`,
`test_gate_report_is_offline_and_cites_sources` — 11 passed on demand);
`test_h20_gates.py`/`test_h56_mutations.py` removed from FAST_TESTS and the
fast step gained `-m "not slow"`. Measured after: fast tier 148→**139 passed,
60.6s→23.7s**; full not-slow 772→**703 passed/3 skipped, 170s→54.8s**;
delta+full PASS. Slow-marked tests remain runnable on demand (`-m slow`).

## Decisions made/pending · Human actions

Made this batch: H75 approved · H76 scope (decision-pack #17) + handout approved by
"move to next" · H77 live approvals-chain migration approved after dry-run (recorded
2026-12-14) · H78 `.env`-skip ratified (recorded 2026-12-14) · H79 approved with
*let Step A decide* (one mechanism under D8′).
Pending: HA26 fill `human_inputs.json` (sender/capacity/QC/refund) · H75 offer wording/price
review · D1 off-machine provisioning + key custody · D2 counsel (sink-only until then) ·
H76 human-run commit plan for external lockfiles · Next-16 decision before any hosting ·
sqlite3-major chain decision · accepted-risk register review 2027-01-14 · AR1–AR4 source
approvals · SD-029 amendment (PR-03 guard precondition) · warm-contact list HA16.

## Deviations roll-up

- H79 is the batch's honest failure: a pre-registered falsifier fired and the mechanism
  was rejected — recorded as strike 1, not rescued by retuning. Gates on disk are the
  ablation-baseline rows (3/11), not the mechanism-on rows (5/11).
- H76: frontend jest gate is the build (no frontend test files exist, pre-existing);
  backend `minimatch` fix-now item reclassified deferred when the chain changed under it.
- H77: `integrity_chain.unit_id` added in a second idempotent migration pass (H61 guard).
- H78: twin tier correction lives in the non-frozen coverage overlay (digital_twins frozen);
  direct `city_series.ingest` callers still see legacy 0.8 until a thaw is approved.
- H79 execution split across two agent sessions (Steps A–C + first held-out run by the
  prior session; verdict/rollback/ablation by the main session) — hash chain and
  timestamps verified before acceptance.

## Re-prioritisation requests (Batch 9 candidates, PRO)

1. **Mechanism work resumes only with strike-1 awareness:** one more failed mechanism
   pauses all mechanism work for re-diagnosis (D8′ §1.7). Cheapest next card is K5
   (role-status sign alignment, no fitted parameters); K1 needs age-schedule sourcing
   first; K4 is near-boundary and low-information. Any attempt needs fresh per-mechanism
   approval + MECH-01 pre-registration.
2. **Revenue unblock (human, not code):** HA26 `human_inputs.json` + H75 offer review +
   D2 counsel — SD-022 already permits revenue-side work; the pilot kit is ready to send
   by a human the moment inputs exist.
3. **Hosting prerequisites if taken:** H76 human commit plan, then explicit Next-16 and
   sqlite3-major decisions (memos in the H76 report); register expiry review 2027-01-14.
4. **`handout_drive` chain formalization** (carried from Batch 7): multi-node SM advance
   in one call — still 9 advances + close transaction per handout.
5. **14 VERIFY READMEs:** anchor claims one by one to move doc-parity beyond 2 PASS.
6. **Test-suite trim:** see demotion analysis above — execute only on approval.
