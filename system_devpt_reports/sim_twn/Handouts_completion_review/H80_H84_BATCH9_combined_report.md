# COMBINED COMPLETION REPORT — Batch 9 — 2026-12-15 (H80–H84 complete)

Execution mode: silent steps until validate, single session (carried from Batch 8 initialize choices; per-handout validate reports ≤200 words). Covers all five Batch 9 handouts: H80–H82 (2026-12-14) and H83/H84 (2026-12-15, appended via `combine_reports.py --range H80-H84` keeping these authored sections). §10 blocks below are script-extracted verbatim by `system_devpt_reports/sim_twn/combine_reports.py`.

## Summary

| ID | Title | Status | Date |
|---|---|---|---|
| H80 | Regression-coverage policy & test-tier restoration | **complete** (80-1–80-10 MET; full PASS) | 2026-12-14 |
| H81 | D2 readiness packet | **complete** (81-1–81-10 MET; full PASS) | 2026-12-14 |
| H82 | Diagnosis II: per-capita growth path & stamp stability (design-only) | **complete** (82-1–82-10 MET; full PASS; strike 2 NOT spent, recommendation WAIT) | 2026-12-14 |
| H83 | Must-Be-True Ledger v0 & Technology/Industry Requirements Graph ADR | **complete** (83-1–83-10 MET; full PASS; ADR node PROPOSED pending human approval) | 2026-12-15 |
| H84 | Self-Map Labelling (`cross-cutting`) & README Anchoring | **complete** (84-1–84-10 MET; full PASS; `cross_cutting` pending human ratification) | 2026-12-15 |

Latest full CI record: overall=pass at=2026-12-15T04:56:22+00:00; full not-slow suite
**749 passed, 3 skipped**.

Full-tier gate at batch close: overall=pass at 2026-12-15T04:56:22+00:00 — full
not-slow 749 passed, 3 skipped. Per-handout full records: H80 720 passed, H81 729,
H82 734, H83 744, H84 749. Every handout closed on its own delta+full evidence
(Batch 8 pattern held).

Batch-9 exit outcomes: test demotion reversed into a governed slow tier with a
cadence job, staleness RED, and a retirement register (H80) · D2 blockers converted
into an actionable packet — counsel brief, sender checklist, validated form,
warm-contact importer, live walk-through (H81) · per-capita error attributed to
capital deepening with no eligible parameter lever, stamp shown as a distribution,
strike 2 deliberately unspent (H82) · what-the-maths-requires made into one ranked,
artefact-traced ledger with the tech-graph ADR recorded (H83) · self-map made
readable from docs: UNK 68→14 reasoned, `cross_cutting` guard-enforced, README
parity 2/16→8/16 PASS with 347 resolved anchors (H84).

## Inter-handout changes

- H80 approval explicitly **reversed the Batch 8 demotion decision** (user: "Approve
  H80") after the review's §4 challenge; cadence default weekly / staleness 14d adopted.
- Workflow formalization landed between H79 and H80 (same-day, user-directed):
  `d8prime_mechanism.json` + `test_suite_trim.json` graphs, Batch 8 pitfalls appended to
  `batch_execution.md`, new pie tools (`test_profile`, `tree_hash`, `gates_run`,
  `external_patch`), `json_patch_lines` v2, ci durations artifact, tool-guard/session-digest
  hook extensions, script census — all verified live post-restart except plugin firing
  (transpile-verified only).
- H81/H82 approvals: "move to H81" / "move to H82" (answers and the protocol-amendment
  decision remain human-owned; amendment proposed, not applied).
- H83/H84 executed 2026-12-15 on user directive ("H83/H84 arrived" — silent-steps mode
  carried; validate reports only). H83 re-extraction (job-b0938e16) found 0/512
  dual-pass under the current config — H14 bounds recorded with caveat, not reproduced.
  H84 executed the labelling + anchoring with narrowed claims logged (never silently
  deleted); two stale-count pins in H72/H78 tests updated to H84 labelling.
- En-route fixes (H83): `combine_reports.py` archive search root (Batch 8 handouts had
  moved to `legacy_project_docs/Handouts/`); `gate_diagnosis.json` regenerated after
  `gates.json` gained the H82 stamp-distribution annotation.

## Per-handout completion blocks (§10 verbatim)


<!-- Source: system_devpt_reports/sim_twn/pie_batch9_handouts/H80_regression_coverage_policy.md -->
### H80 — PASS — 2026-12-14

Criteria 80-1…80-10: 80-1 MET (six-file recon table below; all six imported live modules and all six FAILED to collect from legacy_project_docs/tests/ — ModuleNotFoundError from ROOT-relative sys.path, i.e. complete rot — while passing restored in tests/) · 80-2 MET (six files restored to tests/ with module-level pytestmark=slow; verified absent from legacy) · 80-3 MET (slow tier executed via orchestrator job-b6dca512b8a84211: first run 69 passed/2 failed — both harness_efficiency tests rotted by the parallel session's handout-archive move (pie_batch8_handouts → legacy_project_docs/Handouts/) — fixed minimally (2 path strings, assertions untouched), rerun 71 passed/0 failed in 119.2s) · 80-4 MET (orchestrator job type slow-tests defined in jobs.py + scripts/ops/run_slow_tier.py; worker not enabled — manual worker --once for evidence runs, same posture as gates jobs; weekly cadence shipped as deploy/pie-slow-tier.timer, disabled; evidence in ci_slow_run.json) · 80-5 MET (Brief sec_tests.slow_tier shows status ok, 71 passed, age 0.0d; RED-stale on simulated 30d-old record in unit test) · 80-6 MET (detector: all 34 pre-existing legacy files import live roots and now carry retirement entries, uncovered=0; dummy live-importing legacy file fails the check in test) · 80-7 MET (rule TST-03 registered ENFORCED, guard scripts/dev/check_test_tiers.py --check PASS; meta-guard clean) · 80-8 MET (fast 139 passed/25.0s and full 720 passed/3 skipped/58.4s vs demotion baselines 23.7s/52.4s — restoration-attributable growth is 0s by construction (slow excluded from fast/full); residual wall growth is same-day added tests, within machine variance; slow tier itself 119.2s on cadence) · 80-9 MET (no test deleted or weakened: files moved byte-identical except +2 pytestmark lines each; the 2 harness_efficiency fixes changed path strings only; assert-count sanity pinned in test_h80) · 80-10 MET (delta + full PASS 2026-12-14 full 720/3 skipped; doc parity unchanged; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 six files — h28_demography (modules.simulators.popula_dyn.ext demography/cohort + gates G11; 7 tests; cohort identities uniquely), harness_efficiency (agent_core/development/kernel harness tools; 20 tests; close_handout/recon_pack/handout_step chains), h32_extensions (ext adapters; 8), h26_calibration (ext/calibration targets; 6), h31_core_v2 (ext core_v2 + params budget; 8), h24_cities (data_vault GHSL/urban layer; 9); from legacy: 6/6 collection errors; restored: all pass in slow run. Q2 slow-marked before H80: 13 tests (11 marked in demotion, verified passing on demand 2026-12-14, + h54 rehearsal + h70 live-scratch pre-existing). Q3: ALL 40 legacy files import live roots (AST scan) — the 34 pre-existing are now retired-with-entries (test_retirements.json, replacement coverage = current tests sharing live imports per file). Q4: orchestrator jobs are fixed argv templates in JOB_TYPES (no scheduler exists); cadence precedent = deploy/*.timer shipped-disabled units — slow-tests job follows the same posture. Q5: Brief sec_tests showed CI suites only (suites:{} when record stale/missing prefixes); tier table added without removing existing keys.

Six-file table (file → live imports → status → disposition): h28_demography → modules.simulators.popula_dyn.ext.demography/gates → legacy: collection error, restored: pass (slow) → RESTORED · harness_efficiency → agent_core.tools/development.workflow_engine/kernel → legacy: collection error, restored: 2 path-rot failures fixed → RESTORED · h32_extensions → ext adapters → RESTORED · h26_calibration → ext.calibration → RESTORED · h31_core_v2 → ext.core_v2/params → RESTORED · h24_cities → modules.data_vault.fetchers → RESTORED. None retired (no file was genuinely obsolete; all pass after path restoration).

Slow-tier run result: job-540fbe13779547d3 first run 69p/2f (119s, harness_efficiency rot exposed and fixed), job-b6dca512b8a84211 rerun 71p/0f (119.2s). Detector output: legacy=34 files, retirements=34, slow-marked occurrences=20, demoted_uncovered=0, PASS.
Runtime table before/after: fast 148 tests/60.6s (pre-demotion) → 139/23.7s (demoted) → 139/25.0s (H80, slow excluded); full 772/170s → 703/52.4s → 720/58.4s (growth = new tests added 2026-12-14, not restoration); slow tier n/a → 71 tests/119.2s on weekly cadence.
State Brief tier table: sec_tests.slow_tier {status ok, last_run 2026-12-14T15:37Z, age 0.0d, counts {passed 71, failed 0}}, RED-stale >14d / RED-never-run semantics unit-tested with simulated ages.

Tests: new test_h80_test_tiers (8); slow subset 71 pass via orchestrator; affected suites (ci_tiers/h46/h21/h67/h71/h56/h20 remainders) pass; delta+full PASS. Deviations: (1) first slow run exposed real rot (handout-archive move) — fixed minimally per design req 2 rather than retiring the two tests, since the tools they guard (close_handout/recon_pack) are live; (2) full-wall +6.0s vs demotion-day baseline attributed above, not to restoration. Conflicts with PROJECT_RULES.md: none. Open items: enable pie-slow-tier.timer (human, host-layout adaptation as with pie-backup units); cadence review if slow tier grows past ~2× current wall. Docs updated: HANDOVER test-tier policy line, rules registry TST-03 (+doc), State Brief, deploy units, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch9_handouts/H81_d2_readiness_packet.md -->
### H81 — PASS — 2026-12-14

Criteria 81-1…81-10: 81-1 MET (counsel brief generated from code-constant policy facts + scratch preflight record; 630 words, within 3pp; 12 open questions grouped A–D numbered; no legal conclusions — banned-phrase scan in test; DPDP dates (consent-manager since 13 Nov 2026, core duties from 13 May 2027) stated as public-source/to-be-confirmed) · 81-2 MET (sender checklist: all 7 failed items with why/typical steps/verify-by-rerun/owner=human + minimum-viable-sender path) · 81-3 MET (form v2: labelled EXAMPLEs, shipped template verified empty-valued in test, NEEDS-INPUT sentinel supported and excluded from cleaned; readiness flips only via the cleaned filled file — both-ways test through the real _human_inputs mapping: valid flips sender/capacity/qc/refund, sentinel leaves qc UNKNOWN) · 81-4 MET (warm-contact CSV + importer: dry-run default rejects missing provenance and missing permission_note (2 rejected/1 valid in test, no DB written); non-dry records via pilot_ledger.record_lead only; nothing contacted) · 81-5 MET (walk-through generated from live readiness.compute(): 8 open steps listed with triage needs + estimates; shrinks when sender fields filled — tested) · 81-6 MET (scratch_preflight.py rerun executed in test: rc=0, live_unchanged=true, 7 fail/3 pass printed; live item stays UNKNOWN by design) · 81-7 MET (all 5 packet docs carry generated-status stamp with inputs-sha256; same inputs produce identical bytes, changed policy fact changes the hash, tested) · 81-8 MET (no OUTREACH/MONEY mode writes in packet module — source-scanned in test; docs state nothing sent; tests scratch-only) · 81-9 MET (Brief readiness summary: steps_remaining=8, human_only_steps=[sender_identity, delivery_capacity, qc_thresholds, refund_policy, accepted_risks]) · 81-10 MET (delta + full PASS 2026-12-14, full 729 passed/3 skipped after derived_regen fixed the stale as-built; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q6): Q1 scratch_preflight.py runs FireFlow outreach_preflight.js on a temp DB copy, verifies live logical hash unchanged, writes generated_reports/scratch_preflight.json and prints per-check status — the 7 fails are sender_domain/spf/dkim/dmarc (all blocked on sender_domain), unsubscribe, reply_mailbox, signature_identity; passes suppression/caps(daily=5 domain=2 prospect_days=7)/warmup(1,2,4,8,16). Q2 no outreach_policy file exists in-repo: policy facts live in code (outreach.CHANNELS email/phone/in_person/note, MAX_PER_7D=1, approval gate 10000/<0.4; pilot_ledger channels/provenance/erase_lead scrub; prospects.ALLOWED_SOURCES x8; classify_response opt-out-first) — brief generated from those constants, retention period and DSAR handling honestly absent, recorded as counsel questions C1–C3. Q3 template keys + _HUMAN_INPUT_MAP mapping known from H75; validation added in readiness_packet.validate_human_inputs (types, executors list, capacity bool-exclusion, unknown-key errors). Q4 H52 record_lead enums mirrored by importer (provenance referral/inbound/existing_relationship required, permission_note required by packet policy). Q5 pilot kit D2/D10/opt-out lines already in every offers sheet (H75) — packet cross-links rather than duplicates. Q6 packet home = system_devpt_reports/economy/pilot_packet/ via readiness_packet.generate() with H78-style stamps.

Counsel brief: 630 words; questions A1–A3 applicability, B1–B3 sender ID, C1–C3 records/retention/rights, D1–D3 commercial (invoicing/tax, refund wording, escrow-off confirmation). Checklist table: 7 FAIL rows + 3 pass rows, owner human on fails, verify = preflight rerun command. Form v2 field list = 10 template fields with prompts/examples/flip notes. Walk-through output: 8 steps (5 human-only, preflight probe, legal_signoff NOT_MET, off_machine_backup NOT_MET-D1). Scratch preflight output: rc=0 live_unchanged=true (record regenerated during test).

Tests: new test_h81_packet (9 tests) incl. real scratch-preflight execution; affected h48/h70/h75 suites green; delta+full PASS. Deviations: (1) no outreach_policy file exists to generate from (handout premise) — brief sourced from code constants + decisions.json D2 instead, recorded here; (2) first delta failed only on stale as-built (new module) → derived_regen → pass, full suite sole failure was the same as-built test. Conflicts with PROJECT_RULES.md: none. Open items: human answers (HA26 human_inputs via form v2, counsel session D2, sender DNS/mailbox setup, warm-contact list); D1 unchanged. Docs updated: pilot_packet/ (5 generated), first_pilot_runbook packet section, economy README packet note, Brief regen, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch9_handouts/H82_diagnosis_ii_growth_path_stamp_stability.md -->
### H82 — PASS — 2026-12-14 (design-only; strike 2 not spent)

Criteria 82-1…82-10: 82-1 MET (H82_preregistration.md sha256 d4daf700fd5d77ba6e2ee48249f18eb5e275b54f14f055b5bc30a6c70c4ac6c1 hashed before decomposition/seed computations; confirm/refute thresholds per hypothesis recorded; recon code-reads only preceded it) · 82-2 MET (decomposition table in H82_diagnosis_ii_report.md: observed PWT per-capita components for IND + income terciles + G8-test-fold median by period, model urban20 + G5-origins components, gaps/shares vs IND 1990-2014 with alpha=0.49 sensitivity; every cell from h82_decomposition.json artifacts; Delhi observed capital/human/TFP components unavailable in vault — stated, IND declared proxy) · 82-3 MET (H-CAP SUPPORTED dominant: capital share of |gap| 54% G5-origins / 62% urban20, >50% threshold, robust to alpha sensitivity; H-TFP REFUTED as dominant 15%/29%; H-LAB REFUTED as dominant 31% combined; H-CATCH REFUTED: engine tfp pc-share 0-5y 0.235 < 15-20y 0.351, not >=2x early) · 82-4 MET (one card K6 capital-initial-condition with oracle bounds: capital_reinvest_rate x1.5/2/3 -> G5 percap MAPE 31.03/31.04/31.04 vs 30.92 baseline, capital_growth_cap and unit-cost scalings inert — param variant NOT eligible at ~0 bound; structural variant needs Delhi capital proxy (data decision); falsifier/leakage/overfit guards + G4/G7/G9 watch recorded) · 82-5 MET (recommendation WAIT, labelled PRO: dominant component has no eligible lever; K5/K4/K2 do not address it; spending strike 2 now would be ungrounded — next grounded step is capital-init diagnosis + data decision, Batch 10 candidate) · 82-6 MET (20-seed stability all 11 gates: G10 4/20 pass-rate 0.20 Wilson[0.081,0.416] NOISY; G2 0/20 stable-fail Wilson[0,0.161]; other 9 deterministic — G1/G5 repeat-equality verified in-job) · 82-7 MET (baseline stamp as distribution: expected 3.2 passes, range [3,4], recorded statuses G4/G7/G9 pass; G10 noise source identified: shock-seed spread SD 0.0933-0.1030 vs band p90 0.0948, PLUS fixed-seed deterministic mechanism effect 9.45 vs 9.57 — correction to the H79 unattributable note recorded in report) · 82-8 MET (seed-set pass-rate amendment proposed in report + D8prime S6 appendix with H79 counterfactual — verdict unchanged FAILURE under amendment: G8 deterministic pass-rate 1.0, G5 deterministic regression past the 31.4 bound; NOT applied, human decision pending) · 82-9 MET (no engine/parameter/threshold/gate/held-out/frozen change: ext .py tree sha256 2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931 identical before/after, freeze guard green; analysis scripts standalone, oracle copies in /tmp discarded) · 82-10 MET (delta + full PASS 2026-12-14, full 734 passed/3 skipped; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 G5 is a Delhi rolling-origin backcast (not countries): engine paths scaled at cutoffs, H68-deflated, percap = output ratio / population ratio; country-group breakdown comes from the PWT observed side (IND declared comparator). Q2 model components in AggregateModel/productivity (capital accumulation, TFP terms learning/catch-up/human/automation, labour via demography) with exported trajectories feeding ga.engine_series/decomposition. Q3 PWT variables rgdpna/rnna/emp/hc/labsh/rtfpna/pop available 1990-2014 gate-safe; Delhi capital/human/TFP observed components unavailable. Q4 orchestrator has fixed job templates, no scheduler/multi-seed support; seed plumbing: G10 shocks seed (default_rng in shocks/schedule.py), G2 bootstrap seed; all other gates deterministic. Q5 D8prime preregistration template defines no seed field — the amendment gap.

Decomposition summary: IND per-capita growth 4.23%/yr (capital 2.81, human 0.77, labour_pc −0.94, tfp 1.59); G5-origin engine mean 1.46%/yr (capital 0.64, human 0.15, labour_pc −0.33, tfp 0.99) → pc gap −2.77pp, capital −2.16pp (54% of |gap|). Urban20 gap +13.31pp with capital +61.8% share (shares-only calibration run, opposite sign — reported, not hidden).
Hypothesis outcomes: H-CAP SUPPORTED · H-TFP REFUTED (dominant) · H-LAB REFUTED (dominant) · H-CATCH REFUTED.
Candidate cards: K6 capital-initial-condition only (not eligible as parameter variant; structural variant data-blocked). No other card warranted.
Stability table: see report (G10 noisy 0.20, G2 stable-fail 0.00, 9 deterministic).
Amendment proposal: pasted in report + D8prime S6 (seed set + pass-rate floor + beyond-noise regression rule); H79 counterfactual verdict unchanged.

Job ids/runtimes: decomposition job-f1c45af2e81241ab FAILED (bug: years int iteration, fixed) then job-3b79f3ffe82d4864 succeeded 3.5s; seed stability job-2d664270fcde44a6 succeeded 15.1s. Hash confirmation: ext tree sha256 2ad5c0cc… identical before/after; frozen files untouched (freeze guard green); model_gaps.json is gates-generated and was not hand-edited (report is the annotation layer).
Tests: new test_h82_diagnosis (5 tests: prereg hash pin, decomposition dominance, seed-stability artifact, ext-tree unchanged, amendment-not-applied); delta+full PASS (734/3).
Deviations: (1) H79 G10 attribution corrected (deterministic mechanism effect at fixed seed + seed spread) — recorded above and in report; (2) observed comparator is national IND because Delhi components are unavailable (declared in preregistration). Conflicts with PROJECT_RULES.md: none. Claims stay MECHANISTIC_SCENARIO.
Open items (human decisions): protocol amendment (seed-set pass-rate) approve/decline; strike-2 spending (recommendation WAIT); Delhi capital-proxy sourcing + K1 age-schedule data (Batch 10 candidates). Docs updated: H82_diagnosis_ii_report.md, D8prime S6 appendix, validation ledger H82 note, sim_twn + populaDyn README history, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch9_handouts/H83_must_be_true_ledger_tech_graph_adr.md -->
### H83 — PASS — 2026-12-15

Criteria 83-1…83-10: 83-1 MET (must_be_true_ledger.py --check byte-identical; every row cites artefact path+sha256+key, hash-verified in test; row without source fails test_h83_ledger) · 83-2 MET (12 rows: materials recycling R-05, substitution elasticity R-09, energy intensity/per-capita R-08/R-11, investment share R-03, productivity TFP+learning R-02/R-04, demographic terms R-10; NOT AVAILABLE rows name the run needed) · 83-3 MET (required 100x/1000x 50y from H22/H23; observed with source/period — PWT 1990-2014, CMUR 2024 n=405 eurostat_cmur, WDI EG.USE.PCAP 1990-2012; gap factors arithmetic only, recomputed in test) · 83-4 MET (DERIVED ranked first by largest 1000x gap, then UNSOURCED R-09, then NOT AVAILABLE R-10..R-12; no interpolation — R-08 required labelled ledger arithmetic) · 83-5 MET (mandatory framing verbatim in JSON+MD+ADR; pace 100x 9.65/4.71/2.33, 1000x 14.82/7.15/3.51 %/yr @50/100/200y beside IND 5.16 (4.50-5.55) / WLD 2.20, environment guardrail BREACHED, coverage 3/9) · 83-6 MET (ADR: node types requirement/technology/industry/capability/supplier/evidence; edges requires/enables/substitutes/constrains/supplied_by/evidenced_by; mapping, sources, tier rules, validation, staged plan, STR-02 unlock, risks, admission checklist, unknowns) · 83-7 MET (decisions.json node ADR-H83 PROPOSED, supersedes none, verifying check must_be_true_ledger --check; parses via import_decisions) · 83-8 MET (ext tree sha256 2ad5c0cc… identical, pinned in test; no forecasts; no named solutions; recheck job-b0938e1677674be6) · 83-9 MET (Brief docs.must_be_true_ledger: 12 rows DERIVED 8/UNSOURCED 1/NOT AVAILABLE 3, MECHANISTIC_SCENARIO 10/UNSOURCED 2, top gaps R-05 13.31, R-06 13.23, R-02 4.50, R-07 3.60, R-08 3.34) · 83-10 MET (delta+full PASS 2026-12-15, full 744 passed/3 skipped; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 artefacts = H22/H23/H26 reports, final_report attainability (reach_100x 0.7562, reach_1000x 0.0125 all_widened), H14 bounds ARCHITECTURE.md:765, model_validity reachability, run_regimes/must_be_true. Q2 per-variable values in ledger rows. Q3 registry source status (sigma unsourced; recycling/capital/birth-death sourced) drives ranking. Q4 kernel RelationSchema + RELATION_TYPES typed edges; FireFlow supplier refs in twin/economy code, standalone graph schema NOT verified (ADR §4/§11). Q5 STR-02: ≥10 paying customers positive contribution + ≥1 city twin validated OOS on real feeds + repeatable recurring workflow; ladder LOCKED.

Ledger: 12 rows — DERIVED 8 (R-05 recycling, R-06 circularity, R-02 tfp, R-07 materials intensity, R-08 energy intensity, R-01 pace, R-03 investment, R-04 learning), UNSOURCED 1 (R-09 sigma), NOT AVAILABLE 3 (R-10/R-11/R-12, runs named). Top gaps (1000x): 13.31 recycling, 13.23 circularity, 4.50 tfp, 3.60 materials intensity, 3.34 energy intensity.
Recheck: job-b0938e1677674be6 (run_regimes n=512 seed 0) dual-pass 0/512 both targets under current config — H14 bounds not reproduced, recorded in R-05/R-09 with caveat.
Decision node ADR-H83 PROPOSED (human approval pending).
Tests: test_h83_ledger 7 new; delta+full PASS (744/3). Deviations: FireFlow schema unverified (stated); verifying_checks in decisions.json note (import_decisions propagates []). En-route fixes: combine_reports archive root, gate_diagnosis regen after stamp distribution. Conflicts with PROJECT_RULES.md: none. Claims MECHANISTIC_SCENARIO. Open: ADR approval; framing wording confirm (verbatim from handout §4.2); R-10/R-11/R-12 runs. Docs: ADR, ledger, decisions, Brief, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch9_handouts/H84_self_map_labelling_readme_anchoring.md -->
### H84 — PASS — 2026-12-15

Criteria 84-1…84-10: 84-1 MET (cross_cutting in MOD-03 guard: infra owner-groups only for caps, >=3 CCI pillars for modules; negative controls in test_h84_self_map: single-purpose economy cap labelled cross_cutting fails, module cross_cutting without 3 pillars fails, infra cross_cutting passes) · 84-2 MET (UNK 68 -> 14: 50 cross_cutting infra caps + 4 economy caps -> economic_capacity, every new label backed by existing evidence_pointer (verified all 68 had pointers); remaining 14 UNK each carry mission_role_reason: 11 DEPRECATED retired-label + 3 digital_twins pending human CCI mapping; 9 UNK modules likewise reasoned) · 84-3 MET (MISSION_MAP regenerated: cross_cutting listed separately (50), pillar-specific ACTIVE counts unchanged; pillars lacking ACTIVE pillar-specific capability named: civilizational_resilience, economic_capacity, energy_and_resources, human_productivity, industrial_capacity, space_capability, technological_capability (7 of 9)) · 84-4 MET (all 14 VERIFY READMEs processed; action table in H84_anchoring_and_conflicts.md: 347 anchors total resolved, PASS 2->8) · 84-5 MET (no silent deletions: 7 narrowed claims logged with original text+reason in the doc §2 — kernel KRN-01 counts, kernel KRN-06, agent_runtime INT-01, debate DBT-02, digital_twins TWN-01, fireflow REV-07 markers, path corrections) · 84-6 MET (conflict log C1–C5 with owners, nothing auto-resolved: kernel_bridge path, no-anchor bridge files, absent smoke test, open VERIFY questions) · 84-7 MET (parity PASS 2/16 -> 8/16, FAIL 0, anchors 11 -> 347 all resolved; remaining 8 VERIFY itemised per README with blockers) · 84-8 MET (no capability status changed: ACTIVE 18 / PARTIALLY_ACTIVE 29 / DORMANT 19 / DEPRECATED 11 identical, pinned in test; total 77; frozen popula_dyn descriptor untouched (remap assert); freeze guard green in CI) · 84-9 MET (capability_graph --check ok after --write regen; pillar_violations == [] on live registry+descriptors; rules_registry --check green) · 84-10 MET (delta+full PASS 2026-12-15, full 749 passed/3 skipped; kernel edits out-of-loop direct patches via remap writer, no commit; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 UNK classes: ~50 kernel infrastructure (core/schemas/ontology/memory/retrieval/signals/utils/events/extractors/persistence/patterns/hypothesis/config/data) -> cross_cutting; 4 economy pilot-track -> economic_capacity; 3 digital_twins -> UNK pending human mapping; 11 DEPRECATED -> UNK retired-label. Q2 measure/act/support: existing serves_as retained (65 support / 3 measure among former UNK); labels carry serves_as from registry. Q3 14 VERIFY READMEs: shorthand 345 mentions (271 directly anchorable, +54 via resolver fallback extension to scripts/+tests/+class grep), 16 [VERIFY] markers (6 closable-verified, 10 genuine open questions kept), 9 NOFILE (5 stale paths corrected, 1 deleted-file narrowed, 3 flagged); NOSYMBOL 8 lines have no def/class to cite. Q4 H72 guard in mission_coverage.pillar_violations + MOD-03; adding cross_cutting required guard rule + remap writer rules + descriptor reasons (done). Q5 doc/code conflicts: C1–C5 in H84 doc §3.

Label counts before/after: UNK 68 -> cross_cutting 50 / economic_capacity +4 / UNK-with-reason 14 (of 77). Matrices: see MISSION_MAP H84 section. Parity before/after: 2 PASS/14 VERIFY/0 FAIL (anchors 11) -> 8 PASS/8 VERIFY/0 FAIL (anchors 347/347).
Tests: new test_h84_self_map (5 tests: negative controls, unchanged statuses, matrix separation, parity direction, MOD-03 text); test_h72/test_h78 pins updated to H84 labelling (UNK=14, economy labels) — deviation recorded. Delta+full PASS (749/3). Deviations: (1) citations resolver fallback extended (scripts/, tests/, class grep) — disclosed tooling change enabling scripts anchors; (2) 83 first-top-level anchor symbols refined to named/public/entrypoint symbols; (3) digital_twins + debate_argu + stock_analyser + populaDyn stay VERIFY on documented blockers (84-7 direction met). Conflicts with PROJECT_RULES.md: none (truthfulness-over-completeness held; open questions remain flagged, not papered over). Open items (human decisions): approve cross_cutting allowed value (guard now enforces it — needs human ratification per handout §1); twins CCI mapping; C1–C4 conflict owners/fixes; narrowed-claim review. Docs updated: MISSION_MAP, rules_registry MOD-03, 16 READMEs (anchors), H84_anchoring_and_conflicts.md, State Brief mission counts, PLAN_STATE.

## Decisions made/pending · Human actions

Made this batch: H80 policy approved (restore six files as slow, weekly cadence,
14d staleness) · H81 packet approved for generation (answers remain human) · H82
design-only approved with strike 2 held · H83/H84 executed on arrival directive.
New registry entries: TST-03 (test-tier policy), test_retirements.json (34 entries),
MOD-03 amended (cross_cutting + UNK-reason rule), decisions.json ADR-H83 node (PROPOSED).
Pending: protocol amendment decision (seed-set pass-rate — proposed in D8′ §6,
not applied) · strike-2 spending (recommendation: WAIT) · ADR-H83 approval ·
`cross_cutting` ratification · digital_twins CCI mapping · HA26 `human_inputs.json`
fill via form v2 · H75 offer wording/price review · D2 counsel session · sender
DNS/mailbox set-up · D1 off-machine provisioning · FireFlow commit plan (Batch 8
carryover) · enable `pie-slow-tier.timer` · AR1–AR4 source approvals · H84 conflict
log C1–C4 owners (argu bridge path, absent smoke test, no-anchor bridges).
Human actions: H83 ADR approval pending · `cross_cutting` ratification pending ·
HA26 pending · D2 pending.

## Deviations roll-up

- H80: the slow tier's first run exposed real rot — the parallel Batch 8 session had
  archived `pie_batch8_handouts/` to `legacy_project_docs/Handouts/` after H79 closed,
  breaking two `test_harness_efficiency` paths; fixed minimally (path strings only).
  Demoted files were additionally dead from their legacy location (collection
  ModuleNotFoundError), confirming the review's vacuous-safeguard concern.
- H81: no `outreach_policy.*` file exists (handout premise) — counsel brief sourced
  from live code constants + decisions.json D2 instead, recorded in H81 §10.
- H82: H79's "G10 shock-draw noise, unattributable" attribution corrected — at fixed
  SEED=25 the flip was deterministic mechanism effect; seed spread (20%) is a second,
  separate noise source. `model_gaps.json` is gates-generated and was not hand-edited.
- No criterion was silently upgraded: H82's mechanism-adjacent verdict is governed by
  the pre-registered falsifier from H79 (FAILURE stands); H82 itself spends no strike.
- H83: re-extraction reached 0/512 dual-pass under the current config, so the H14
  necessary-condition bounds (materials ≥0.998, sigma ≥0.941) are **not reproduced** —
  recorded in ledger R-05/R-09 with caveat, not resolved by guess. FireFlow
  capability/supplier graph schema was not verified in recon (ADR states the limit).
- H84: 7 narrowed claims logged with originals (kernel counts, twin counts, markers);
  resolver fallback extended to scripts/+tests/+class symbols (disclosed); 83 incidental
  first-top-level anchor symbols refined; H72/H78 UNK-count pins updated to H84 labelling
  (UNK 68→14). Eight READMEs remain VERIFY on itemised blockers (open questions kept
  flagged, stale smoke-test claim logged — nothing papered over).

## Re-prioritisation requests (next batch candidates, PRO)

1. **Batch 10 candidates from H83/H84:** ledger extraction runs for R-10
   (demographic conditions), R-11 (energy-per-capita), R-12 (institutional/finance);
   ADR stage-2 hand-curated slice (1–2 requirements) once STR-02 unlocks; H84 conflict
   fixes C1–C3 (argu bridge path, absent `test_popula_dyn_smoke.py`, no-anchor bridges).
2. **Strike-2 discipline:** recommendation remains WAIT — next grounded step is a
   capital-initial-condition diagnosis for Delhi origins (Batch 10 candidate) plus
   the K1 age-schedule sourcing decision; any attempt needs fresh per-mechanism
   approval + MECH-01 pre-registration (and the seed-set amendment if adopted).
3. **Human unblockers:** HA26 form fill, H75 wording/price review, D2 counsel,
   sender set-up — the H81 packet makes each a checklist row, not a research task.
4. **Enable the slow-tier timer** (`pie-slow-tier.timer`) so the cadence is structural;
   until then the 14-day RED-stale rule is the safeguard.
5. **Protocol amendment decision** (seed-set pass-rate): decide before any future
   mechanism attempt whose primary gate is stochastic (G10-class).
