# PIE Council Context Pack

A deterministic, read-only snapshot of the documents an external planning agent needs to reason about PIE.

## Pack metadata

- pack_id: `PIE-CTX-B10-C1F41B169B`
- preset: `batch10` (Batch 10 → Next Batch)
- generated_at: 2026-12-16T05:09:41+00:00
- audience: Claude or another planning agent asked to plan the next handout batch
- purpose: Understand what Batch 10 shipped and the current organism architecture before proposing the next batch of handouts.
- sources: 22 included, 0 missing
- size: 386.5 KB, 4874 lines, ~98,951 tokens (estimated)
- reading_order: Batch 10 outcome -> architecture core -> current coordination state -> guards and decisions -> ledger excerpt.

## How to use this pack

You are acting as an external PIE Development Council member. Every council member reviewing this version receives the same corpus and pack_id.

Rules:

1. Treat only statements labelled DOCUMENTED or VERIFIED as facts. Treat INFERRED, PROPOSED, UNKNOWN and CONFLICT as unverified claims.
2. Do not assume access to source code, runtime state, live stores or files not contained in this pack.
3. Cite file paths and the pack_id when making claims. Call out contradictions between documents explicitly.
4. Prefer concrete, scoped recommendations over generic advice; respect the recorded ownership and decision gates.
5. Never propose edits to canonical decisions or live stores without human approval.

Expected response shape: verdict, top risks, contradictions or doc drift, concrete recommendations, open questions, and any files you would request in a follow-up.

## Council question

Author Batch 11 in one turn: review Batch 10, analyse the organism architecture and PDI, and propose five compact handouts H90-H94.

## Freshness and completeness warnings

- stale source: `README.md` is 910.59h old
- stale source: `system_devpt_reports/vision.md` is 1241.26h old
- stale source: `system_devpt_reports/sim_twn/rules_registry.md` is 36.36h old
- stale source: `system_devpt_reports/sim_twn/decisions.json` is 24.58h old
- excerpt only: `system_devpt_reports/sim_twn/PLAN_STATE.md` includes 300 of 1755 lines

## Contents and reading order

### Batch 10 outcome

What the closed Batch 10 delivered (H85–H89), including evidence, disclosures and exit outcomes. Read this before planning the next handout batch.

1. `system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md` — 30.9 KB, 225 lines, fresh

### Orientation

Read first: what PIE is, how it is organised, and the rules for interpreting every label in later documents.

2. `HANDOVER.md` — 30.0 KB, 234 lines, fresh
3. `README.md` — 2.3 KB, 101 lines, stale
4. `organism_architecture/README.md` — 3.1 KB, 53 lines, fresh

### Organism blueprint and map

The canonical organism model: organs, responsibilities, ownership and interfaces.

5. `organism_architecture/organism_blueprint.md` — 36.6 KB, 710 lines, fresh
6. `organism_architecture/architecture_map.md` — 29.7 KB, 97 lines, fresh
7. `organism_architecture/ownership_interfaces.md` — 22.0 KB, 105 lines, fresh

### Gaps, decisions and roadmap

What is still unresolved, what the human owner must decide, and the staged evolution plan.

8. `organism_architecture/gaps_uncertainties.md` — 27.8 KB, 88 lines, fresh
9. `organism_architecture/decision_backlog.md` — 31.7 KB, 132 lines, fresh
10. `organism_architecture/evolution_roadmap.md` — 40.1 KB, 1012 lines, fresh

### Phase-0 reconciliation and console design

How the architecture was reconciled with the shipped code and the read-only Operator Console slice.

11. `organism_architecture/ORG_01_phase0_architecture_reconciliation.md` — 20.0 KB, 131 lines, fresh
12. `organism_architecture/ORG_02_operator_console_design.md` — 24.4 KB, 138 lines, fresh

### Product vision

Long-form intent behind the organism architecture.

13. `system_devpt_reports/vision.md` — 20.8 KB, 897 lines, stale

### Current state for next-batch planning

Live coordination state, guards, canonical decisions and the recent ledger tail the next batch must build on.

14. `pie_development_intelligence/state/PROJECT_STATE.md` — 1.0 KB, 20 lines, fresh
15. `pie_development_intelligence/state/NEXT_TURN.md` — 1.9 KB, 33 lines, fresh
16. `pie_development_intelligence/state/OPEN_ISSUES.md` — 0.9 KB, 16 lines, fresh
17. `pie_development_intelligence/state/CONFLICT_REGISTER.md` — 0.6 KB, 13 lines, fresh
18. `pie_development_intelligence/state/HANDOUT_REGISTRY.md` — 1.1 KB, 22 lines, fresh
19. `generated_reports/state_brief.md` — 22.0 KB, 174 lines, fresh
20. `system_devpt_reports/sim_twn/rules_registry.md` — 13.7 KB, 151 lines, stale
21. `system_devpt_reports/sim_twn/decisions.json` — 7.8 KB, 222 lines, stale
22. `system_devpt_reports/sim_twn/PLAN_STATE.md` — 17.9 KB, 300 lines, fresh — Excerpt: last 300 lines of the handout ledger. Included an excerpt: 300 of 1755 lines. Earlier content remains in the repository.

## Source documents

Each section below is reproduced verbatim from the repository snapshot identified in its header.

## Batch 10 outcome

### `system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md`

- group: Batch 10 outcome
- bytes: 31646
- lines: 225 of 225
- modified: 2026-12-16T03:43:08+00:00 (fresh, 1.44h old)
- sha256: `d1bd2f1fc47528be6c1472399875d7646cc9fff0941722dbef800f3e37ce5b14`

<!-- BEGIN system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md -->
# COMBINED COMPLETION REPORT — Batch 10 — 2026-12-16 (final: H85–H89 complete)

Execution mode: silent steps until validate, single session (carried from Batch 8 initialize choices; per-handout validate reports ≤200 words). H85–H87 executed 2026-12-15 on short user directives; H88/H89 executed 2026-12-16 after the user announced their arrival ("H88/H89 have arrived"), recorded as approval in both SM baselines. §10 blocks below are script-extracted verbatim by `system_devpt_reports/sim_twn/combine_reports.py --range H85-H89`; authored sections carried from the H85–H87 interim report and extended for H88/H89. Batch 10 (SD-060…SD-064) is fully closed.

## Summary

| ID | Title | Status | Date |
|---|---|---|---|
| H85 | Deliverable-Existence & Claims Audit (H40–H84) | **complete** (85-1–85-10 MET; full PASS; CLM-01 guard in CI) | 2026-12-15 |
| H86 | Retention & DSAR Mechanics (configurable) | **complete** (86-1–86-10 MET; full PASS; periods PLACEHOLDER-FOR-COUNSEL) | 2026-12-15 |
| H87 | Diagnosis III: Capital Dynamics & Delhi Capital-Proxy Memo (design-only) | **complete** (87-1–87-10 MET; full PASS; strike 2 NOT spent, recommendation WAIT) | 2026-12-15 |
| H88 | Must-Be-True Ledger Completion & H14 Reconciliation | **complete** (88-1–88-10 MET; full PASS) | 2026-12-16 |
| H89 | Self-Map Truth II: Register Pillar-Measuring/Acting Capabilities, Fix Doc Conflicts, Anchor Remaining READMEs | **complete** (89-1–89-10 MET; full PASS) | 2026-12-16 |

Latest full CI record: overall=pass at=2026-12-16T03:33:25+00:00; fast tier
cached; full not-slow **799 passed, 3 skipped** (19 CI steps incl. CLM-01,
PRIV-01 and F-04 capability-parity guards). Per-handout full records:
H85 755 passed, H86 762, H87 774, H88 (delta+full pass), H89 (delta+full
pass). Every handout closed on its own delta+full evidence (Batch 8/9
pattern held); intermediate failures (guard baselines, doc freshness,
card-count pin, F-04 parity + count pins at H89) were fixed en route and
disclosed in each §10.

Batch-10 exit outcomes: every deliverable claimed since H40 is now
machine-audited with a permanent CI guard (H85) · retention/DSAR mechanics
exist as configurable scaffolding with live stores untouched (H86) ·
capital root cause narrowed to accumulation regime, strike-2 WAIT held
(H87) · Must-Be-True Ledger v0.1 complete with sensitivity/source columns;
H14 bounds non-reproduction attributed to engine drift — config fully
exonerated by pre-registered replay, R-10/11/12 stay NOT AVAILABLE until a
reaching envelope is restored (H88) · self-map truthful at 88 capabilities
with ACTIVE-evidence guard; doc parity 10/16 PASS; no pillar yet has an
ACTIVE pillar-specific measure capability, named honestly (H89).

## Inter-handout changes

- Batch 10 opened from the Batch 9 review (`batch9_review_2026-12-15.md`, verdict
  Continue): SD-060…SD-064 queued; H85/H86 files already in `pie_batch10_handouts/`;
  H87 same-day on user pointer; H88/H89 arrived 2026-12-16 (user: "H88/H89 have arrived").
- H85 en route: `combine_reports.py` archive-root fix, `gate_diagnosis.json` regen,
  resolver/extractor hygiene — disclosed in §10.
- H86: live `economy.db` logical hash identical before/after (21ddef50…); later brief
  probes materialised empty `pilot_*` tables (pre-existing schema-ensure) — baselined
  in the unit guard at H87, disclosed.
- H87: pre-registration hashed before jobs (one recon probe after hash, disclosed);
  engine-units trap found and corrected.
- H88: first prereg-node handout under the new workflow (hashed 454b04bf before any
  sweep); archived H10 run configs in `data/runs/` made the replay exact —
  archived config ≡ current except `productivity`/`resources` keys, which replay
  proved inert. Session-optimization tools from 2026-12-15 (`pie.job_once`,
  `pie.ci_run`, `pie.symbol_body`) used live for the first time.
- H89: mechanical handout (`prereg_skipped` recorded honestly); F-04 capability-graph
  parity caught by delta CI after a recon miss — projection re-written via the
  designed `--write` path, no bypass. PLAN_STATE rows for H88/H89 inserted manually
  (close-prep row field empty live; §10 append + iteration records 118/119 via the
  standard paths) — disclosed here.

## Per-handout completion blocks (§10 verbatim)

<!-- Source: system_devpt_reports/sim_twn/pie_batch10_handouts/H85_deliverable_existence_claims_audit.md -->
### H85 — PASS — 2026-12-15

Criteria 85-1…85-10: 85-1 MET (extractor over all 45 handouts H40–H84 from sim_twn + legacy archive, §10 blocks (last verdict) + §5 Deliverables; 650 references examined — by type FILE/ARTEFACT/COMMAND/MODULE/RULE/JOB/TEST counts in deliverable_audit.json) · 85-2 MET (every ref classified: EXISTS 197 / MOVED 358 / UNVERIFIABLE 90 / MISSING 5 rows (4 unique); verifiers: path+suffix/glob search, --help runs for commands (parallel, cached), find_spec prefix-walk for modules, rules+decisions+register scan for ids, orchestrator templates for job types, test-file+node check) · 85-3 MET (MISSING listed with severity: human_inputs.json S1 (×2 refs, HA26 human-owned), Age5GroupSex_Medium.csv S2, economy_pre_h57 snapshot S2, downloads.json S3; resolutions file dispositions all four) · 85-4 MET (H42 traced: outreach_policy.md/.json + lib/outreach_policy.js EXIST in sibling FireFlow repo ../reddit-clone/backend/; no copy in this repo (find + backup manifests searched); classified MOVED-external; correction proposed in report (cite external path / generate copies only on approval) — NOT applied) · 85-5 MET (negative controls pass: planted nonexistent path + planted rule id ZZZ-99 both MISSING; empty reference set -> guard RED '0 references examined') · 85-6 MET (CLM-01 registered ENFORCED in rules_registry.json (rule_index updated); rules --check green: 54 rules, closures 43/43) · 85-7 MET (CI step 'deliverable existence audit (H85)' added to ci_local common steps, runs check_deliverables.py --check in delta+full (19.1s); fails on unlisted MISSING (guard_check unit-proven); close_handout integration not feasible without harness change — CI placement chosen per handout fallback) · 85-8 MET (State Brief docs.deliverable_audit probe: examined/by_outcome/by_type, open MISSING list with allow-list flags, last_run from summary mtime) · 85-9 MET (no stores modified: verifier read-only (find_spec subprocess, --help runs only); reports written are deliverable_audit.md/json + resolutions (additive)) · 85-10 MET (delta+full PASS 2026-12-15, full 755 passed/3 skipped, 18 steps incl. new guard; doc-parity unaffected; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 handouts H40–H84 = 45 files across system_devpt_reports/sim_twn/pie_batch* + legacy_project_docs/Handouts/pie_batch* (prefer verdict-bearing pie_batch file over duplicates/combined reports). Q2 reliably extractable: backticked paths/commands, bare path tokens, rule-id pattern, dotted modules, :: test nodes, single-word job tokens. Q3 exists = exact path, else suffix/glob MOVED, command --help rc, find_spec, registry/register resolution, test node present. Q4 H42: files exist ONLY in sibling FireFlow repo (../reddit-clone/backend/) — conclusion MOVED-external (see Criteria). Q5 non-vacuity counter = examined count (0 => RED) + planted-ref controls.

Reference counts: examined 650 — EXISTS 197, MOVED 358, UNVERIFIABLE 90 (job-word tokens + help failures/timeouts + wildcard test nodes), MISSING 5 (4 unique refs).
MISSING list: Age5GroupSex_Medium.csv -> REPLACED (WPP2024_..._Medium.csv.gz in vault, fetch_log evidence) · downloads.json -> RETIRED (transient UN catalogue; fetch_log retained) · economy_pre_h57_20261210T143142Z.db -> ACCEPTED_MISSING (only -shm/-wal sidecars remain; migration done) · human_inputs.json (S1) -> ACCEPTED_MISSING (human-owned HA26 input, deliberately absent).
H42 findings: outreach_policy.md/.json exist at ../reddit-clone/backend/ (+ lib/outreach_policy.js); absent from this repo and its backups; H42 claim true in FireFlow repo only. Correction proposed, not applied.
Negative controls: planted path/rule -> MISSING; empty set -> RED (test_h85_audit).
Tests: new test_h85_audit (6 tests incl. live guard pass); delta+full PASS (755/3). Deviations: (1) guard wired into CI rather than close_handout (handout-sanctioned fallback); (2) extractor hygiene fixes during audit (globs, CC-BY-4.0 fragment, dual-extension shorthand, register scan for SD/SF ids) — disclosed in audit iterations. Conflicts with PROJECT_RULES.md: none. Open items (human decisions): H42 correction approval (cite external path vs generate copies); economy_pre_h57 snapshot loss acknowledgement; human_inputs remains HA26. Docs updated: deliverable_audit.md/json (new), deliverable_resolutions.json (new), rules_registry CLM-01, HANDOVER pointers via PLAN_STATE, Brief docs probe.

<!-- Source: system_devpt_reports/sim_twn/pie_batch10_handouts/H86_retention_dsar_mechanics.md -->
### H86 — PASS — 2026-12-15

Criteria 86-1…86-10: 86-1 MET (generated data map privacy_data_map.md/json: 14 stores — economy prospects/approvals/proposals/pilot_leads/pilot_events/pilot_optouts/privacy_suppressions/privacy_audit/ff_inbox, kernel semantic_nodes, orchestrator jobs, generated exports, backups, external FireFlow DB — each with classification, writers/readers evidence pointers, retention class, erasure method; live schema merged (pilot_* tables absent on live DB today, prospects 20 rows)) · 86-2 MET (data/privacy_retention.json: 7 classes, every period PLACEHOLDER-FOR-COUNSEL with decided_by/at null; test asserts none decided) · 86-3 MET (expiry_report dry-run counts+samples per class — live: prospects by source_date selectors, warm_lead table_absent today; execution requires approval_record (raises without) + prior-state copy + audit entry; test-proven) · 86-4 MET (locate finds planted contact across pilot_leads/pilot_events/approvals on scratch; export_dsar writes structured JSON with identifier_hash) · 86-5 MET (erase redacts contact fields (lead scrub via erase_lead, payload contact-key + identifier scrubbing), preserves suppression via supp_-tombstone opt-out + privacy_suppressions contact hash, audit row written; re-created lead with same contact still blocked by _is_suppressed_con — test-proven) · 86-6 MET (chain-safe: scrub + integrity.append op=dsar_redact -> integrity.verify ok after; raw payload scrub without event -> broken>0 negative control — both tested) · 86-7 MET (non-erasable listed with alternatives: kernel semantic_nodes (graph-linked; redaction record), orchestrator jobs (history; redaction record), backups (aging-out only, never rewritten; 2026-12-15 oldest shown in map), generated exports (regenerate), external FireFlow DB (manual procedure)) · 86-8 MET (Brief docs.privacy probe: decided [] vs 7 placeholders, pending expiries by class, DSAR ops count/last; PRIV-01 guard fails on dummy unmapped contact table — test + live PASS (14 stores examined)) · 86-9 MET (live economy.db logical sha256 21ddef50… identical before/after; all DSAR tests scratch tmp DBs; no live erase/export executed) · 86-10 MET (delta+full PASS 2026-12-15, full 762 passed/3 skipped, incl. new privacy guard CI step; ARCHITECTURE_AS_BUILT + economy status regenerated; PLAN_STATE updated).

Recon answers (Q1–Q6): Q1 data map in privacy_data_map.md (writers/readers per store; live economy.db currently has ledger tables only — pilot_* created on first pilot use, mapped anyway). Q2 erase_lead scrubs lead fields + erased_at, keeps pseudonymous events; hash-chained stores (approvals/pilot_events via integrity.py append-only chain over content_sha) — redaction = scrub + new dsar_redact event keeps verify green; raw edits break it. Q3 suppression minimised to supp_<sha256(lead_id)[:16]> tombstone + sha256 contact hash rows; _is_suppressed_con honours both (pilot_ledger extended additively). Q4 timestamps: prospects.source_date, pilot_leads.created_at/erased_at, pilot_events.occurred_at/recorded_at, approvals.created_at/due_at, proposals.created_at; mapped per class in config. Q5 backups contain full economy copies (+ privacy prior-state copies going forward): aging-out only, never rewritten. Q6 counsel brief §2 updated (readiness_packet.counsel_brief) to reference mechanics + placeholders; packet regenerated (inputs hash changed).

Retention config (pasted classes): prospect_without_contact 365 PLACEHOLDER · contacted_prospect 365 PLACEHOLDER · warm_lead 730 PLACEHOLDER · optout_record null (never-expire-by-age) · approvals_audit 2555 PLACEHOLDER · drafts_outbox 90 PLACEHOLDER · derived_analytics null (regenerate).
Expiry dry-run (live): pending counts by class in Brief probe (warm_lead 0 — pilot tables absent; prospects selectors over source_date).
DSAR transcript (scratch): locate hits pilot_leads/pilot_events/approvals; export JSON written; dry-run erase = no logical change; executed erase: lead tombstoned, payloads scrubbed, chain verify ok, audit row 1, suppression hash present; raw-scrub control: broken>0.
Non-erasable: kernel nodes, orchestrator jobs, backups, generated exports, external FireFlow DB (alternatives in map).
Tests: new test_h86_privacy (7 tests, scratch-only); delta+full PASS (762/3). Deviations: (1) expire() execution covers warm_lead class only (other classes report-only, per-class approved paths still needed — stated in result); (2) pilot_ledger._is_suppressed_con extended additively for tombstone/hash checks. Conflicts with PROJECT_RULES.md: none; no legal conclusions, no periods decided. Open items (human decisions): retention periods per class (counsel placeholder approval); any live erase/export execution approval; FireFlow-side DSAR procedure. Docs updated: data map + runbook (new), counsel brief §2, economy status freshness, ARCHITECTURE_AS_BUILT regen, rules PRIV-01, Brief probe, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch10_handouts/H87_diagnosis_iii_capital_dynamics.md -->
### H87 — PASS — 2026-12-15

Criteria 87-1…87-10: 87-1 MET (H87_preregistration.md sha256 d7bb81e7… hashed before analysis jobs; H-K0/H-KA/H-CAL confirm/refute thresholds recorded; one init_from_vault recon probe ran after hashing, disclosed) · 87-2 MET (diagnostics job-4ab4095a: 7 G5 origins unit-consistent KY0/KYend/implied-share vs PWT rnna/rgdpna/csh_i + urban20 KY0 0.514 pack units; units trap found and corrected — engine output series is engine-scaled vs vault-unit capital, rescaled to init Y0; artefacts h87_diagnostics.json + PWT/backcast manifests named) · 87-3 MET (H-K0 REFUTED: KY0 ratio 1.000 all inited origins + oracle inert; H-KA SUPPORTED: implied investment 0.008–0.061 vs csh_i 0.164–0.289 (≥30% deviation every origin), KYend drift to 0.64× by 2001 origin; H-CAL REFUTED: rescale removes 0.57pp of 13.31pp overshoot = 4.3% < 50%) · 87-4 MET (one K0 rule refuted both samples; opposite signs = two accumulation regimes (vault-init implied s 0.01–0.06 vs pack KY 0.51->1.76) -> split cards K6a/K6b in D8prime doc) · 87-5 MET (oracle job-a8399a23: G5 percap MAPE 30.916% at K0 x0.5/1/2/3 (spread <1e-6, bound ~0); urban pc 17.54%->16.98%/yr, final multiple 36.1->32.3x G1-proxy; analysis config copies in-memory only, discarded) · 87-6 MET (H87_delhi_capital_proxy_memo.md: A national K/Y x Delhi output (current init), B state-level stock (no published series found — NSO PIM national, states compile public GFCF only), C PIM from DES Delhi public-sector GFCF 2016-17..2022-23 (public-only, current prices — high error risk), D do nothing; recommendation PRO: D now/A retained; nothing ingested) · 87-7 MET (strike-2 recommendation WAIT labelled PRO with reasoning; K6a card carries D8prime requirements (falsifier/negative control/G4-G7-G9 watch/train-only) for any future attempt) · 87-8 MET (ext .py tree sha256 2ad5c0cc… identical pinned in test; freeze guard green; no engine/param/range/threshold/gate/held-out change) · 87-9 MET (no new source used; B/C researched via live catalogues only, proposed-not-ingested) · 87-10 MET (delta+full PASS 2026-12-15, full 774 passed/3 skipped; docs: report+memo+D8prime K6a/K6b+validation ledger+README history+PLAN_STATE).

Recon answers (Q1–Q6): Q1 G5 init = observed national K/Y x proxy output (init_from_vault, derived/national_scaled) into constraints.capital.stock; urban20 = pack constants (stock 100) no vault init; accumulation = capital reinvest rule, demand-constrained. Q2 ga.engine_series exports capital/output trajectories (growth-safe); level units differ (engine-scaled output vs vault capital) — corrected in diagnostics, missing-export none blocking. Q3 PWT IND rnna/rgdpna/csh_i in vault; urban20 proxies: none observed (pack units; PWT median KY 3.166 comparator with caveat). Q4 opposite signs: not K0 (inert both) — accumulation regimes differ (vault-init starved vs pack fast); two cards. Q5 memo options A–D verified 2026-12-15 (NSO PIM manuals, CoCSSO state GFCF prep, DES Delhi gfcf_report). Q6 K6 as written H82 superseded by H87 evidence (K0 already observed-init + inert).

Hypotheses: H-K0 REFUTED · H-KA SUPPORTED · H-CAL REFUTED. Oracle bounds: G5 K0 bound ~0 (MAPE 30.916% invariant); urban K0->observed KY removes 4.3% of overshoot.
Proxy memo: A retained/D now (PRO); B nonexistent series; C public-GFCF fragment only.
Strike-2: WAIT (PRO) — K0 dead, accumulation mechanism undesigned; K6a design-only is the next grounded step.
Finding flagged: 2024 G5 origin init REFUSED (PWT capital series ended) -> pack fallback silently scored in gate (also in H82 runs).
Jobs: diagnostics job-4ab4095a30574573 (3.8s), oracle job-a8399a23ad04455a (4.8s). Hash confirmation: ext tree 2ad5c0cc… identical; prereg d7bb81e7… pinned in test.
Tests: new test_h87_capital (5 tests); en-route fixes: unit-baseline += pilot tables (materialised empty in live DB by pre-existing brief probes — disclosed), seed_hypotheses blocked-create guard (pre-existing crash), status docs regen, test_h73 card count (5 ranked + K6a/K6b study cards). Delta+full PASS (774/3). Deviations: (1) urban KY0 comparison in pack-internal units (declared caveat; verdict rests on oracle clause (b) failure which is unit-safe); (2) model_gaps.json not hand-edited (gates-generated; annotation in report per H82 precedent). Conflicts with PROJECT_RULES.md: none. Claims MECHANISTIC_SCENARIO. Open items (human decisions): Delhi proxy option (memo PRO: D/A); strike-2 WAIT confirm; K6a design approval for Batch 11. Docs updated: report, memo, D8prime K6a/K6b, validation ledger, README history, PLAN_STATE.

<!-- Source: system_devpt_reports/sim_twn/pie_batch10_handouts/H88_ledger_completion_h14_reconciliation.md -->
### H88 — PASS — 2026-12-16

Criteria 88-1…88-10: 88-1 MET (R-10/11/12 NOT AVAILABLE with exact reasons + named builds in ledger v0.1 (h88_reconciliation.json variants A-F: 0 dual-pass incl widened E sampling birth/death)) · 88-2 MET (prereg hashed 454b04bf before sweeps; A-F+S replays in data/reports/h88_reconciliation.json (jobs job-b9fbba82ca68402b, job-fa6280e175264ca6); verdict UNATTRIBUTED) · 88-3 MET (must_be_true_ledger.py --check byte-identical; test_h83 artefact-hash test green) · 88-4 MET (sensitivity/source_status columns in JSON+MD; ranking test (R-09 unsourced below DERIVED)) · 88-5 MET (pace table + gate stamp 3/11 (expected 3.2, range [3,4]) rendered beside ledger; framing present) · 88-6 MET (model_city/registry sha256 pinned in test_h88; ext hash unchanged (test_h83); per-variant config hashes in h88 json) · 88-7 MET (no interpolated values (requireds copied or null); bound non-reproduction recorded in R-05/R-09 notes with caveat) · 88-8 MET (scan test: feasib* only in framing negation; no named tech/companies/feasibility claims) · 88-9 MET (state_brief._must_be_true_summary extended (by_sensitivity/by_source_status/reconciliation_verdict); brief regen at close) · 88-10 MET (full CI pass (ci_local_run.json); delta pass; PLAN_STATE row this close)

Recon answers (Q1-Q5)

Q1: R-10 needs a reaching envelope sampling birth/death (widened); R-11 re-extraction exists (energy trajectories in sweep results); R-12 governance artefact has no target-paced requirement. Q2 changes H14->now: registry 91 all-unsourced -> 133 with sourced ranges (H18); H21 sourced pack defaults; H15 governance layer; productivity/resources keys added; sustainable_v2 clamp-off (dual uses legacy sustainable, so cannot explain reach collapse); engine subsystems H22+. Q3: archived H10 config exists (data/runs/20261111T121059Z-f7aa2e, seed 7, n 512, 5/512 dual1000) and deep-diffs vs current model_city.json only by productivity/resources keys. Q4: ledger requireds are H22/H23 analytic at 50y; engine conditions are envelope-relative; sensitivity measured by seed/n variants. Q5: substitution_sigma unsourced; 40+ params unsourced/no-source.

H14 reconciliation table

A archived s7: dual100=0 dual1000=0 max=74.1. B current s7: 0/0 max=74.1 (identical to A — keys inert). C current s0: 0/0 max=77.5. D archived s0: 0/0 max=77.5. E widened s7: 0/0 max=78.1. F hybrid s7: 0/0 max=50.1. S seeds 0/1/2: all 0; n=2048 max=79.9. Median multiple ~38 vs H10 reach100x 76.2%. Attribution: UNATTRIBUTED to config (all pre-registered config axes exonerated); residual engine drift between H10 run (2026-11-11) and now; finer isolation NOT FEASIBLE in scope.

Ledger v0.1 summary

12 rows: 8 DERIVED / 1 UNSOURCED / 3 NOT AVAILABLE (unchanged counts). Sensitivity: 7 stable (analytic), 2 fragile (R-05, R-09), 3 unknown. Source status: 8 sourced, 1 unsourced (R-09), 3 none-for-required. Top 1000x gaps unchanged: materials recycling 13.31x, circularity 13.23x, TFP 4.50x, materials intensity 3.60x, energy intensity 3.34x.

Jobs & hashes

job-b9fbba82ca68402b, job-fa6280e175264ca6 (scripts/dev/h88_replay.py via pie.job_once). Prereg sha256 454b04bf8e68bda8382b0cb2447e2eaaec0e4d6db6c3d7e903c2c21450abdaed. model_city.json sha256 ab6be206b8590eec5...; registry.json d317680d83c6d79f...; ext tree hash unchanged (test_h83 pin).

Tests

New tests/test_h88_ledger_v01.py (7 tests). test_h83_ledger.py 7 passed unchanged. Delta CI pass; full CI pass.

Deviations

Sensitivity S ran on variant A (all variants tie at 0 dual-pass; prereg tie-break picks first maximal = A). R-05/R-09 discrepancy carried as caveat notes rather than status CONTRADICTED (statuses denote extraction provenance; the contradiction is bound vs current-engine reproduction, recorded in notes + reconciliation section). Governance rerun not needed: existing governance.json artefact usable (coordination reachable, structural gaps named).

Open items / decisions pending

ADR-H83 approval still pending (human). Engine-drift bisection handout needed to restore a reaching envelope (would unlock R-10/R-11/R-12 requireds) — needs approval. Protocol amendment + strike-2 decisions unchanged (WAIT).

<!-- Source: system_devpt_reports/sim_twn/pie_batch10_handouts/H89_self_map_truth_ii.md -->
### H89 — PASS — 2026-12-16

Criteria 89-1…89-10: 89-1 MET (11 new entries with evidence pointers/inputs/outputs (no tbd, test); F-04 parity --check green after capability_graph --write (fa2771e11da4, 88 caps)) · 89-2 MET (pillar_violations ACTIVE-without-consumers check; fake ACTIVE negative control fails, with consumer passes (test_h89_self_map2)) · 89-3 MET (MISSION_MAP regenerated with per-pillar ACTIVE measure/act table; lacking lists named (all 9 lack measure; 8 lack act)) · 89-4 MET (UNK=14 reported with mission_role_reason each (11 deprecated + 3 twins mapping pending human decision); test pinned) · 89-5 MET (C1/C2/C3 fixed doc-side with originals logged in H89_anchoring_and_conflicts.md; C4 logged with owners, nothing guessed) · 89-6 MET (8 VERIFY READMEs action-tabled (3 now PASS incl frontend drift fix; 5 marker-blocked with owners); narrowings logged with original text) · 89-7 MET (doc parity 8 PASS -> 10 PASS, 347 -> 355 anchors, 0 FAIL; remaining 6 VERIFY all [VERIFY]-marker questions with named owners) · 89-8 MET (existing statuses untouched (test: capability_index still PARTIALLY_ACTIVE, package_init DEPRECATED); no edits under digital_twins/ or popula_dyn/ frozen trees) · 89-9 MET (test asserts every evidence_pointer exists on disk; CI deliverable audit green) · 89-10 MET (full CI pass; delta pass; registry/MISSION_MAP/H89 log/validation ledger/PLAN_STATE updated; no commit made)

New capability table

hypothesis.claim_strength ACTIVE cross_cutting support (kernel_bus/economy/sim importers); sim.gate_suite ACTIVE cross_cutting measure (orchestrator gates job); sim.units_layer PARTIALLY_ACTIVE cross_cutting support (units_audit+brief probe); ops.must_be_true_ledger ACTIVE cross_cutting measure (CI --check + brief probe); ops.orchestrator ACTIVE cross_cutting act; ops.deliverable_audit ACTIVE cross_cutting measure (CI step); ops.state_brief ACTIVE cross_cutting support (regen pipeline); ops.mission_coverage ACTIVE cross_cutting measure (derived_regen); ops.rules_registry ACTIVE cross_cutting support (CI H55); ops.closure_verifier ACTIVE cross_cutting measure (safeguard_audit consumer); economy.privacy_dsar ACTIVE economic_capacity act (CI guard + brief probe). Already registered, not duplicated: sim.capability_index, data_vault.ingest.

Matrices summary

pillars_no_active (either role): civilizational_resilience, energy_and_resources, human_productivity, industrial_capacity, space_capability, technological_capability. Lacking ACTIVE measure: all 9. Lacking ACTIVE act: all except economic_capacity. UNK 14 (11 deprecated + 3 digital_twins). Cross-cutting 60, pillar-specific ACTIVE total 1 (privacy_dsar act).

Conflict log

C1 RESOLVED doc-side (bridge anchored to modules/argu_god/debate_agent.py:emit_belief_signal()). C2 RESOLVED doc-side (bridges anchored to defining symbols; stock __init__/constants rows anchored). C3 RESOLVED by narrowing (smoke-test row + game-server bullet; originals in H89 log). C4 NOT auto-resolved: SIM-05/KRN-01/DSL/REV/FIN/OPS-07 questions stay VERIFY with owners. C5 transparency: frontend drift (H78 counting) fixed same pass.

Parity before/after

8 PASS/8 VERIFY/0 FAIL 347 anchors -> 10 PASS/6 VERIFY/0 FAIL 355 anchors. Gained: debate_argu, stock_analyser (frontend restored to PASS). Remaining VERIFY: agent_runtime, digital_twins, economy, fireflow_app, kernel, populaDyn_simu — all [VERIFY]-marker questions.

Tests

New tests/test_h89_self_map2.py (7 tests). Updated pins: test_h69_mission, test_h72_pillars, test_h84_self_map (counts 88/28/30/19/11, cross 60, pillars_no_active 6). Delta CI pass (incl F-04 parity); full CI pass.

Deviations

Recon Q3 initially missed the F-04 projection mechanism (searched capability_registry.py only); CI delta caught it, projection re-written via the designed --write path, doc log corrected. Carried as disclosed deviation, not hidden. INFRA_OWNER_GROUPS extended (sim/ops) in both synced copies — deliberate guard evolution, negative controls still fail for non-infra cross_cutting.

Open items / decisions pending

Ratify cross_cutting (guard-enforced since H84, human ratification still pending) incl new sim/ops groups; digital_twins CCI mapping for 3 UNK caps; C4 owners' answers (SIM-05, KRN-01, DSL, REV, FIN); ADR-H83 approval still pending. No activation/deprecation performed.

## Decisions made/pending · Human actions

Made this batch: H85–H89 executed on user directives (silent-steps mode carried).
New registry entries: CLM-01 (deliverable existence, ENFORCED + CI), PRIV-01
(retention/DSAR map, ENFORCED + CI), unit-baseline += pilot tables; H89 registers
11 capabilities and extends INFRA owner groups (sim/ops, both synced copies).
Pending (Batch 9 review §6 carryover + new): protocol amendment (seed-set pass-rate,
recommend approve) · strike 2 (recommendation WAIT — H87 reaffirms) · ADR-H83 approval ·
`cross_cutting` ratification (incl. new sim/ops groups) · digital_twins CCI mapping (3 caps) ·
H84/H89 conflict owners C4 answers (SIM-05, KRN-01, DSL, REV, FIN, OPS-07) ·
narrowed-claim review · H42 correction (cite external FireFlow path vs generate copies) ·
retention periods per class (all PLACEHOLDER-FOR-COUNSEL) · any live DSAR execution ·
Delhi capital-proxy option (memo PRO: D now/A retained) · HA26 form · counsel session ·
sender set-up · D1 · enable `pie-slow-tier.timer` + backup timer · FireFlow commit plan ·
engine-drift bisection handout (new H88 follow-up candidate: restore a reaching
dual-pass envelope; unlocks R-10/11/12 requireds).
Human actions done: H85–H89 executions approved by directive. All above remain human-owned.

## Deviations roll-up

- H85: guard wired into CI rather than `close_handout` (handout-sanctioned fallback);
  audit needed three extractor-hygiene iterations before the missing-list was
  trustworthy — disclosed in §10.
- H86: `expire()` execution covers only the warm-lead class (others report-only);
  `pilot_ledger._is_suppressed_con` extended additively for suppression hashes.
  Live-store invariant held logically (hash identical), though brief probes in later
  handouts materialised empty pilot tables (schema-only, baselined at H87).
- H87: urban K/Y0 comparison in pack-internal units (declared caveat; verdict rests
  on unit-safe oracle clause); `model_gaps.json` not hand-edited (gates-generated,
  H82 precedent); 2024-origin init refusal flagged; en-route fixes: seed_hypotheses
  blocked-create crash (pre-existing), status-docs regen, H73 card-count pin.
- H88: sensitivity runs tied on variant A (all-zero tie, prereg tie-break); R-05/R-09
  contradiction carried as caveat notes, not a CONTRADICTED status (status encodes
  extraction provenance); governance rerun skipped (existing artefact usable);
  PLAN_STATE row + iteration 118 completed manually after close-prep row came back
  empty live (disclosed in Inter-handout changes).
- H89: recon Q3 missed the F-04 projection mechanism — delta CI caught it, fixed via
  the designed `--write` path, log corrected in place; frontend PASS regression
  (H78 stricter shorthand counting) fixed same pass and logged as C5; PLAN_STATE row
  + iteration 119 manual as H88.
- No criterion silently upgraded anywhere: H87 spends no strike; H86 decides no period;
  H85 recreates nothing; H88 interpolates nothing and attributes nothing beyond
  evidence (UNATTRIBUTED); H89 activates/deprecates nothing.

## Re-prioritisation requests (next batch candidates, PRO)

1. **Engine-drift bisection (new, from H88):** restore a reaching dual-pass envelope
   by bisecting engine changes since the H10 run (2026-11-11) — needs an approved
   handout (engine-history work; git archaeology was out of scope under standing
   rules). Unlocks R-10/R-11/R-12 required values and re-extraction of H14 bounds.
2. **Strike-2 discipline:** WAIT stands after H87 — next grounded step is a K6a
   design-only accumulation diagnosis (Batch 11 candidate) with fresh D8′
   pre-registration; K0-only variants are oracle-capped at ~0.
3. **Self-map follow-through (H89):** no pillar has an ACTIVE measure capability —
   upgrading `sim.capability_index` (PARTIALLY_ACTIVE, pipeline-consumed) needs a
   recorded approval decision; digital_twins CCI mapping (3 UNK caps) likewise.
4. **Human unblockers:** retention-period decisions (counsel), ADR-H83 +
   `cross_cutting` ratifications, protocol amendment, HA26, D2 counsel, sender set-up —
   mechanics now exist; the decisions are the remaining work.
5. **Enable timers** (`pie-slow-tier.timer`, backup) so cadences are structural.
<!-- END system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md -->

## Orientation

### `HANDOVER.md`

- group: Orientation
- bytes: 30742
- lines: 234 of 234
- modified: 2026-12-15T18:06:32+00:00 (fresh, 11.05h old)
- sha256: `34fb098a3a16d4ee4292fcf312a0a3e3ded3a67501233fe999b33a997d7ccebc`

<!-- BEGIN HANDOVER.md -->
# Handover — Research Development Loop 

Point your agent harness to this file to start autonomous research development. Static pointers (no duplication) — follow links.

**Batch-track work (Batch 7 COMPLETE 2026-12-13, H70–H74; combined report `pie_batch7_handouts/BATCH7_combined_completion_report.md`; Batch 6 complete before that):** long jobs go through the durable queue (`scripts/ops/orchestrator.py submit|worker|list|status|logs|cancel|resume|purge|explain`, queue `data/orchestrator.db`, worker unit `deploy/pie-orchestrator.service` **disabled until the human enables it**). Start at
`system_devpt_reports/sim_twn/pie_batch7_handouts/BATCH7_combined_completion_report.md` — status,
session-start packet, baseline numbers, human gates, known defects, definition of
done. Handout status
lives in `system_devpt_reports/sim_twn/PLAN_STATE.md`, never here.

## Initialize protocol — say `initialize` and point at this file

A fresh session that receives `initialize` + this file must reach working
condition for ALL project operations before any task work. Do these steps
in order, then report readiness (≤200 words) and wait for the task:

1. **Tool-surface audit (native + MCP) — flag clashes first.**
   - Inventory this session's direct/native tools (read/edit/write/shell/
     execute+Code Mode `search`, …) — do not assume; name what exists.
   - Check MCP: `opencode mcp list` → `pie` must show `connected`. If failed,
     diagnose in order: `mcp` SDK installed in myenv (`requirements.txt`:
     `mcp==1.30.0`)? server entry `mcp.servers.pie` in `opencode.json`
     (V2 shape, `protocol: legacy`)? one cheap live call (e.g.
     `pie.session_delta`) proves end-to-end — verify its row incremented in
      kernel.db `tool_stats` (input+output chars recorded since 2026-12-11).
      A stale failure snapshot after
     an install fix needs a service restart (`opencode service restart`).
   - **Clash scan:** compare PIE-exposed tools against native equivalents.
     KNOWN overlaps are already denied in `opencode.json` → `permissions`
     (`pie_find_tool`, `pie_get_tool_schema`, `pie_get_workspace_info`,
     `pie_read_section`, `pie_cross_file_edit`, `pie_git_*` ×4) because
     native `search()`/read+grep/edit/shell cover them — see agent_core
     README §Tool Search for scope. Kept uniques: `file_skeleton`,
     `who_imports`, `tool_anatomy`, `check_before_edit`, `file_diff`,
     `checkpoint_info`, `undo_last_edit`, `close_handout`, `recon_pack`,
     `run_affected`, `session_delta`, plus Batch A–E efficiency tools
     (2026-12-11): `handout_step`, `structured_read`, `md_outline`, `env_probe`,
     `session_summary`, `context_budget`, `compact_history`, `module_profile`
     (19 pie tools total; `structured_read` reviewed — JSON projection has no
     native equivalent, no clash). Flag any NEW clash (same capability,
     different name), any catalog tool that errors, and any denied tool
     still visible (stale catalog) to the user BEFORE proceeding — never
     silently work around or double-call overlapping tools.
   - Plugin check: `.opencode/plugins/read-skeleton/` loads (service log)
     but its hook does not fire for harness-direct `read` in this
     deployment — known limitation, do not chase it during initialize.
2. **Kernel ops first, then state hydration (cheap first, no whole-file reads):**
   run kernel orientation before anything else — `scripts/kernel/topic_ops.py doctor`
   (record integrity + issues; prune logs via `scripts/kernel/prune_kernel_logs.py --keep 200`
   when rows >200, per `kernel_ops.md` §Log Hygiene), then read the **last
   recorded iteration** (`pie.session_delta` excerpt, or `project_history`
   `iteration_log` latest node) and be able to state in 2–4 lines what the
   user last did / where the previous session ended. Then hydrate:
   `pie.session_delta` (newest PLAN_STATE rows, last CI, top unverified
   closures) + `pie.session_summary` handoff (last session worklog/file-facts);
   fallback = `generated_reports/state_brief.md` Batch facts +
   `PLAN_STATE.md` handout-sequence head + `decisions.json` D-states.
   Read `AGENTS.md` rules already in your context; do not re-read
   `state_brief.py`/`PLAN_STATE.md` wholesale.
3. **Environment sanity (one probe):** direct myenv python imports
   (`mcp`, `pint`, `hypothesis`, `importlinter`) + `scripts/dev/handout_sm.py validate`
   + `scripts/dev/rules_registry.py --check --no-imports`. Kernel integrity
   (`topic_ops.py doctor`) only when the task touches kernel/topics/logs.
4. **Workflow binding:** handout task → `handout_sm.py --handout <ID> status`
   (resume or start at `intake`; prefer `pie.handout_step` compact over shell
   status dumps); module task → research_development loop
   (`develop_orient(module=...)` first). Gate tier is risk-based: `--tier delta
   --changed <paths>` by default (smoke guards + affected tests + as-built
   check; `gates_delta` token); `--tier full` only when shared substrate
   touched (conftest/paths/kernel/`ci_local.py`/`state_brief.py`) or
   baseline stale >7d — the full step is fingerprint-cached and xdist-parallel
   (`PIE_CI_XDIST=0` disables). On CI failure rerun only the failed nodeids,
   never the whole suite per fix; a passing affected/re-audit run counts as
   gate evidence instead of an immediate second full CI.
   Ask execution mode per the two mandatory sections below before iteration 2+.
5. **Report:** MCP status, native tool inventory one-liner, clashes flagged
   (or "none beyond known-denied"), last iteration + CI state, open human
   gates relevant to the upcoming task. `initialize` alone never starts work.

## Session lessons (H65–H69 + CI-speed, 2026-12-12) — read before burning tokens

That session accumulated **641.8k tokens**; fixed catalog/system overhead was ~3–4% — tool-result history was ~96%. Rules that measurably helped, now encoded:

- **Reads:** `pie.file_skeleton`/`pie.md_outline`/`pie.structured_read` before full reads (files >300 lines: skeleton first, then targeted sections); `grep -c` before content greps; tail every shell output. Module purposes live in each `codebase/modules/<m>/module.json` (H69) — read it before re-deriving. `pie.json_delta(a,b)` for before/after JSON compares; `pie.recon_pack` for handout recon.
- **Start/verify loops:** `pie.handout_kickoff` (session_delta+status+env_probe+handoff+recon in one call) and `pie.gate_loop` (affected mapping or exact nodeids) replace ~6 serial calls each. `pie.check_before_edit` now flags **FROZEN** paths (freeze-manifested files — never edit without an approved manifest update; popula_dyn lesson). On CI failure rerun **failed nodeids only**, never the suite per fix.
- **Gates:** delta tier by default (above); full only shared substrate/>7d/batch-close (fingerprint-cached + xdist). Per-tier CI records: delta/smoke/fast write `ci_local_run.<tier>.json`, full record untouched.
- **Known defects (fixed in repo, may need host restart to take effect):** KernelDB `check_same_thread=False` (MCP worker threads previously broke `pie.handout_step` persist + `session_summary` silently — shell `handout_sm.py` remains the authoritative SM writer until the MCP service restarts); `pie.context_budget` falls back to the largest stored PIE-loop session when no live state exists (harness sessions still aren't in that store). `.opencode/plugins/tool-guard/` (skeleton-on-read, shell-output compression, freeze pre-edit block) is mock-validated only — verify it actually fires after the next harness restart; the older `read-skeleton` plugin's hook never fired for harness-direct reads.
- **Compaction:** `pie.compact_history` between handouts; fresh session per handout past ~150k accumulated tokens. The `batch_execution` graph (Context Links #1) encodes this loop — drive it instead of re-deriving the process.
- **Non-vacuity (H71/SD-043):** a safeguard that examines nothing is RED, never skip-as-pass; a skip is AMBER-visible with reason, and dependent closures degrade instead of counting as verified. Declared per rule as `evidence_metric` + `min_evidence` (meta-guard enforced); inventory + live counts in `scripts/dev/safeguard_audit.py` and Brief §safeguards. Standing rule 19 in master handout v6.
- **Session-optimization tools (2026-12-13, iteration 103):** `pie.handout_drive` (multi-node SM advance), `pie.gate_triage` (CI failure classification + rerun nodeids), `pie.artifact_digest` (counts-first caps for big artifacts), `pie.json_patch_lines` (validated JSON list edits), `pie.derived_regen` (derivative regen chain), `pie.fetch_once` (sha256 download cache + PDF text), `pie.harvest_facts` (mechanical post-chat fact extraction); `run_affected` dry-run preview (count + broad warning); `expectation pins` CI smoke step (pins checked pre-gate); hooks: session-digest pre-chat plugin (fires live), tool-guard post-edit LOC warn, loop finally fact harvest. MCP catalog needs a service reload to expose the new pie.* tools (native registry verified). Pitfalls + patterns: `batch_execution.md` §Pitfalls encountered H70–H74. Batch 8 additions (2026-12-14): `pie.test_profile`/`tree_hash`/`gates_run`/`external_patch`, `json_patch_lines` v2 (expanded/nested JSON), ci durations artifact, heredoc-blocker + registry-consumer + pitfall-retrieval hooks — see `system_devpt_reports/agent_core/batch8_session_optimization_suggestions_2026-12-14.md` §8 status.

## Modules (co-development — task source is each module's status.md, not here)

| Module | Simulator | Task source (Next) | Roadmap | Shipped docs |
|---|---|---|---|---|
| Population sim | `popula_dyn` | `system_devpt_reports/populaDyn_simu/status.md` → Next | `system_devpt_reports/populaDyn_simu/roadmap.md` | `.../populaDyn_simu/README.md` |
| Stock analyser | `stock_analyser` | `system_devpt_reports/stock_analyser/status.md` → Next | `system_devpt_reports/stock_analyser/roadmap.md` | `.../stock_analyser/README.md` |
| Economy (Moonshot) | `economy` (+`popula_dyn` firm side) | `system_devpt_reports/economy/status.md` → Next | `system_devpt_reports/economy/roadmap.md` | `.../economy/README.md` |
| FireFlow app (external) | `external:/home/manigupt/Hello/reddit-clone` | `roadmap.md` (`Now` marker) in external repo — docs live in-repo | `roadmap.md` in external repo | `README.md` in external repo |
| Control-works (external) | `external:/home/manigupt/Hello/control-works` | `roadmap.md` (`Now` marker) in external repo — docs live in-repo; subdirs may carry `module.json` (topic, commands, gates, e.g. drift_racer→`controlworks_arcade_games`, rocket2D→`controlworks_rocket`) | `roadmap.md` per-subdir slices in external repo | `README.md` in external repo |

Rule: fresh agent picks a module, loads its `module.json` first (`development/module_registry.py:load_module` — native sims at `codebase/modules/simulators/<sim>/module.json`, externals by absolute path), then reads its status.md `## Next` for the task (via `module_task_snippet`), then follows the unified loop below. Status.md is the single task source — never duplicate next-tasks here; history via `data/kernel.db` (+ `data/market.db` ledger for stock) hydration. Exception: external modules (FireFlow, control-works) use their in-repo `roadmap.md` `Now` marker as task source (resolved via the descriptor); lineage is `sim@commit` for native sims, `ch@contenthash` for zero-git externals; worker reaches them via absolute path + `bash workdir` (workspace-relative tools reject outside-root paths); kernel tags `fireflow_app` / `controlworks_<subdir>`; zero git (content-hash lineage); never touch personal files (`ToDo.md`, `name_ideas.md`).

Follow the unified loop in `data/workflows/research_development.json` (see `research_development.md` for node contracts) strictly via `develop.*` primitives — LLM thinks inside workflow, `workflow_engine` enforces transitions. No steps duplicated here — read workflow files.

## Integration target (PhasePlan track)

Kernel + FireFlow + economy + popula_dyn + digital_twins converge as a SINGLE integrated
application on the kernel bus (kernel = substrate: identity, events, memory; FireFlow =
economic execution + sensors; economy = books/graphs; twins = state estimate;
popula_dyn = policy laboratory). Plan: `system_devpt_reports/PhasePlan.md`, source
`system_devpt_reports/FixesIssues.md`. Standalone, excluded from this convergence:
stock_analyser (own ledger `data/market.db`, own loop) and control-works (external games).

## Execution Mode — Ask First (mandatory for fresh agents)

Fresh agents must ask user before iteration 2+:
`ask_user_question: Which execution mode? [Proceed stepwise with report after each step (inspect anomalies before next step) | Silent steps until validate (report only at loop)]`
Default is stepwise with report (safer for first MODEL fix). Respect choice for all subsequent `develop.*` calls in that iteration.
Before starting work, ask the user:
`Which execution mode? [Single session: do module work here directly | Module workers: launch one worker per module on demand (same task_id resumed per module), main session acts as orchestrator only]`
Default if no answer: module workers (proven pattern — one task_id per module: economy `ses_f892f855dffe9TPkdf76m05zG0`). Orchestrator verifies every worker leg (smoke + harness + line limits) before close, syncs status/README/roadmap docs, never bypasses gates.
Worker warmup rule: NEVER auto-initialize workers for all modules at startup. Main session starts with zero workers; only warm up a module worker when the user asks to work in that module. One user request = workers for the named modules only.
Worker efficiency rule: one standing worker per active module with multi-step goals (analyse → edit → verify in ONE session), never one worker per step. Briefs stay lean — last result summary plus file pointers, never full context dumps. Continuity passes through the brief; a new dispatch is a fresh session that re-reads everything. Prefer steering or re-tasking a live worker over spawning a replacement.

## Quick Start (conda env `myenv`)

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
opencode mcp list  # pie MCP connected? (see Initialize protocol above)
# Verify state (<2KB) without starting server:
conda run -n myenv python -c "import sys;sys.path.insert(0,'codebase');from development.development_state import state_text;print(state_text('popula_dyn'));print(state_text('stock_analyser'))"
```

## Context Links (read in order — minimal for new sessions)

1. `data/workflows/batch_execution.json` + `batch_execution.md` — **Batch execution loop** (H65–H69 formalized: approvals→baseline→recon→prereg→implement→affected-verify→delta/full gate→close→combined report, MCP calls named per node; drivable via `handout_sm.py --graph batch_execution.json --key batch:<ID>`; H70–H74-validated MCP chains (kickoff/handout_step/close_handout) + pitfall guardrails encoded per node — read its "Pitfalls encountered H70–H74" and "H75–H79" sections before new batch work). Specialised sub-loops formalized from Batch 8 (same driver via `--graph`): `data/workflows/d8prime_mechanism.json` + `.md` (oracle Step A → eligibility → hashed prereg → implement → evaluate-once → verdict/rollback, stop-rule strikes; MCP calls per node) and `data/workflows/test_suite_trim.json` + `.md` (measure → classify A/B/C → approve → apply → verify slow-subset + timings → report)). `data/workflows/research_development.json` + `research_development.md` — **Top-level 12-node loop** `start→orient→version_sync→hypothesis→decide_branch→{experiment,modify_code}→update_knowledge→evaluate→validate→loop→stop` (subgraphs: `kernel_ops.json`, `popu_sim_dev.json`, `stock_analyser_dev.json`). Contracts: `{id,goal,inputs,preconditions,actions,outputs,success,failure,next,mdRef}` via `development/contracts.py`. Handout lifecycle wraps this loop: `data/workflows/handout_implementation.json` + `.md`, driver `scripts/dev/handout_sm.py --handout <ID>` (state key `handout:<ID>`; nodes intake→awaiting_human→baseline→recon→prereg(conditional)→implement→verify→full_gate→close→stop). Session self-improvement: `data/workflows/auto_improvement.json` + `.md` (same driver via `--graph auto_improvement.json --key auto_improvement:<session-id>`; observe→detect→draft→awaiting_human→implement→verify→record→stop; rejections recorded as dismissal memory). Batch 10 addition (2026-12-15): `data/workflows/evidence_sweep.json` + `.md` (enumerate→classify→review→dry-run apply→verify→guard; H84–H87 audit patterns, per-node MCP calls + non-vacuity rule) and enriched `handout_implementation.json` actions (kickoff/tree_hash/gates_run/derived_regen/checklists); pitfalls H83–H87 appended in `batch_execution.md` (§Pitfalls encountered H83–H87, items 23–31) — read before new batch work.
2. `system_devpt_reports/kernel/README.md` + `usage.md` — Kernel capabilities & per-sim lineage/validity/retrieval docs (lazy-load only when task touches `kernel/**`, topics, signals, logs).
3. `system_devpt_reports/sim_twn/pie_batch7_handouts/BATCH7_combined_completion_report.md` — Batch 7 complete (H70–H74, 2026-12-13; Batch 8 candidates in that report: K1 vital-rate mechanism (needs D8′ per-mechanism approval), doc freshness by generation, FF dependency remediation, offer productization (D5 decided), energy-price level, handout_drive chain formalization). Earlier: `pie_batch6_handouts/BATCH6_combined_completion_report.md`. `PROJECT_RULES.md` + `integration/CONTRACT.md` sit in `system_devpt_reports/sim_twn/`.

## Operations pointer map (whole project — open the linked doc for details)

| Operation | Read first | Tool / command |
|---|---|---|
| Kernel cognition (topics, signals, lineage, validity, retrieval) | `kernel/README.md`, `kernel/usage.md`, `data/workflows/kernel_ops.md` | `scripts/kernel/topic_ops.py` (`doctor`, `add-node`, `add-edge`, `check`, `signals`, `batch`); `smoke_kernel.py`; `rebuild_db.py` for corruption recovery |
| Development history / iteration close | Core Invariants below + `kernel/README.md` §3.1 | `scripts/dev/record_iteration.py --spec <json> --write --render`; `render_iteration_log.py --write/--check [--last N (tail-only regeneration)]`; `04_iteration_log.md` is generated, never hand-edit |
| Handouts → kernel facts | `sim_twn/PLAN_STATE.md` + `kernel/README.md` §3.1 | `scripts/dev/import_plan_state.py`; `distill_history.py` (`--upgrade` for older facts); `kernel_history.py` is the shared helper |
| Debate / belief graph | `debate_argu/README.md`, `kernel/usage.md` | `topic_ops.py add-node/add-edge/set-stance/check`; `scripts/dev/record_removal.py` for rationale nodes |
| Codebase atlas & doc parity | `codebase_atlas/README.md`, `doc_parity.md` | `codebase/modules/codebase_atlas/main.py` (`--module-name`, `--compose-l0`, `--check-l0`); `atlas_output/code_rag.db`; `scripts/verify_citations.py`, `scripts/lib/citations.py`, `scripts/dev/doc_parity_gate.py --check/--write` |
| Kernel graph UI | `kernel_graph/README.md` | `modules/graph_rag/kernel_graph_api.py` (port 8011); `frontend/plugins/kernel_graph.json` |
| Extension plugins | `frontend/plugins/*.json` | `agent_core/server/plugin_routes.py` (`/api/plugins` list/start/stop/stop-all; guarded startup reap of owned PIDs) |
| Docs freshness / capability claims | each module `status.md`; `scripts/dev/render_status.py` | `validate_capabilities.py`; `report_freshness_tool` / `report_schema_check_tool` via `develop_validate` |
| Tests & gates | `scripts/ops/run_tests.py`, `tests/` | pytest fast tier; `smoke_kernel.py`; FireFlow backend **jest** (`cd backend && npm test`) plus bun-only pure suites (`bun test tests/`); no frontend/Playwright tests. **Test-tier policy (TST-03/H80):** no test leaves CI permanently — demote to `slow` tier (weekly orchestrator job `slow-tests`, Brief RED-stale >14d, guard `scripts/dev/check_test_tiers.py`) or retire only via `test_retirements.json` entry; `legacy_project_docs/tests/` is not retirement |
| Handout lifecycle | `data/workflows/handout_implementation.md`, `scripts/dev/handout_sm.py` | state-machine driver (`status/advance/reset/validate`, key `handout:<ID>`); close-out via `pie.close_handout`; long jobs via orchestrator queue (above) |
| Fresh-session initialize | §Initialize protocol above | MCP/native tool audit + clash flagging, `pie.session_delta` hydration, env sanity probes |
| Ops / safety | `scripts/ops/healthcheck.py`, `secret_scan.py`, `check_freeze.py` + `data/workflows/freeze.json`, `backup.py`, `check_db_copy.py`, `commit_guard.py` + `commit_guard.json` (`install_commit_guard.py` installs the local hook) | Durability/containment: online backups + sha256 + restore drill shipped (H40/H45/H50); per-set freshness (data/workspace/fireflow) + single FireFlow resolver `paths.fireflow()` with unresolved=red (H66/SIG-01); **off-machine UNSATISFIED (D1 deferred)** — git is not a backup, remote public by decision (DUR-02 loophole). Full runbook + archaeology: `kernel/usage.md` §Durability (this cell intentionally carries no history). |
| Master maps | `00_README_master.md`, `02_roadmap_master.md`, `03_loopholes_and_suggestions.md`, `04_iteration_log.md`, `05_implementation_plan.md` | status/next-task lookup only |
| External modules | §5–15 descriptors above | FireFlow / control-works use their in-repo `roadmap.md` `Now` marker and descriptor commands |

## Module READMEs & loophole closure map

Fresh agents: read the module README before editing that module. Each one carries a **loopholes closed** table with file+symbol evidence; the register itself is `system_devpt_reports/03_loopholes_and_suggestions.md` (✅ DONE markers). Development history is **active in the kernel** (`project_history` topic + `dev_change` events); `04_iteration_log.md` is its generated, read-only view (regenerate with `scripts/dev/render_iteration_log.py --write`). `system_devpt_reports/sim_twn/PLAN_STATE.md` handouts are registered as `handout_log` nodes via `scripts/dev/import_plan_state.py`.

| README | Loophole IDs documented there |
|---|---|
| `system_devpt_reports/agent_core/README.md` | INT-05 (`economic_*` tools), DBT-06 (import hygiene) |
| `system_devpt_reports/agent_runtime/README.md` | INT-01/02/04/05/06, OPS-01/02/03/06/07, STR-05, DBT-04 |
| `system_devpt_reports/debate_argu/README.md` | DBT-01…08 |
| `system_devpt_reports/digital_twins/README.md` | TWN-01, INT-07, SIM-01 pointer |
| `system_devpt_reports/economy/README.md` | INT-01…07, REV-02/03/04/07, STR-05 |
| `system_devpt_reports/fireflow_app/README.md` | INT-01/02/03/04/07, FIN-01…08, OPS-02/04, DOC-01 |
| `system_devpt_reports/kernel/README.md` | KRN-02/04/05/06/07/08, DOC-03/07, DBT-01/02/03 |
| `system_devpt_reports/kernel_graph/README.md` | Kernel graph extension: read-only API, plugin wiring, module-scoped knowledge facts (no loophole IDs) |
| `system_devpt_reports/populaDyn_simu/README.md` | SIM-01/02/03 |
| `system_devpt_reports/sim_twn/README.md` | Pointer to register/log + STR-01 freeze guard |

Plan bridges: `system_devpt_reports/05_implementation_plan.md` (work items), `02_roadmap_master.md` (what is unbuilt).

Plan-mode rule: do NOT re-verify checklist steps 1-5 by reading 10+ implementation files (`development/*`, `kernel/*`). Trust `workflow_engine.enforces transitions`; read extra files only when hypothesis gated to that path.

## Core Invariants (do not reinvent)

- **Iteration history in kernel:** the kernel is the *active* log. At iteration close write a structured spec with `scripts/dev/record_iteration.py --spec <file.json> --write --render` — it adds one `project_history` node (kind `iteration_log`, full body in metadata) + one thin `dev_change` event, then regenerates `04_iteration_log.md`. Never hand-edit that generated file. Legacy backfill: `scripts/dev/import_iteration_log.py`; plan handouts: `scripts/dev/import_plan_state.py`. `graph.json` is likewise derived.

  Spec fields: `{iteration, date, tag?, goal, outcome, changes, tests, register_changes, open}` — full schema + rendering rules in the `record_iteration.py` docstring.

  `changes`/`tests` accept `[name, detail]` pairs or plain strings (rendered as
  markdown tables); `register_changes`/`open` become bullets.
- **Git = syntactic lineage** `sim@commit` via `kernel/git_version.py:sim_commit(sim)` scoped per-sim patterns (`simulators/<sim>/**`, `modules/stock_analyser/**` via manifest); fallback hash.
- **Kernel = semantic validity** `ACTIVE→HISTORICAL` per-sim concept-level (`kernel/validity.py:mark_stale_findings` + `affected_by` via ontology-aware `_load_ontology_concepts()` from `modules/simulators/<sim>/ontology.yaml`).
- **Consolidated = materialized view** `kernel/compression_engine.py:recompute_consolidated` (`<2` remaining → `HISTORICAL`, else recomputed `avg_delta`).
- **Single persistence** `data/kernel.db` (SQLite) — no second store (simulation_runs, semantic_nodes, workflow_states all there; stock research ledger lives in `data/market.db` as domain store, findings mirrored to kernel). New stores must be classified in `scripts/ops/store_registry.json` or the H60 store-coverage guard fails (CI + healthcheck).
- **Module admission (H62, D13-C hybrid):** new modules/packs need a `module.json` descriptor (topic/capability), rules-registry links, `stamps: true`, declared `units`, an invariant or explicit exemption, `job_type` if runs >1 min, and a docs pointer — enforced by the admission guard in `rules_registry.py` for post-baseline modules (baseline in `guards.admission_baseline_modules`); architecture ratchet fails on new import cycles/intra-SCC edges beyond `architecture_baseline`. Since H69 every baseline module also carries a mission descriptor (purpose/class/level/pillars/entrypoints/stores/tests/owner/last_verified; UNK allowed, counted) and legacy gaps surface in the State Brief `mission` section + `MISSION_MAP.md` instead of failing CI; capability nodes carry mission attributes (MOD-01/MOD-02).
- **Human-decision records are hash-chained (H77):** `approvals` + `pilot_events` (economy) carry an additive SHA-256 chain (`modules/economy/integrity.py`, append-only `integrity_chain` + per-row `prev_hash`/`entry_hash`); `verify()` is read-only, reports pre-migration rows as `legacy_unlinked` (never retro-chained), and healthcheck turns red on any broken/deleted/re-ordered link. Live migration only via `scripts/ops/migrate_audit_chain.py --check` (dry-run) then `--apply` after recorded human approval + snapshot.
- **Closed means checked:** an item may be marked closed/DONE only with a named executable check (test, probe, or command) recorded in `system_devpt_reports/sim_twn/rules_registry.json`. Items without one are flagged `UNVERIFIED CLOSURE` in the State Brief until a check exists. `PARTIAL` is a legitimate, stated result — never upgrade evidence to close an item. (Amendment C, approved/applied 2026-12-11, H61.)
- **Kernel in the loop** every research batch auto-registers one episode finding (`register_episode_finding(episode_summary(rid))` at `run_job` end; topic `sim_stock`); retrieve via `topic_store` hydrate→find/list before new research so contradictions (`contradiction_gate`) and prior evidence guide hypotheses. Durable record is `generic_memory`, not `graph.json` (regenerated view).
- **Renderer** `data/workflows/workflow_graph.html?graph=research_development.json` handles both legacy array and dict contract nodes.

## Loops (canonical contracts live in the workflow files — not duplicated here)

Module work: `research_development` loop via `develop.*` (`research_development.md`
node contracts; `develop_orient` is the preferred entry — native sim by name or
external by absolute path, descriptor loaded at runtime):

```python
import sys; sys.path.insert(0,'codebase')
from development.develop_tools import develop_orient
develop_orient({"query":"population","module":"popula_dyn"})
# → {module:{kind,topic,version,task,memory,commands,skip_nodes,metric_gates}, applicable:[...], allowed:[...]}
```

`applicable` = engine `allowed` minus descriptor `skip_nodes`. Run descriptor
`commands` via `bash workdir` (externals) or `develop.*` (native); close every
run with one kernel node on the module topic. Handout work follows
`handout_implementation.md` instead (outer lifecycle, same inner loop).

Loop mandate: ALL module work — native sims AND external dirs — runs inside the `research_development` loop via `develop.*` primitives (orient → hypothesis → decide_branch → experiment/modify → analyze → validate → loop). No raw execution outside the loop: no direct training launches, no manual experiment runs, no hand-written kernel nodes. Descriptor `commands` execute as loop experiment steps with the worker reporting back through `develop_analyze`/`develop_validate`, so gates, lineage sync, and docs-freshness apply to externals exactly as to native sims. Direct terminal use is for read-only inspection (logs, plots, `ps`) only.

Scope rule: research_development loop is for modules only (native + external). Kernel, workflow, or harness edits are out-of-loop — never drive them through `develop.*` or `develop_commit`, never run `git add`/`git commit`/`git push`/`gh` or any git command after them (not even `git add`). Kernel fixes are direct patches with no commit; commits happen only for module legs via `develop_commit`.

## Training discipline — one at a time (host is CPU-bound)

- Host runs ONE training at a time. Before any launch check `ps` for `train_nn/train/puffer` processes; if one is up, queue the next run, never parallelize.
- Direct myenv binary (`/home/manigupt/miniconda3/envs/myenv/bin/python`), never the `conda run` wrapper (broken: pygame missing + plugin error). Note `train_nn.py --generations` is an ABSOLUTE total, not additional (checkpoint at gen N needs `--generations N+k`).

### Opencode (blocking sessions — no async workers)

- Always launch via detached launcher (`run_train.sh` / `LOG=... ... &` / `nohup`), never block the session polling. Report PID + LOG path and return immediately; keep session free.
- User pings when training finishes — only then profile the log, estimate remaining time, and log the kernel node. Never run long blocking waits alongside another job.

## Measure Self-Improvement

Repeat same task from clean context; harness `development/eval_harness.py:run_all()` checks `workflow_conformance/recovery/adversarial_lineage/workflow_evolution/research_loop` (6/6, verified 2026-12-10). Goal: `iteration N+1 < N tool_calls` + better simulator.
<!-- END HANDOVER.md -->

### `README.md`

- group: Orientation
- bytes: 2371
- lines: 101 of 101
- modified: 2026-11-08T06:34:34+00:00 (stale, 910.59h old)
- sha256: `944aa374eafe0651b7de8cc876247bfc639f5d16292f19fc04335670972648a5`

<!-- BEGIN README.md -->
# 🧠 Agent Unit_PIE 

- Name resembles __init__.py

### Universal Unit Pattern Intelligence Engine (PIE) 

- **Human-in-Loop Argument Intelligence System**
- **A filesystem-backed LLM-powered Pattern Intelligence System**
- **A Self-Evolving Intelligence Operating System**

---

##  Under active development. Not ready yet

---

## Research engine (TWN + SIM + SMDE)

Docs index: `system_devpt_reports/sim_twn/README.md` · live plan:
`system_devpt_reports/sim_twn/PLAN_STATE.md` ·
shared types: `codebase/modules/common/README.md`.

---

## ⚙️ Setup to Get Started

### Install dependencies
```bash
conda activate <_my_envt_>
python -m pip install -r requirements.txt
```

### Run Agent
```bash
cd /path/to/Agentic_Unit_PIE
AGENT_SKIP_AUTH=true python codebase/server.py
```

#### Environment Variables
- `AGENT_WORKSPACE_ROOT` — override workspace root (default: process CWD)
- `CODEBASE_ATLAS_DIR` — path to atlas output dir with `graphdata.json` (default: `<workspace>/atlas_output/`)

---

## 🔮 Core Vision

Agent_Unit_PIE is about **Building Persistent Machine Cognition** that builds **A Recursive World Modeling Infrastructure** which continuously:

```text
observe reality
understanding systems
compress knowledge
finds hidden patterns
extract meaning
modeling reality
simulate future possibilities
generates strategies
optimizes systems
recursively evolve understanding
improves itself
improving civilizations
augmenting human intelligence
```

while maintaining:

* temporal awareness
* causal understanding
* hierarchical memory
* multi-domain reasoning
* adaptive compression
* persistent cognition

across all scales of systems and across every type of unit:

* humans
* codebases
* software projects
* organizations
* companies
* cities
* states
* countries
* markets
* ecosystems
* civilizations
* AI societies
* knowledge systems

The project aims to build persistent evolving world models and digital twins for all kinds of systems.The system transforms raw observations into evolving structured knowledgebases using a signal-centric architecture that scales beyond LLM context limits. The final goal of Agent_Unit_PIE is to create system that continuously:

* ingests information
* organizes knowledge
* extracts signals
* discovers patterns
* models reality
* simulates futures
* generates strategies
* improves itself recursively

---
<!-- END README.md -->

### `organism_architecture/README.md`

- group: Orientation
- bytes: 3184
- lines: 53 of 53
- modified: 2026-12-15T15:16:59+00:00 (fresh, 13.88h old)
- sha256: `e973eeade1454e5ae5d76e0a0c6018766f3f423874dbd8d303c04ac9cbd5955f`

<!-- BEGIN organism_architecture/README.md -->
# Organism Architecture

Conceptual target architecture layer for PIE, separate from the external
development council coordination in `pie_development_intelligence/`.
Source proposal: `legacy_project_docs/Streamline_agent_devpt.md` Prompt 4.

This directory defines what PIE is becoming; it is not an authorization to build
new engines or modules. Existing PIE modules map into these responsibilities
first; any new capability requires a documented gap, alternatives considered and
an approved handout. The blueprint is a hypothesis about what PIE should become,
not a mandate to build everything it describes.

## Documents
- `organism_blueprint.md` — shared design blueprint, **FINAL** as architecture
  reference (2026-12-15); implementation authorization none.
- `evolution_roadmap.md` — phased implementation plan, **FINAL** as architecture
  reference (2026-12-15); phases remain Proposed/Exploratory until approved
  handouts and readiness gates.
- `ORG_01_phase0_architecture_reconciliation.md` — Phase 0 documentation-only
  reconciliation handout, **APPROVED & EXECUTED — Phase 0 baseline ACCEPTED at
  human readiness gate 2026-12-15** (ORG workstream, separate from
  Batch 10/H-series); completion report and approval record appended.
- `ORG_02_operator_console_design.md` — Operator Console design handout for an
  extension inside the existing frontend, **APPROVED (read-only slice) —
  IMPLEMENTED & smoke-tested 2026-12-15**; action slice NOT authorized.
- `architecture_map.md` — Phase 0 baseline deliverable, **ACCEPTED at readiness
  gate 2026-12-15**: maps 3 hearts, 9 centres, 8 arms and 12 mechanisms to
  existing evidence.
- `ownership_interfaces.md` — Phase 0 baseline deliverable, **ACCEPTED at
  readiness gate 2026-12-15**: module/domain ownership, canonical data/state,
  interfaces, duplicates and integration boundaries.
- `gaps_uncertainties.md` — Phase 0 baseline deliverable, **ACCEPTED at
  readiness gate 2026-12-15**: dormant/incomplete/missing/disconnected/
  conflicting items and unresolved blueprint/roadmap questions.
- `decision_backlog.md` — Phase 0 baseline deliverable, **ACCEPTED at readiness
  gate 2026-12-15**: prioritized `ORG-D##` architecture proposals with
  alternatives, risks, prerequisites and human-owner flags; disposition still
  pending human decisions.

## Status rules
- Finalized architecture references are not implementation approvals.
- Human Development Director remains final authority; Gemini/Claude review was
  not requested for these drafts.
- Evidence labels: DOCUMENTED/VERIFIED/INFERRED/PROPOSED/UNKNOWN/CONFLICT; doc
  path citations; explicit non-goals; source precedence; baseline-measurement
  before numeric targets.
- Next step: read-only Operator Console slice (`codebase/frontend/operator/`,
  `/api/operator/*`, manifest `plugins/operator_console.json`) implemented and
  smoke-tested 2026-12-15. Human decision still required on canonical
  architecture/coordination action persistence before any action slice;
  decisions in `decision_backlog.md` remain pending disposition; Phase 1+ and
  new modules/engines remain unauthorized. Batch 10 / H-series continues
  separately.
<!-- END organism_architecture/README.md -->

## Organism blueprint and map

### `organism_architecture/organism_blueprint.md`

- group: Organism blueprint and map
- bytes: 37524
- lines: 710 of 710
- modified: 2026-12-15T13:35:35+00:00 (fresh, 15.57h old)
- sha256: `0f6376beee7ced91ca7ba8c050dfaccd55446e53736e4ba19dd942d9829f033e`

<!-- BEGIN organism_architecture/organism_blueprint.md -->
# PIE Organism Blueprint

**File:** `organism_architecture/organism_blueprint.md`  
**Status:** FINAL — approved as shared architecture reference (2026-12-15); implementation authorization: none  
**Scope:** Conceptual organism architecture and mapping to PIE's documented system domains  
**Planning horizon:** 3–5 years, with longer-term evolutionary direction  
**Companion document:** `organism_architecture/evolution_roadmap.md`

---

## 1. Purpose

This document defines an organism-inspired conceptual architecture for PIE (Pattern Intelligence Engine).

The purpose of the model is to organize PIE's long-term intelligence, action, resource-management and adaptation responsibilities into a coherent system. It provides a shared architectural language for:

- understanding PIE as one integrated system rather than a collection of unrelated modules;
- distinguishing central coordination from distributed specialist intelligence;
- organizing capabilities into three foundational systems, nine cognitive centres and eight capability arms;
- mapping those responsibilities onto existing PIE modules before proposing new ones;
- defining the mechanisms required for resilience, adaptation, controlled evolution and safe operation; and
- guiding future architecture decisions and the companion evolution roadmap.

**The biological analogy is an architectural metaphor, not a literal software specification.** PIE does not need one software module, process, agent or LLM for every named heart, centre, arm or biological mechanism.

The implementation should remain evidence-led, modular, economical and governed by explicit interfaces and human approval.

## 2. PIE identity and mission

PIE stands for **Pattern Intelligence Engine**.

PIE's long-term ambition is to become a universal intelligence and productive-capability system that can understand, model, improve and coordinate complex real-world systems.

Its intended capabilities include:

1. Perceiving environments and acquiring observations.
2. Organizing knowledge, evidence, memory and relationships.
3. Discovering patterns and forming hypotheses.
4. Building scientific models, simulations and digital twins.
5. Predicting outcomes and evaluating alternative futures.
6. Planning missions and allocating resources.
7. Coordinating agents, tools, workflows and specialist systems.
8. Performing approved operational and economic activities.
9. Measuring real-world outcomes and learning from them.
10. Identifying and proposing improvements to its own capabilities and architecture.

The strategic ambition includes immediate productive activity, long-term capability expansion and civilizational-scale objectives. These levels must remain connected without allowing distant ambitions to justify premature implementation.

PIE should optimize sustainable productive capability, not feature count or the number of agents and modules.

## 3. Organism architecture at a glance

The conceptual organism has three foundational hearts, nine cognitive centres and eight capability arms.

<pre>
                         PIE ORGANISM
                              |
             +----------------+----------------+
             |                |                |
        COGNITION           ACTION        SURVIVAL & GROWTH
          HEART             HEART               HEART
             |                |                |
      Understand,         Coordinate,        Sustain,
      remember, learn      create, execute    protect, adapt
             |                |                |
             +----------------+----------------+
                              |
                   CENTRAL STRATEGIC
                     INTELLIGENCE
                              |
            +-----------------+-----------------+
            |                 |                 |
       SPECIALIST         SPECIALIST         SPECIALIST
       COGNITIVE          COGNITIVE          COGNITIVE
       CENTRES            CENTRES            CENTRES
            |                 |                 |
            +-----------------+-----------------+
                              |
                       EIGHT ARMS
                              |
                 REAL-WORLD INTERACTION
                              |
                       OBSERVATIONS
                              |
                       LEARNING LOOP
</pre>

This diagram expresses responsibility and coordination, not a required runtime topology.

### 3.1 Three hearts

The three hearts describe the foundational functions that must remain coordinated.

| Heart | Primary purpose | Core responsibilities |
|---|---|---|
| Cognition Heart | Understand reality and develop intelligence. | Perception, knowledge, memory, reasoning, modelling, prediction and learning. |
| Action Heart | Turn intelligence into coordinated activity. | Mission decomposition, agents, tools, workflows, execution and communication. |
| Survival and Growth Heart | Keep the organism viable and improve its capacity. | Resources, economics, reliability, security, risk, recovery and sustainable growth. |

The hearts are mutually dependent:

- Cognition without action can understand but cannot reliably change the world.
- Action without cognition can execute tasks without sufficient understanding.
- Both without survival and growth can consume resources, become unreliable or fail to sustain operations.

No heart should become an independent competing intelligence core. They are coordinated responsibilities within PIE.

### 3.2 Nine cognitive centres

The nine-centre model consists of one central coordinating intelligence and eight distributed specialist centres.

The centres are **logical responsibilities**, not a requirement for nine separate agents or modules. A centre may be implemented across multiple existing components, and a component may support more than one centre where ownership remains clear.

| # | Cognitive centre | Primary responsibility | Typical questions |
|---:|---|---|---|
| 1 | Strategic Intelligence | Maintain mission alignment, priorities, governance and system-wide coordination. | What matters now? Why? What should be done next? |
| 2 | Perception | Acquire and interpret signals and observations from internal and external environments. | What is happening? How reliable and current is the evidence? |
| 3 | Memory | Preserve, retrieve and relate knowledge, observations, decisions and history. | What do we know? What happened before? Where is the evidence? |
| 4 | Scientific Intelligence | Form hypotheses, investigate mechanisms, construct models and test explanations. | Why might this happen? What evidence could falsify the hypothesis? |
| 5 | Planning | Translate objectives into scenarios, missions, tasks, dependencies and roadmaps. | What sequence of actions can achieve the objective? |
| 6 | Economic Intelligence | Evaluate opportunities, costs, returns, resource allocation and sustainability. | What creates durable value? What should resources support? |
| 7 | Engineering Intelligence | Design, build, test, maintain and improve PIE's technical capabilities. | What should be changed? What is the simplest reliable design? |
| 8 | Operational Intelligence | Coordinate agents, tools, workflows, schedules and execution. | Who or what should act? Is execution proceeding correctly? |
| 9 | Adaptive Intelligence | Detect risk, anomalies, changing conditions and failures; support safe adaptation. | What is changing? What could fail? How should PIE recover or adapt? |

#### 3.2.1 Central strategic intelligence

Strategic Intelligence is the coordinating centre.

Its responsibilities include:

- maintaining the mission hierarchy and strategic constraints;
- evaluating system-wide priorities;
- coordinating the specialist centres;
- resolving resource and dependency conflicts;
- selecting which questions require deeper analysis;
- maintaining a coherent view of current state and intended direction;
- ensuring proposed actions respect governance and permission boundaries; and
- escalating consequential decisions for human approval.

Central coordination must not mean that every specialist decision requires central micromanagement.

#### 3.2.2 Distributed specialist autonomy

The eight specialist centres should have bounded autonomy within explicit responsibilities and interfaces.

A specialist centre may:

- investigate a problem;
- use approved tools and data;
- develop a recommendation;
- report evidence, uncertainty and limitations;
- request support from another centre; and
- execute only those actions within its approved permissions.

Centres should share relevant knowledge and coordinate through defined contracts. They should not maintain conflicting copies of critical state or silently override one another's authority.

#### 3.2.3 Coordination principles

1. Strategic alignment is centralized; specialist reasoning can be distributed.
2. Authority and permissions are explicit.
3. Shared facts and decisions have traceable sources.
4. Specialists can challenge strategic assumptions with evidence.
5. Conflicts are surfaced, not hidden.
6. No centre is presumed infallible.
7. Human authority remains in place for consequential architecture, financial, security and real-world decisions.

### 3.3 Eight capability arms

The eight arms represent how PIE applies its intelligence to the world. An arm is a capability family, not necessarily a single software component.

| # | Capability arm | Purpose | Illustrative capabilities |
|---:|---|---|---|
| 1 | Reality Interaction | Interact with real-world systems and environments. | APIs, sensors, databases, operational systems and approved physical interfaces. |
| 2 | Knowledge Acquisition | Acquire, normalize and organize information. | Research, data connectors, document ingestion, entity resolution and evidence capture. |
| 3 | Scientific Experimentation | Test hypotheses and investigate possible futures. | Experiments, simulation, model calibration, validation and benchmarking. |
| 4 | Creation and Development | Create and improve digital capabilities. | Software development, architecture, testing, documentation and agent creation. |
| 5 | Economic Activity | Identify and produce measurable economic value. | Opportunity discovery, service delivery, contracts, transactions and cost analysis. |
| 6 | Operations | Run and coordinate ongoing activities. | Scheduling, task execution, workflow management, monitoring and recovery. |
| 7 | Communication | Exchange information with people and systems. | Reports, notifications, collaboration, interfaces and external communication. |
| 8 | Exploration | Discover new domains, technologies and opportunities. | Open-ended research, technology scouting, capability discovery and frontier experiments. |

An arm receives an objective, decomposes the work, selects suitable existing specialists and tools, acts within permissions, gathers results and returns evidence to the organism.

The arms should reuse existing capabilities. Creating a new arm-specific engine is justified only when a documented gap cannot be addressed adequately through existing modules or shared services.

## 4. Cross-cutting biological mechanisms

The following mechanisms describe qualities that should emerge across the organism. They are not automatically separate modules.

### 4.1 Chromatophores — contextual operating modes

**Biological analogy:** An octopus changes appearance in response to context.

**Architectural meaning:** PIE should adapt its operating posture to the current situation while preserving its core mission and governance.

Possible modes include:

- Research.
- Development.
- Normal operations.
- Growth.
- Resource-constrained or survival.
- Crisis or incident response.
- Maintenance.
- Controlled experimentation.

Each mode may adjust priorities, resource budgets, monitoring, allowed actions and approval requirements.

Mode changes must be explicit, observable and reversible. A crisis mode must not silently grant broader permissions.

### 4.2 Papillae — structural adaptability

**Biological analogy:** An octopus can alter its surface shape and texture.

**Architectural meaning:** PIE should be able to assemble and reconfigure capabilities to suit different tasks and environments.

Potential mechanisms:

- modular components;
- adapters and replaceable implementations;
- capability registries;
- configurable workflows;
- dynamically selected specialist agents; and
- composition of existing tools and services.

Dynamic composition should be preferred over uncontrolled creation of permanent modules or agents.

### 4.3 Suckers — fine-grained sensing and interaction

**Biological analogy:** Octopus suckers provide localized sensing and manipulation.

**Architectural meaning:** PIE should have many small, well-defined mechanisms for observing, querying and interacting with systems.

Examples include:

- focused data collectors;
- health checks;
- API adapters;
- event listeners;
- document readers;
- validation routines;
- domain-specific probes; and
- narrowly scoped action tools.

Each mechanism should have a clear source, purpose, permission boundary and output contract.

### 4.4 Ink defence — threat containment and incident evidence

**Biological analogy:** Ink creates an opportunity to escape a threat.

**Architectural meaning:** PIE should be able to contain harmful or abnormal activity and preserve evidence for investigation.

Potential responses:

- isolate a failing or compromised component;
- suspend a suspicious workflow;
- revoke or restrict a tool permission;
- stop unsafe execution;
- preserve relevant logs and state;
- alert the responsible human; and
- resume only through an approved recovery process.

The purpose is containment, never concealment. Failures and incidents must remain auditable.

### 4.5 Soft body — flexible modular architecture

**Biological analogy:** An octopus has a flexible body without a rigid skeleton.

**Architectural meaning:** PIE should support modularity and change without depending on a brittle monolithic structure.

Design implications:

- stable contracts around replaceable internals;
- explicit ownership of data and responsibilities;
- loose coupling where appropriate;
- versioned interfaces;
- adapters for external systems;
- minimal shared mutable state; and
- controlled migration and deprecation.

Flexibility does not mean absence of architecture. Clear boundaries are what make safe change possible.

### 4.6 Regeneration — controlled repair and replacement

**Biological analogy:** An octopus can regenerate damaged arms.

**Architectural meaning:** PIE should be able to restore or replace failed components while preserving important state and continuity.

Required foundations include:

- backups and restoration tests;
- versioned configuration;
- reproducible deployments;
- data migration procedures;
- component health checks;
- replaceable implementations;
- state reconciliation; and
- rollback procedures.

Self-repair must be bounded. A component must not rewrite critical production systems without approval and verification.

### 4.7 Jet propulsion — emergency response

**Biological analogy:** An octopus can rapidly propel itself away from danger.

**Architectural meaning:** PIE needs a fast, safe response when normal operation becomes dangerous or untenable.

Possible responses:

- enter a safe or degraded mode;
- stop nonessential tasks;
- halt high-risk transactions;
- isolate a failing dependency;
- preserve critical state;
- switch to an approved fallback; and
- notify the human operator.

Emergency actions should be predefined, tested and limited to their intended scope.

### 4.8 Homeostasis — operational self-regulation

**Biological analogy:** An organism maintains internal conditions within viable ranges.

**Architectural meaning:** PIE should continuously monitor and regulate its operational health.

Candidate variables:

- compute and API expenditure;
- storage and memory use;
- context-window utilization;
- agent and provider availability;
- task backlog and completion rates;
- failure and retry rates;
- knowledge freshness;
- infrastructure health;
- technical debt; and
- economic performance.

The system should establish baselines before setting targets. Thresholds and responses should be explicit, measurable and revisable.

### 4.9 Immune system — integrity and security

**Biological analogy:** An immune system detects and responds to threats.

**Architectural meaning:** PIE must protect its data, tools, agents, interfaces and operations from malicious, corrupted or unauthorized activity.

Threat classes include:

- malicious instructions embedded in external content;
- poisoned or misleading knowledge;
- compromised credentials or integrations;
- unauthorized tool use;
- abnormal agent behaviour;
- data corruption;
- unsafe code or dependencies; and
- attempts to bypass approval boundaries.

Potential controls include:

- least-privilege permissions;
- input validation and trust classification;
- provenance and integrity checks;
- isolation and sandboxing;
- audit trails;
- anomaly detection;
- credential protection; and
- human escalation for consequential actions.

### 4.10 Metabolism — resource budgets

**Biological analogy:** Metabolism converts resources into energy and supports life.

**Architectural meaning:** PIE must understand and allocate the resources consumed by its intelligence and operations.

Resource classes include:

- compute;
- time;
- money and API expenditure;
- storage;
- data acquisition;
- infrastructure;
- tools; and
- human attention.

Budgets should be associated with missions and tasks. Resource allocation should consider strategic importance, expected value, uncertainty, risk and opportunity cost.

### 4.11 Evolutionary laboratory — controlled experimentation

**Biological analogy:** Evolution explores variation under environmental selection.

**Architectural meaning:** PIE should test proposed improvements in isolated environments before adopting them.

The process should include:

1. A clearly stated hypothesis.
2. A baseline and comparison method.
3. An isolated experiment.
4. Reproducible inputs and configuration.
5. Evaluation against predefined criteria.
6. Risk and security review.
7. Human approval for production promotion.
8. Rollback capability.

Experimentation must not expose critical production data or systems to uncontrolled changes.

### 4.12 Ecological intelligence — environmental understanding

**Biological analogy:** An organism survives through interaction with its ecosystem.

**Architectural meaning:** PIE should model the external systems that influence its objectives and operations.

Potential domains include:

- customers and organizations;
- markets and competitors;
- cities and infrastructure;
- governments and public services;
- technology ecosystems;
- supply chains;
- energy and natural resources;
- populations and labour systems; and
- environmental conditions.

These models should be developed where a real research or operational purpose exists. The ambition to understand a domain does not by itself justify building a large simulator.

## 5. Mapping the organism to PIE's documented architecture

The mapping below uses documented architectural domains found in the available PIE strategic material. It is a conceptual responsibility map, **not an independent source-code audit** and not proof that every listed capability is fully implemented.

### 5.1 Existing architectural domains

| Documented domain | Documented responsibility or scope | Potential organism contribution | Evidence qualification |
|---|---|---|---|
| Kernel | Shared cognitive infrastructure described as including ontology, unit registry, memory, retrieval, signals, events, patterns, hypotheses, validity, lineage, bus and registries. | Cognition Heart; Memory; Perception; shared knowledge and evidence substrate. | DOCUMENTED in strategic architecture material; implementation maturity requires coding-agent verification. |
| Agent runtime | Agent execution, tools, workflows, commands, orchestration, research and human approval gates. | Action Heart; Operational Intelligence; Planning and Engineering support. | DOCUMENTED as an architectural domain; exact current interfaces require verification. |
| Knowledge and debate | Knowledge management, evidence, belief tracking, contradiction detection and hypothesis evaluation. | Memory; Scientific Intelligence; Perception. | DOCUMENTED as an architectural domain; module ownership and overlap require reconciliation. |
| Simulation | General civilization simulation, economic simulation and domain-specific modelling capabilities. | Scientific Intelligence; Exploration; scenario evaluation. | DOCUMENTED as an architectural domain; scope and maturity vary by implementation. |
| Digital Twins | Models of real-world entities, including cities and organizations, with provenance, calibration and validation. | Perception; Scientific Intelligence; Ecological Intelligence. | DOCUMENTED as an architectural domain; actual coverage and validation must be checked. |
| Economy | Opportunity discovery, economic analysis, revenue workflows and employment-related intelligence. | Economic Intelligence; Survival and Growth Heart. | DOCUMENTED as an architectural domain; operating results require evidence. |
| Codebase Atlas | Documentation and architectural intelligence, dependency graphs, module maps, symbol summaries and call relationships. | Engineering Intelligence; Memory; Adaptive Intelligence. | DOCUMENTED as an architectural domain; coverage and freshness require verification. |
| FireFlow | Real-world execution and economic transaction domains, described as including workforce, tasks, contracts, ledger, settlement and evidence collection. | Action Heart; Reality Interaction; Economic Activity; Operations. | DOCUMENTED as an architectural domain; PIE integration and transaction boundaries require verification. |

#### 5.1.1 Reconciliation anchors (2026-12-15)

Checked against these canonical pointers at finalization:
- `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` — current council snapshot (H85 complete; Batch 10; H86 proposed).
- `system_devpt_reports/sim_twn/MISSION_MAP.md` — 17 module descriptors, 77 capabilities, explicit grandfather gaps.
- `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` — 603 AST nodes, 699 import edges, 3 SCCs; ratchet in `rules_registry.json`.
- `generated_reports/state_brief.md` — measured state (kernel DB integrity ok; registry ACTIVE 18 / PARTIALLY_ACTIVE 29 / DORMANT 19 / DEPRECATED 11; fireflow_connected false; revenue 0; outreach sink).
- `system_devpt_reports/sim_twn/PLAN_STATE.md` + `Handouts_completion_review/` — H40–H85 history.
- `system_devpt_reports/sim_twn/deliverable_audit.md` + `deliverable_resolutions.json` — H85 reference audit (650 refs examined; 4 unique MISSING dispositioned).
- `system_devpt_reports/sim_twn/rules_registry.json` — 54 rules, 0 BROKEN; closures 43/43 checked.
- Module descriptors `codebase/modules/<name>/module.json` and module docs `system_devpt_reports/<module>/README.md`; FireFlow docs live in the external repo (`$FIREFLOW_ROOT`).

These are evidence pointers for Phase 0 reconciliation, not claims of independent source-code verification. Evidence statuses remain DOCUMENTED unless supported by coding-agent evidence; unresolved items remain in §10.

### 5.2 Responsibility mapping

| Organism responsibility | Candidate existing system(s) | Treatment |
|---|---|---|
| Strategic Intelligence | PIE-level orchestration, strategic planning and governance mechanisms | Map current ownership before proposing a dedicated coordinator. |
| Perception | Kernel event/signal mechanisms, data connectors, FireFlow evidence, twin inputs | Establish source, provenance, freshness and normalization contracts. |
| Memory | Kernel and knowledge systems | Preserve clear ownership of persistent knowledge and retrieval. |
| Scientific Intelligence | Simulation, digital twins, knowledge/debate and analytical components | Integrate evidence, hypotheses, experiments and validation. |
| Planning | Agent runtime, strategic planning and workflow systems | Separate strategic planning from operational scheduling. |
| Economic Intelligence | Economy and relevant operational/financial records | Connect opportunity evaluation with measured outcomes. |
| Engineering Intelligence | Codebase Atlas, agent development capabilities and engineering workflows | Use documentation and dependency evidence to guide approved changes. |
| Operational Intelligence | Agent runtime and FireFlow workflows | Preserve the boundary between intelligence/planning and execution enforcement. |
| Adaptive Intelligence | Monitoring, Kernel history, reliability and security mechanisms | Identify current ownership and gaps before adding a new subsystem. |

### 5.3 Important architectural separation

The available strategic material describes a useful division:

- **PIE:** cognition, intelligence, modelling and decision-making.
- **FireFlow:** real-world execution and economic transaction enforcement.
- **Kernel:** persistent shared cognitive infrastructure and world/operational memory.
- **Digital Twins:** state estimates and models of selected real-world entities.
- **Simulation systems such as `popula_dyn`:** hypothetical futures and experiments.

The intended feedback loop is:

**OBSERVE → MODEL → DISCOVER → HYPOTHESIZE → SIMULATE → DECIDE → APPROVE → EXECUTE → MEASURE → LEARN → IMPROVE**

This is an architectural target to assess, not a claim that the entire loop is currently operational.

A particularly important distinction is:

- a digital twin represents an estimated state of a real-world system;
- Kernel records observations, events, knowledge and history;
- simulation explores hypothetical states and interventions;
- PIE reasons about options and decisions; and
- FireFlow executes approved real-world workflows.

Avoid creating competing cognition, memory or transaction-ownership systems inside these boundaries.

### 5.4 Mapping rules

For each organism responsibility, the architecture review must record:

1. Candidate module or service.
2. Supporting documentation.
3. Evidence classification.
4. Existing capability and its maturity.
5. Current consumers.
6. Ownership and interfaces.
7. Missing or uncertain capability.
8. Whether the gap is solved by configuration, integration, extension or a new component.
9. Risks and dependencies.
10. Verification method.

If documentation is insufficient, mark the mapping UNKNOWN or CONFLICT rather than inventing implementation details.

## 6. Internal organism and external Development Council

The external AI Development Council must remain separate from PIE's internal organism.

### 6.1 PIE internal organism

The internal organism is the system being designed and evolved. Its centres, arms, hearts and mechanisms describe PIE's own capabilities and responsibilities.

### 6.2 External Development Council

The Development Council is an external human-supervised architecture and development process. It may include Claude, ChatGPT, Gemini, Grok, DeepSeek, Muse and future agents.

Its purpose is to:

- independently assess PIE's architecture;
- research and challenge proposals;
- create planning documents and implementation handouts;
- review completion reports;
- identify contradictions and risks; and
- recommend changes to the human development director.

The council is not an internal PIE cognitive centre, heart or arm.

### 6.3 Authority and implementation

| Role | Authority |
|---|---|
| Human Development Director | Final authority over priorities, architecture decisions and implementation approval. |
| External Development Council | Advises, designs, critiques and reviews. It does not approve its own implementation proposals. |
| Coding agent | Inspects source code, implements approved work and reports verification evidence. |
| PIE internal systems | Operate within their approved capabilities and permissions. |

The council may use rotating authorship and independent review. The original author prefix remains attached to a handout; review does not change authorship. Human approval is required before implementation.

## 7. Core organism operating cycle

The organism should progressively support the following cycle:

1. **Perceive:** Acquire observations from internal and external environments.
2. **Validate:** Assess provenance, freshness, trust, confidence and consistency.
3. **Remember:** Store and relate useful evidence, events, knowledge and decisions.
4. **Understand:** Identify patterns, relationships, constraints and possible causes.
5. **Model:** Construct hypotheses, simulations and digital twins where justified.
6. **Predict:** Estimate possible outcomes and uncertainty.
7. **Plan:** Decompose approved objectives into missions, dependencies and tasks.
8. **Decide:** Compare alternatives using strategic, scientific, economic and risk criteria.
9. **Authorize:** Apply human approval and permission controls.
10. **Act:** Coordinate agents, tools and operational systems.
11. **Measure:** Record actual outcomes, costs, failures and effects.
12. **Learn:** Update knowledge, models, priorities and future plans.

Not every task needs every step. Simple tasks may use a short path; consequential or uncertain tasks require stronger validation and approval.

## 8. Architectural design principles

### 8.1 Integration before expansion

Prefer connecting, activating and improving existing capabilities before introducing new modules or engines.

### 8.2 Clear ownership

Every critical responsibility, data entity and interface should have an identifiable owner. Avoid competing sources of truth.

### 8.3 Hierarchical coordination with bounded autonomy

Maintain central strategic alignment while allowing specialists to operate within explicit scopes and permissions.

### 8.4 Evidence before claims

Distinguish documented design, implementation evidence, tested behaviour, inference and proposal. Never report a proposed capability as implemented.

### 8.5 Modular flexibility with stable contracts

Allow internals to evolve while preserving explicit, versioned interfaces and migration paths.

### 8.6 Reality and simulation remain distinct

Record whether information is an observation, estimate, hypothesis, simulation output, prediction or decision. Never treat simulated outcomes as real-world evidence.

### 8.7 Human governance for consequential actions

Architecture changes, financial commitments, sensitive data operations, security-sensitive actions and consequential real-world execution require appropriate authorization.

### 8.8 Measurable productive capability

Evaluate PIE by the quality and usefulness of its outcomes, reliability, learning and sustainable value—not by the number of modules, agents or features.

### 8.9 Controlled self-improvement

PIE may identify gaps and propose changes. Experiments should be isolated, reproducible and evaluated. Production changes require approval and rollback capability.

### 8.10 Resource awareness

Compute, time, money, data, infrastructure and human attention are finite. Every significant mission should account for resource use and opportunity cost.

### 8.11 Provider independence and continuity

The architecture and development process should preserve project state independently of any one model provider. Provider outages or rate limits should delay only dependent work, not destroy continuity.

### 8.12 Security and resilience by design

Trust boundaries, permissions, auditability, backup, recovery and safe degradation are foundational concerns, not late-stage additions.

## 9. Non-goals and anti-patterns

The organism model does **not** require PIE to:

1. Create one software module for every heart, centre, arm or biological mechanism.
2. Run nine permanent LLM agents continuously.
3. Create a new engine whenever a conceptual capability is named.
4. Replace existing modules merely to make their names match the metaphor.
5. Build a universal ingestion platform before a real use case requires it.
6. Treat every simulation as a validated model of reality.
7. Give agents unrestricted authority to modify production systems.
8. Optimize module count, agent count, activation percentage or code volume as success measures.
9. Duplicate the Kernel's cognitive responsibilities in other modules.
10. Turn FireFlow into a competing intelligence core.
11. Build broad environmental simulations without data, validation and a defined decision use.
12. Allow the biological metaphor to override engineering evidence.

## 10. Open architecture questions

These questions remain open until supported by project documentation, technical inspection or explicit human decisions.

1. What is the current authoritative owner of system-wide strategic coordination?
2. Which existing components already perform parts of the nine cognitive responsibilities?
3. Which Kernel interfaces are stable and actively consumed?
4. How are events, signals, patterns, memory and retrieval connected in actual operation?
5. What are the authoritative data and transaction boundaries between PIE, Kernel and FireFlow?
6. Which planning responsibilities belong in strategic intelligence versus the agent runtime?
7. Which capabilities are shared services, and which should remain domain-specific?
8. Should reality ingestion remain distributed initially or evolve toward a shared service after concrete integrations prove the need?
9. Which operating modes are genuinely required, and what permissions change in each mode?
10. What level of specialist autonomy is safe and useful?
11. Which operational metrics and baselines are available for homeostasis?
12. What security, isolation, backup and recovery controls already exist?
13. What evidence should be required before PIE can recommend or execute changes to its own architecture?
14. Which dynamic agent or capability assembly use cases justify implementation?
15. Which scientific domain offers the strongest first demonstration of validated predictive intelligence?

## 11. Evidence and source limitations

This blueprint is based on the PIE strategic material and prior architecture descriptions available for this planning task. The available material describes architectural domains including Kernel, agent runtime, knowledge and debate, simulation, digital twins, Economy, Codebase Atlas and FireFlow. It also describes the intended separation between PIE cognition, FireFlow execution, Kernel memory and simulation.

The following limitations must remain explicit:

- This document is not a source-code audit.
- A module's documented purpose does not prove every described capability is implemented or operational.
- Exact module interfaces, ownership, dependency relationships and current maturity require reconciliation with current module READMEs, architecture records and coding-agent evidence.
- The exact contents and current status of every referenced project file were not all independently inspected for this draft.
- Where the available evidence does not settle a question, this document marks it as open rather than assuming an answer.

Before approval, the architecture review should reconcile this blueprint against the latest project snapshot, approved decisions, master architecture documents and relevant module READMEs.

## 12. Relationship to the evolution roadmap

This blueprint defines the conceptual architecture and design principles.

The companion `evolution_roadmap.md` should translate it into staged work, with:

- current-state evidence and gaps;
- documentation work separated from code implementation;
- dependencies and readiness gates;
- alternatives and rationale;
- measurable acceptance criteria;
- risk, recovery and rollback requirements;
- human approval points; and
- explicit distinction between existing, adopted, proposed and exploratory work.

The roadmap must not treat every concept in this blueprint as an approved implementation requirement.

## 13. Definition of architectural success

The organism architecture is successful when PIE progressively demonstrates that it can:

1. Maintain an accurate understanding of its own capabilities and dependencies.
2. Acquire and preserve trustworthy observations.
3. Organize evidence and discover useful patterns.
4. Build and validate models of relevant systems.
5. Predict outcomes with explicit uncertainty.
6. Coordinate specialist intelligence around shared objectives.
7. Turn approved decisions into reliable execution.
8. Measure real-world and economic outcomes.
9. Learn from those outcomes.
10. Improve its own capabilities through controlled, auditable evolution.

The objective is not to make PIE look like an octopus in its code structure.

**The objective is to build a coherent, adaptive, resilient and economically useful intelligence organism that can understand and influence the real world while remaining observable, accountable and under appropriate human governance.**

---

**Document status:** FINAL — approved as shared architecture reference (2026-12-15)  
**Implementation authorization:** None granted by this document  
**Next step:** Phase 0 documentation-only architecture reconciliation handout using the anchors in §5.1.1; no module creation or code without normal approval.
<!-- END organism_architecture/organism_blueprint.md -->

### `organism_architecture/architecture_map.md`

- group: Organism blueprint and map
- bytes: 30447
- lines: 97 of 97
- modified: 2026-12-15T14:10:34+00:00 (fresh, 14.99h old)
- sha256: `d17c9f573acc404fa46f18f8af05187eaec128004d813f533d192b618b52471b`

<!-- BEGIN organism_architecture/architecture_map.md -->
# Organism Architecture Map — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Additive reconciliation only; maps the organism model to documented PIE capabilities. No code/module/runtime authorization.
**Inputs baseline:** `organism_architecture/organism_blueprint.md`, `organism_architecture/evolution_roadmap.md`, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `generated_reports/state_brief.md` (generated 2026-12-15T12:52:38+00:00, commit `c088690`), `system_devpt_reports/sim_twn/rules_registry.json`, `system_devpt_reports/sim_twn/decisions.json`, `system_devpt_reports/sim_twn/PLAN_STATE.md`, module descriptors `codebase/modules/*/module.json`, and module READMEs. See `ownership_interfaces.md` for ownership detail and `gaps_uncertainties.md` for unresolved items.
**Evidence convention:** `DOCUMENTED` = stated in cited docs/descriptors; `VERIFIED` = cited generated measurement/CI artefact (not an independent source-code audit); `INFERRED` = reconciliation synthesis; `PROPOSED` = target concept; `UNKNOWN` = no adequate evidence; `CONFLICT` = sources disagree/stale. No new source-code verification is claimed in this baseline.
**Coverage IDs:** Hearts `H1–H3` (blueprint §3.1), centres `C1–C9` (§3.2, numbered as blueprint), arms `A1–A8` (§3.3), mechanisms `M1–M12` (§4.1–§4.12). Associated gaps live in `gaps_uncertainties.md` as `ORG-G##`; decisions live in `decision_backlog.md` as `ORG-D##`.

## 1. Summary table

| ID | Responsibility | Maturity/status | Primary evidence pointer | Label |
|---|---|---|---|---|
| H1 | Cognition Heart | existing / partial | `system_devpt_reports/kernel/README.md`; `codebase/kernel/capability_registry.yaml` | DOCUMENTED |
| H2 | Action Heart | partial | `system_devpt_reports/agent_runtime/README.md`; `system_devpt_reports/economy/README.md` | DOCUMENTED |
| H3 | Survival and Growth Heart | partial | `system_devpt_reports/economy/README.md`; `generated_reports/state_brief.md` §Revenue/§Ops | DOCUMENTED/VERIFIED |
| C1 | Strategic Intelligence | partial / unclear owner | `organism_architecture/organism_blueprint.md` §5.2; `system_devpt_reports/sim_twn/PLAN_STATE.md`; `system_devpt_reports/sim_twn/MISSION_MAP.md` | DOCUMENTED |
| C2 | Perception | partial / disconnected feeds | `system_devpt_reports/kernel/README.md` §3.4; `system_devpt_reports/digital_twins/README.md` §2; `generated_reports/state_brief.md` | DOCUMENTED/VERIFIED |
| C3 | Memory | existing / partial | `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` §2; `scripts/ops/store_registry.json` | DOCUMENTED |
| C4 | Scientific Intelligence | existing / partial | `system_devpt_reports/populaDyn_simu/README.md`; `system_devpt_reports/kernel/README.md` §3.3; `system_devpt_reports/sim_twn/capability_index.md` | DOCUMENTED |
| C5 | Planning | partial / fragmented | `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `system_devpt_reports/economy/README.md` §2.1 | DOCUMENTED |
| C6 | Economic Intelligence | partial | `system_devpt_reports/economy/README.md`; `system_devpt_reports/stock_analyser/README.md`; `generated_reports/state_brief.md` §Revenue | DOCUMENTED/VERIFIED |
| C7 | Engineering Intelligence | existing / partial | `system_devpt_reports/codebase_atlas/README.md`; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` | DOCUMENTED |
| C8 | Operational Intelligence | partial / dormant workers | `system_devpt_reports/agent_runtime/README.md`; `codebase/modules/orchestrator/module.json`; `deploy/pie-orchestrator.service`; `deploy/pie-revenue-runner.timer` | DOCUMENTED |
| C9 | Adaptive Intelligence | partial / dormant detectors | `system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; `system_devpt_reports/sim_twn/rules_registry.md` | DOCUMENTED |
| A1 | Reality Interaction | partial / external boundary unproven | `system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `generated_reports/state_brief.md` §Revenue | DOCUMENTED/VERIFIED |
| A2 | Knowledge Acquisition | partial / existing | `codebase/modules/data_vault/module.json`; `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` | DOCUMENTED |
| A3 | Scientific Experimentation | existing / partial | `system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82 | DOCUMENTED |
| A4 | Creation and Development | existing / partial | `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/agent_tools/README.md` §1; `system_devpt_reports/codebase_atlas/README.md` | DOCUMENTED |
| A5 | Economic Activity | partial / early | `system_devpt_reports/economy/README.md` §1–§2; `system_devpt_reports/fireflow_app/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D2/D5/D10 | DOCUMENTED |
| A6 | Operations | partial / dormant schedulers | `system_devpt_reports/agent_runtime/README.md` §7–§8; `codebase/modules/orchestrator/module.json`; `deploy/` units | DOCUMENTED |
| A7 | Communication | partial | `system_devpt_reports/frontend/README.md`; `system_devpt_reports/agent_core/README.md`; `system_devpt_reports/economy/README.md` §2.2 | DOCUMENTED |
| A8 | Exploration | partial / research-only | `system_devpt_reports/virtual_silicon/README.md`; `system_devpt_reports/stock_analyser/README.md`; `system_devpt_reports/agent_runtime/README.md` §1 | DOCUMENTED |
| M1 | Chromatophores — contextual modes | partial / missing unified mode system | `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/fireflow_app/README.md` §2 | DOCUMENTED |
| M2 | Papillae — structural adaptability | partial | `system_devpt_reports/frontend/README.md` §Extension bar plugins; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/agent_runtime/README.md` §3 | DOCUMENTED |
| M3 | Suckers — fine-grained sensing | existing / partial | `system_devpt_reports/agent_core/README.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; `system_devpt_reports/agent_runtime/README.md` §1 | DOCUMENTED |
| M4 | Ink defence — containment/evidence | partial | `system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/agent_runtime/README.md` | DOCUMENTED |
| M5 | Soft body — modular architecture | partial | `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/doc_parity.md` | DOCUMENTED |
| M6 | Regeneration — repair/replacement | partial / off-machine deferred | `generated_reports/state_brief.md` §Ops; `scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/decisions.json` D1 | VERIFIED/DOCUMENTED |
| M7 | Jet propulsion — emergency response | partial / UNKNOWN runbook | `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/economy/README.md` §2.2; `deploy/` | DOCUMENTED |
| M8 | Homeostasis — self-regulation | partial | `generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/sim_twn/PLAN_STATE.md` H71 | VERIFIED/DOCUMENTED |
| M9 | Immune system — integrity/security | partial / existing guards | `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/economy/README.md` §2.2 (H77); `system_devpt_reports/economy/privacy_data_map.md` | DOCUMENTED/VERIFIED |
| M10 | Metabolism — resource budgets | partial | `system_devpt_reports/agent_runtime/README.md` §5/§8; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/decisions.json` D3 | DOCUMENTED |
| M11 | Evolutionary laboratory | partial | `system_devpt_reports/agent_runtime/README.md` §4–§5; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H83; `system_devpt_reports/sim_twn/decisions.json` D8 | DOCUMENTED |
| M12 | Ecological intelligence | partial / data-thin | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/sim_twn/MISSION_MAP.md` Moonshot Matrix; `generated_reports/state_brief.md` §Index | DOCUMENTED/VERIFIED |

Coverage count: **32/32 responsibilities mapped** (3 hearts + 9 centres + 8 arms + 12 mechanisms). No responsibility is mapped as fully complete; statuses are maturity assessments of documented/measured evidence, not activation authorization.

## 2. Per-responsibility detail

### 2.1 Three hearts

- **H1 Cognition Heart (existing / partial)** — Kernel documents schema/ontology, units, memory, retrieval, signals, events, patterns, hypotheses, validity and lineage (`system_devpt_reports/kernel/README.md` §1; DOCUMENTED). Debate/ArguGod adds belief tracking and contradiction support (`system_devpt_reports/debate_argu/README.md` §1, §4; DOCUMENTED). `generated_reports/state_brief.md` measures 77 registry capabilities across ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED and kernel DB integrity ok (`generated_reports/state_brief.md`; VERIFIED). Gap: many ontology/retriever components dormant; exact stable interfaces not independently audited (`codebase/kernel/capability_registry.yaml`; DOCUMENTED) — see `ORG-G02`, `ORG-G15`.
- **H2 Action Heart (partial)** — Agent runtime exposes tool families, workflows, autonomy gates and human approvals (`system_devpt_reports/agent_runtime/README.md` §3–§5; DOCUMENTED); economy turns cognition into offers/drafts and FireFlow-facing proposals (`system_devpt_reports/economy/README.md` §2; DOCUMENTED); orchestrator provides a SQLite job queue/worker (`codebase/modules/orchestrator/module.json`; DOCUMENTED). Gap: FireFlow connection is not live in measured state (`generated_reports/state_brief.md`: `fireflow_connected: false`, outreach sink; VERIFIED); worker/systemd units ship disabled, so execution is largely human-triggered — see `ORG-G16`, `ORG-G17`.
- **H3 Survival and Growth Heart (partial)** — Economy has capital books, approval inbox, funnel metrics, integrity chain and privacy mechanics (`system_devpt_reports/economy/README.md` §2; `system_devpt_reports/economy/privacy_data_map.md`; DOCUMENTED). State brief measures revenue 0, approvals 0, prospects 20, sink outreach mode (`generated_reports/state_brief.md` §Revenue; VERIFIED). Durability/health signals exist but backup sets are stale and off-machine copy is UNSATISFIED pending D1 (`generated_reports/state_brief.md` §Ops; VERIFIED; `system_devpt_reports/sim_twn/decisions.json` D1). Gap: no demonstrated paying customer / live execution loop; resource control is partially implemented — see `ORG-G09`, `ORG-G10`, `ORG-G12`, `ORG-D09`, `ORG-D12`.

### 2.2 Nine cognitive centres

- **C1 Strategic Intelligence (partial / unclear owner)** — Mission hierarchy and governance appear across `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/decisions.json`, approval inbox and blueprint coordination principles; no single component is documented as authoritative system-wide strategic coordinator (`organism_architecture/organism_blueprint.md` §3.2.1, §5.2; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED). Cross-check: `gaps_uncertainties.md` `ORG-G01`.
- **C2 Perception (partial / disconnected feeds)** — Kernel observation/event/signal/pattern pipeline is documented with several ACTIVE and PARTIALLY_ACTIVE capabilities (`system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; DOCUMENTED). Data-vault ingest, twin adapters (shaped/static, no network in documented adapters) and FireFlow sensor design exist (`codebase/modules/data_vault/module.json`; `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/fireflow_app/README.md` §1; DOCUMENTED). Gap: live external ingestion is uneven, several ontology types dormant, FireFlow unconnected in measured state (`generated_reports/state_brief.md`; VERIFIED) — `ORG-G03`, `ORG-G07`, `ORG-G17`.
- **C3 Memory (existing / partial)** — Kernel documents semantic/episodic/working memory, retrieval, hypotheses, simulation versions and topic store ownership (`system_devpt_reports/kernel/README.md` §3.1; DOCUMENTED). Agent runtime stores sessions/messages/audit and tool stats in separate stores (`system_devpt_reports/agent_core/README.md`; `scripts/ops/store_registry.json`; DOCUMENTED). Debate belief files and mindmap paths are documented separately (`system_devpt_reports/debate_argu/README.md` §2). Gap: multiple memory-like stores exist with distinct ownership; shared contract and dedup boundaries need confirmation — `ORG-G24`, `ORG-G02`.
- **C4 Scientific Intelligence (existing / partial)** — Kernel hypothesis engine and contradiction gate are documented as ACTIVE capabilities; pattern detection exists; simulation (`popula_dyn`) has policy/scenario/falsification/calibration stack; model_discovery provides backcast/causal guard/codegen; digital twins calibrate/validate with provenance (`system_devpt_reports/kernel/README.md` §3.3; `system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/digital_twins/README.md`; DOCUMENTED). Gap: held-out model gates have documented failures and mechanism freeze D8 pending; capability index coverage is partial (`system_devpt_reports/sim_twn/capability_index.md`; `generated_reports/state_brief.md` §Index; VERIFIED/DOCUMENTED) — `ORG-G13`, `ORG-G21`.
- **C5 Planning (partial / fragmented)** — Agent runtime documents workflow graph enforcement, workflow catalogue and autonomy levels (`system_devpt_reports/agent_runtime/README.md` §4–§5; DOCUMENTED); graph_editor authors `data/workflows/*.json`; economy has an economic loop subgraph (`system_devpt_reports/economy/README.md` §2.1; DOCUMENTED). Gap: separation between strategic planning, mission decomposition and runtime scheduling is not documented as a single contract; blueprint explicitly leaves this open (`organism_architecture/organism_blueprint.md` §5.2; DOCUMENTED) — `ORG-G05`.
- **C6 Economic Intelligence (partial)** — Economy documents opportunity scoring, margins, capital books, funnel/revenue/job-search components (`system_devpt_reports/economy/README.md` §1–§2; DOCUMENTED). Stock analyser is a separate venture with its own ledger (`system_devpt_reports/stock_analyser/README.md`; DOCUMENTED). Capability index measures human/economic/energy dimensions partially (`generated_reports/state_brief.md` §Index; VERIFIED). Measured state shows 20 prospects, 0 revenue, FireFlow disconnected (`generated_reports/state_brief.md` §Revenue; VERIFIED). Gaps: accepted decisions D2/D5/D10 constrain outreach and ICP; operating outcomes unproven — `ORG-G04`, `ORG-G12`, `ORG-G16`.
- **C7 Engineering Intelligence (existing / partial)** — Codebase atlas generates AST/code_rag knowledge (`system_devpt_reports/codebase_atlas/README.md`; `codebase/modules/codebase_atlas/module.json`; DOCUMENTED); agent runtime exposes `develop.*` primitives and validation gates; architecture as-built/rules registry and CI guard self-knowledge (`system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/rules_registry.json`; DOCUMENTED/VERIFIED). Gap: self-modification evidence threshold and human gates need explicit cross-reference to organism model — `ORG-G11`.
- **C8 Operational Intelligence (partial / dormant workers)** — Agent loop, workflows, orchestrator queue, systemd units and FireFlow execution design exist (`system_devpt_reports/agent_runtime/README.md`; `codebase/modules/orchestrator/module.json`; `deploy/pie-orchestrator.service`; `system_devpt_reports/fireflow_app/README.md` §1; DOCUMENTED). Gap: orchestrator systemd unit and revenue runner timer ship disabled; no documented unattended economic scheduler (`system_devpt_reports/agent_runtime/README.md` §8; `deploy/`; DOCUMENTED; `generated_reports/state_brief.md` §Ops VERIFIED) — `ORG-G16`, `ORG-D12`.
- **C9 Adaptive Intelligence (partial / dormant detectors)** — Kernel has trend/contradiction/pattern capabilities and durability/doctor checks; rules registry and CI guards detect regressions (`system_devpt_reports/kernel/README.md` §3.4/§3.6; `codebase/kernel/capability_registry.yaml` DORMANT entries; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED). Gap: anomaly detector and several ontology/retriever capabilities are DORMANT; no observed unified adaptive response loop — `ORG-G15`, `ORG-G09`.

### 2.3 Eight capability arms

- **A1 Reality Interaction (partial / external boundary unproven)** — FireFlow is documented as economic execution and sensor layer in an external repo, with PIE↔FF gateway/outbox design and approved contract §1/§3/§4 (`system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/sim_twn/decisions.json` D6; DOCUMENTED). Current measured state says `fireflow_connected: false` and outreach mode `sink` (`generated_reports/state_brief.md` §Revenue; VERIFIED). Twin adapters are shaped/static and no network in documented adapters (`system_devpt_reports/digital_twins/README.md` §3; DOCUMENTED). `ORG-G04`, `ORG-G17`.
- **A2 Knowledge Acquisition (partial / existing)** — Data vault ingest writes country accounts/city series via manifests/checksums (`codebase/modules/data_vault/module.json`; DOCUMENTED); kernel observation/event pipeline and debate topic compiler/registry exist; codebase atlas builds code knowledge (`system_devpt_reports/kernel/README.md` §3.1/§3.4; `system_devpt_reports/debate_argu/README.md` §2; `system_devpt_reports/codebase_atlas/README.md`; DOCUMENTED). Gap: external live connectors are partial/stubbed and ingestion ownership remains distributed-by-domain — `ORG-G07`, `ORG-G03`.
- **A3 Scientific Experimentation (existing / partial)** — `popula_dyn` provides deterministic simulation, policy scenarios, falsification, calibration, epoch engine and twin-driven scenarios; `model_discovery` provides discovery/backtests; digital twins provide calibration/held-history validation (`system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/digital_twins/README.md` §2; DOCUMENTED). Guardrails: frozen mechanisms and pre-registration (D8/D8′, H79) constrain changes; gate failures are documented (`system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `system_devpt_reports/sim_twn/decisions.json` D8; DOCUMENTED). `ORG-G13`, `ORG-G11`.
- **A4 Creation and Development (existing / partial)** — Agent runtime `develop.*` tools, workflow enforcement, validation gates, atlas/rules/scripts self-knowledge and test tiers are documented (`system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/agent_tools/README.md` §1; `system_devpt_reports/codebase_atlas/README.md`; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED). Gap: autonomy levels and human approval scope need alignment with organism governance — `ORG-G08`, `ORG-G11`.
- **A5 Economic Activity (partial / early)** — Economy documents opportunities, templates/offers, prospect evidence, approval gate, capital books, pilot ledger, portal and FireFlow proposals (`system_devpt_reports/economy/README.md` §2; DOCUMENTED). State measured 20 prospects, 0 revenue, 0 approvals, sink outreach (`generated_reports/state_brief.md` §Revenue; VERIFIED). FireFlow owns execution/money system-of-record (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/sim_twn/decisions.json` D6; DOCUMENTED). Accepted human constraints D2 (sink-only), D5 (ICP/SKUs), D10 (manual pilot hosting) remain in force. `ORG-G04`, `ORG-G12`.
- **A6 Operations (partial / dormant schedulers)** — Orchestrator queue/worker, revenue runner/digest, systemd unit definitions, healthcheck and CI local runner exist (`codebase/modules/orchestrator/module.json`; `system_devpt_reports/economy/README.md` §2.2; `deploy/`; DOCUMENTED). Gap: units shipping disabled and no documented unattended economic scheduler (`deploy/pie-orchestrator.service`; `system_devpt_reports/agent_runtime/README.md` §8; DOCUMENTED); measured backup stale warnings (`generated_reports/state_brief.md` §Ops; VERIFIED) — `ORG-G16`, `ORG-D09`.
- **A7 Communication (partial)** — Frontend provides agent workspace, approval inbox, portal, twin/paper views and lazy plugins (`system_devpt_reports/frontend/README.md`; DOCUMENTED); agent loop streams chat/questions; economy digest is local Markdown/JSON; outreach sending is sink-only/blocked on D2 (`system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/decisions.json` D2; DOCUMENTED). Gap: external communication transport intentionally constrained/pending human setup; no unified notification/alerting workflow evidenced (deploy comment references OnFailure=pie-alert.service kept out of unit; DOCUMENTED) — `ORG-G12`, `ORG-G16`.
- **A8 Exploration (partial / research-only)** — `/auto` autonomous research loop, virtual_silicon simulator, stock_analyser separate research loop and blueprint exploration concepts are documented (`system_devpt_reports/agent_runtime/README.md` §1; `system_devpt_reports/virtual_silicon/README.md`; `system_devpt_reports/stock_analyser/README.md`; DOCUMENTED). Gaps: some are standalone ventures with unclear organism linkage; no approved exploratory portfolio process — `ORG-G19`, `ORG-G24`.

### 2.4 Cross-cutting biological mechanisms (12)

- **M1 Chromatophores — contextual operating modes (partial / missing unified mode system)** — Documented operational switches exist: `OUTREACH_MODE` sink/disabled/live (D2), `MONEY_MODE` test/kill/cap in FireFlow docs, tool packs, autonomy levels (`system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED). No unified explicit, observable, reversible organism mode registry (e.g., research/growth/crisis) is documented — `ORG-G08`.
- **M2 Papillae — structural adaptability (partial)** — Plugin manifests + lazy lifecycle, configurable workflows, capability registry and composable jobs/tools support bounded adaptability (`system_devpt_reports/frontend/README.md` §Extension bar plugins; `system_devpt_reports/graph_editor/README.md`; `codebase/kernel/capability_registry.yaml`; `codebase/modules/orchestrator/module.json`; DOCUMENTED). Gap: dynamic agent/capability assembly use cases and safety boundaries are unresolved (`organism_architecture/organism_blueprint.md` §10 Q14; DOCUMENTED) — `ORG-G14`, `ORG-D11`.
- **M3 Suckers — fine-grained sensing/interaction (existing / partial)** — Agent tools provide narrowly scoped probes/search/meta/chain/develop packs with MCP exposure; healthcheck/doctor/CI probes and module tool stats exist (`system_devpt_reports/agent_core/README.md`; `system_devpt_reports/agent_runtime/README.md` §1; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; DOCUMENTED). Gap: tool-pack defaults and dormant reporting need periodic review; some tool categories off by default (`system_devpt_reports/agent_core/README.md`; `generated_reports/state_brief.md`; DOCUMENTED) — `ORG-G15`.
- **M4 Ink defence — containment/evidence (partial)** — Kill switch/money caps, scoped agent identity, audit chain, secret scan, operator-login guard, freeze/containment guards and CI evidence exist (`system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/sim_twn/rules_registry.json`; DOCUMENTED). Gap: unified suspend/revoke/recovery procedure for PIE workflows is not documented as one tested runbook — `ORG-G10`.
- **M5 Soft body — flexible modular architecture (partial)** — Architecture as-built records 603 AST nodes, 699 import edges, 3 SCCs with drift classes and ratchet; Import Linter contracts and non-import dependency checks exist; doc parity gate exists (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/doc_parity.md`; `generated_reports/state_brief.md` §Docs; DOCUMENTED/VERIFIED). Gap: one SCC (`stock_analyser.backtest.validation`) classified `needs-inversion`; doc parity contract is still drafted/pilot-scoped while measured gate covers 16 cards (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/doc_parity.md`; VERIFIED/DOCUMENTED) — `ORG-G18`.
- **M6 Regeneration — controlled repair/replacement (partial / off-machine deferred)** — Backup tooling, store registry coverage guard, online SQLite backups, restore drills, versioned config/freeze manifests and degradation signals are documented/measured (`scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/rules_registry.md` DUR-01/SIG-01; `generated_reports/state_brief.md` §Ops; DOCUMENTED/VERIFIED). Measured state: backup stale (52.5 h), OFF_MACHINE UNSATISFIED pending D1 deferred (`generated_reports/state_brief.md` §Ops; `system_devpt_reports/sim_twn/decisions.json` D1; VERIFIED/DOCUMENTED). No self-repair authority is granted. `ORG-G10`, `ORG-D09`.
- **M7 Jet propulsion — emergency response (partial / UNKNOWN runbook)** — FireFlow documents kill switch/money caps and human approval gates; economy documents dry-run/approval/outbox/sink containment; state brief shows sink mode (`system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/economy/README.md` §2.2; `generated_reports/state_brief.md` §Revenue; DOCUMENTED/VERIFIED). Gap: PIE-wide predefined tested emergency/degraded-mode runbook is not evidenced — mark UNKNOWN for unified behavior; `ORG-G08`, `ORG-G10`.
- **M8 Homeostasis — operational self-regulation (partial)** — State brief measures revenue/kernel/ops/security/docs/tests; doctor warnings; CI local run and safeguards exist (`generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/sim_twn/PLAN_STATE.md` H46/H71; VERIFIED/DOCUMENTED). Gaps: measurement exists, but explicit thresholds/responses for all candidate variables and baseline-before-target policy are not yet unified; documented doctor warnings include backup stale/OFF_MACHINE/log >200 (`generated_reports/state_brief.md` §Kernel/§Ops; VERIFIED) — `ORG-G09`, `ORG-D08`.
- **M9 Immune system — integrity/security (partial / existing guards)** — Secret scan, path check, dependency remediation tracked, accepted-risk guard, operator login guard, audit chain, freeze guard, provenance/contradiction gates and privacy retention/DSAR mechanics exist (`system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md` §Security; `system_devpt_reports/economy/README.md` §2.2 H77; `system_devpt_reports/economy/privacy_data_map.md`; DOCUMENTED/VERIFIED). Gap: anomaly detection DORMANT; retained external FireFlow risk register and human decisions (D1/D2) remain open; retention periods are placeholders pending counsel (`generated_reports/state_brief.md` §Docs privacy; `system_devpt_reports/economy/privacy_data_map.md`; VERIFIED/DOCUMENTED) — `ORG-G10`, `ORG-G20`.
- **M10 Metabolism — resource budgets (partial)** — Agent runtime documents per-task LLM token/₹ budgets and cost logging; orchestrator records wall/CPU accounting; practice/journal/gates save compute; decisions D3 sets runner cap (`system_devpt_reports/agent_runtime/README.md` §5/§8; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/decisions.json` D3; DOCUMENTED). Gap: resource classes are not unified into mission/task budget allocation with priorities/opportunity cost; human attention/data-acquisition budgets undocumented — `ORG-G09`, `ORG-D08`.
- **M11 Evolutionary laboratory — controlled experimentation (partial)** — Workflow/autonomy gate, isolated scratch tests, pre-registration/hashed protocol, D8′ mechanism discipline and ADR process are documented (`system_devpt_reports/agent_runtime/README.md` §4–§5; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H83; `system_devpt_reports/sim_twn/decisions.json` D8; DOCUMENTED). Gap: one stop-rule strike remains, D8 pending, and promotion evidence thresholds for architectural experiments are open — `ORG-G11`, `ORG-G13`.
- **M12 Ecological intelligence — environmental understanding (partial / data-thin)** — Digital twins model Kanpur/Delhi with provenance/truth tiers/coverage; economy company twin schema; capability index measures country-scale pillars; stock analyser covers markets; industrial graph lite exists (`system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/economy/README.md` §2.1; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/capability_index.md`; DOCUMENTED). Measured limits: city series missing fields, capability index only 3/9 pillars computable in scale mode, space blind (`generated_reports/state_brief.md` §Index; VERIFIED; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED). Gap: ambition must remain tied to concrete decision use; unresolved first demonstration — `ORG-G21`, `ORG-G13`.

## 3. Reconciliation notes
- Reused `system_devpt_reports/sim_twn/MISSION_MAP.md` capability IDs/statuses conceptually where they map to centre/arm functions; this map does not copy its tables. Detailed gaps/ownership handled in sibling registers.
- Current `generated_reports/state_brief.md` and `system_devpt_reports/sim_twn/PLAN_STATE.md` show H86 complete; coordination snapshot `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` still describes H85 complete/H86 proposed (`ORG-G18`).
- `system_devpt_reports/00_README_master.md` contains older counts/ownership statements (e.g., market.db owner wording) that conflict with later canonical `system_devpt_reports/sim_twn/integration/CONTRACT.md`/economy docs; recorded as stale/conflict in `gaps_uncertainties.md` (`ORG-G04`, `ORG-G18`), not silently edited.
<!-- END organism_architecture/architecture_map.md -->

### `organism_architecture/ownership_interfaces.md`

- group: Organism blueprint and map
- bytes: 22555
- lines: 105 of 105
- modified: 2026-12-15T14:10:34+00:00 (fresh, 14.99h old)
- sha256: `4c3fb7f9ee421b4f8f8b72a26425761722f8bf239d2e7054c72c39b4132d4e81`

<!-- BEGIN organism_architecture/ownership_interfaces.md -->
# Ownership and Interfaces Register — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Documentation-only ownership/interface reconciliation. No contracts are invented or modified as facts; existing docs/descriptors remain authoritative evidence.
**Inputs baseline:** `codebase/modules/*/module.json` + `codebase/modules/simulators/popula_dyn/module.json`, module READMEs under `system_devpt_reports/`, `system_devpt_reports/00_README_master.md`, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `system_devpt_reports/sim_twn/integration/CONTRACT.md`, `system_devpt_reports/sim_twn/rules_registry.json`, `scripts/ops/store_registry.json`, `generated_reports/state_brief.md` (2026-12-15T12:52:38+00:00, commit `c088690`), `system_devpt_reports/doc_parity.md`, `system_devpt_reports/sim_twn/decisions.json`.
**Evidence labels:** `DOCUMENTED` (cited doc/descriptor), `VERIFIED` (cited generated measurement/CI artefact), `INFERRED` (reconciliation synthesis), `PROPOSED`, `UNKNOWN`, `CONFLICT`. No independent source-code audit is claimed. Cross-refs: architecture map IDs `H#/C#/A#/M#`; gaps `ORG-G##`; decisions `ORG-D##`.

## 1. Module/domain ownership register

### 1.1 Module descriptors (`codebase/modules/**/module.json`)

| Module (`docs` pointer) | Class | Descriptor owner | Canonical data/state ownership (descriptor + store evidence) | Documented logical responsibility (purpose excerpt) |
|---|---|---|---|---|
| `argu_god` (`system_devpt_reports/debate_argu/README.md`) | CORE | `kernel` | `kernel.db`; `topic_store` single writer/reader of topic data, derived `data/topics/*/graph.json`; belief/mindmap files documented separately (`system_devpt_reports/debate_argu/README.md` §2) | Debate/belief graph, stances, contradiction discipline; topic writer |
| `astro_chart` (`codebase/modules/astro_chart/subsections.json`) | SUPPORT-TOOL | `UNK` | none declared (`stores: []`) | Standalone astrology chart tooling/UI |
| `codebase_atlas` (`system_devpt_reports/codebase_atlas/README.md`) | SUPPORT-TOOL | `sim_twn` | `atlas_output/code_rag.db` (derived; store registry owner `codebase_atlas`) | AST levels + code_rag index generator |
| `common` (`codebase/modules/common/README.md`) | CORE | `population` | none; shared stdlib types/provenance/run bookkeeping | Shared provenance contract/run registry/adapters for TWN/SIM/SMDE |
| `content_planner` (`codebase/modules/content_planner/store.py`) | SEPARATE-VENTURE | `UNK` | `data/planner.db` (store registry owner `planner`; no kernel link per descriptor) | Standalone planner server :8765 |
| `data_vault` (`codebase/modules/data_vault/store.py`) | CORE | `data_vault` | `data/country_accounts.db`, `data/vault/`; contract also names data_vault system-of-record for city statistics/series/raw bytes (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1) | Source ingestion framework, manifests/sha256, VaultStore; writes country accounts and city series |
| `digital_twins` (`system_devpt_reports/digital_twins/README.md`) | CORE | `sim_twn` | Descriptor lists `kernel.db`; twin artifacts/series under `data/twins/...` per README/store coverage (see §3 `ORG-G19`) | City/state twins: objects, sync, claim tiers, calibration, policy experiments |
| `economy` (`system_devpt_reports/economy/README.md`) | CORE | `economy` | `data/economy.db`; PIE economic scores/funnels/reports and object model (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1); FireFlow owns transactions/money ledger system-of-record | PIE-side economic layer: scoring, capital books, approvals, pilot/revenue, job agent |
| `graph_editor` (`codebase/frontend/plugins/graph_editor.json`) | SUPPORT-TOOL | `sim_twn` | Descriptor `stores: []`; README states `data/workflows/*.json` + `*.md` are persistence path (no SQLite) | Workflow graph authoring/browsing UI |
| `graph_rag` (`system_devpt_reports/kernel_graph/README.md`) | SUPPORT-TOOL | `kernel` | `data/kernel.db (read-only)` | Read-only kernel knowledge-graph API/UI |
| `model_discovery` (`codebase/modules/model_discovery/README.md`) | SUPPORT-TOOL | `population` | none declared (`stores: []`) | SIM discovery tooling: backcast, causal guard, codegen |
| `orchestrator` (`codebase/modules/orchestrator/jobs.py`) | CORE | `ops` | `data/orchestrator.db` (authoritative; owner `orchestrator (H59)`) | Durable SQLite job queue + worker; systemd unit ships disabled |
| `recipie_maker` (`codebase/modules/recipie_maker/recipie_maker.md`) | SEPARATE-VENTURE | `UNK` | none declared (`stores: []`) | Recipe-maker web app |
| `simulators` (`codebase/modules/simulators/popula_dyn/module.json`) | SUPPORT-TOOL | `population` | `data/country_accounts.db` listed; container directory, not itself runnable (umbrella descriptor) | Container for native simulators (`popula_dyn`) |
| `simulators/popula_dyn` (mission fields from overlay; descriptor file freeze-manifested) | CORE (overlay) | Not supplied by native-sim descriptor; `system_devpt_reports/sim_twn/MISSION_MAP.md` notes overlay supplies mission fields (class/level/pillars/serves_as) and lists file-level grandfather gaps incl. missing owner/docs etc. | Run artifacts under `data/units/simulations/{sim}/{run}/`; legacy fallback; simulation runs/results per `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 | General civilization simulator, policy/scenario/calibration/epoch stack |
| `stock_analyser` (`system_devpt_reports/stock_analyser/README.md`) | SEPARATE-VENTURE | `stock_analyser` | `data/market.db` (own ledger; never kernel.db); raw copy `data/bhav_copy.db`; findings mirrored to kernel `sim_stock` | Standalone stock research analyser and paper league |
| `virtual_silicon` (`codebase/modules/virtual_silicon/tests`) | SEPARATE-VENTURE | `UNK` | none declared (`stores: []`) | Virtual-silicon compute simulator (vse scheduler/resources) |

`system_devpt_reports/sim_twn/MISSION_MAP.md` reports 17/17 module dirs with descriptors, 77 capabilities and explicit grandfather gaps (e.g., file-level `popula_dyn` descriptor grandfather gaps include missing owner/docs; missing stores/tests for some SUPPORT-TOOL/SEPARATE-VENTURE rows; units undeclared across descriptors) (`system_devpt_reports/sim_twn/MISSION_MAP.md`; VERIFIED/generated). These are documented gaps, not silent ownership claims; see `gaps_uncertainties.md` `ORG-G19`.

### 1.2 Architectural domains without module descriptors (documented domains, not new modules)

| Domain (docs pointer) | Documented role | Ownership/state evidence | Status in reconciliation |
|---|---|---|---|
| Kernel (`system_devpt_reports/kernel/README.md`) | Cognitive substrate: ontology, units, memory, retrieval, signals, events, patterns, hypotheses, validity, lineage | Canonical `data/kernel.db`; topic data single writer via `codebase/modules/argu_god/engine/topic_store.py`; raw episodic JSON immutable; capability registry `codebase/kernel/capability_registry.yaml` | DOCUMENTED; no `codebase/kernel/module.json` (`ORG-G19`) |
| Agent runtime / agent_core (`system_devpt_reports/agent_runtime/README.md`, `system_devpt_reports/agent_core/README.md`) | Agent loop, tools, workflows, approvals, MCP, sessions, audit, cost | Logs in `data/logs/agent_audit.db`, `data/logs/agent_sessions.db`, `data/logs/llm_cost.db` (store registry owner `agent_core/logs`); kernel for tool stats/session facts; server `codebase/server.py` | DOCUMENTED; docs/code directory naming differs (`agent_runtime` docs vs `agent_core` code) (`ORG-G19`) |
| Development loop (`codebase/development/`, kernel README §3.5) | Contracts, workflow engine, autonomy validation gate, module registry, eval harness | Uses agent runtime/kernel; no separate module descriptor | DOCUMENTED; ownership handled under runtime/kernel, no dedicated module.json |
| Agent tools shelf (`system_devpt_reports/agent_tools/README.md`) | One-off tooling/atlas utilities, reporting-only detectors | "not a runtime dependency"; no `agent_core` imports; atlas uses `atlas_output/code_rag.db` only | DOCUMENTED; no module.json |
| Scripts/dev+ops (`scripts/dev`, `scripts/ops`, deploy maps) | Rules/state/gates, guards, CI local, backup/restore, healthcheck, orchestrator CLI | Store registry declares `data/*.db` owners; `scripts` has no module.json | DOCUMENTED; shared operational service, not a domain module |
| Frontend (`system_devpt_reports/frontend/README.md`) | Read-only viewer/workspace, plugin host, approvals/portal/twin/paper pages | Served by `agent_core/server`; plugin manifests under `codebase/frontend/plugins/`; module UIs own their own processes/data | DOCUMENTED; shared UI host boundary |
| FireFlow (`system_devpt_reports/fireflow_app/README.md`; external `$FIREFLOW_ROOT`) | External economic execution + sensor layer; system-of-record for money/tasks/CRM state per `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 | External repo DB `external:fireflow/backend/database/reddit_clone.db` (store registry owner `fireflow_app (external)`) | DOCUMENTED external boundary; no PIE code ownership; live connection false (`generated_reports/state_brief.md`; VERIFIED) |

### 1.3 Shared responsibilities/services vs modules vs future research concepts

- **Shared services/responsibilities (existing, cross-module):** kernel substrate (`kernel.db`, schemas, bus, retrieval), `common` provenance/run_store, `data_vault` ingestion/anchors, scripts/ops guards (CI, backup, store coverage, healthcheck), frontend shell/plugin host, agent runtime tool/approval gateway. These are documented as shared responsibilities, not free-standing organism centres (`system_devpt_reports/kernel/README.md` §1; `codebase/modules/common/README.md`; `system_devpt_reports/agent_runtime/README.md`; DOCUMENTED).
- **Logical responsibilities (not required to be modules):** blueprint's 3 hearts/9 centres/8 arms and 12 mechanisms (`organism_architecture/organism_blueprint.md` §3–§4, §5.3–§5.4; PROPOSED conceptual model). A centre may map across existing components; ownership is currently distributed (see `architecture_map.md`).
- **Future research concepts (not modules, no authorization):** dynamic capability/agent assembly, unified operating-mode system, evolutionary laboratory pipeline, homeostasis regulator, mission-level metabolism allocator, broad ecological models. Recorded as PROPOSED blueprint concepts; any implementation needs approved handout, gap and alternatives (`organism_architecture/evolution_roadmap.md` §9–§10; `system_devpt_reports/sim_twn/decisions.json`; DOCUMENTED/PROPOSED).

## 2. Canonical data/state ownership (systems of record)

From approved `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 (D6 approved; DOCUMENTED):

| Data class | System of record | Clarifications / cross-links |
|---|---|---|
| Transactions, payments, escrow, identities, units, task/contract state | FireFlow (external) | Economy may only propose; FireFlow ledger is money system-of-record; PIE `economy.integrity_chain` chains `approvals`/`pilot_events` locally (`system_devpt_reports/economy/README.md` §2.2) |
| City statistics, series, raw source bytes, truth tiers | `data_vault` | Twin/city artifacts consume it; store registry `data/country_accounts.db` owner wording says `economy/world-accounts` (`scripts/ops/store_registry.json`) — mismatch flagged `ORG-G04`/`ORG-G24` |
| Shared envelopes (events, signals, hypotheses, simulation version) | kernel schemas | Kernel schema imports by any module read/write unchanged |
| Simulation configs/runs/outputs/generated models | SIM / SMDE (`data/`, `data/runs`, `data/discovery`) | Never evidence; scenario tier only (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §2) |
| Economic scores, funnels, revenue reports, economy object model/`fiscal_runs`/`ff_inbox` | economy (`data/economy.db`) | `data/market.db` belongs to `stock_analyser` and is never opened by economy/FF code (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1) |
| Cognition knowledge/history/memory/hypotheses | kernel (`data/kernel.db`) | Topic canonical store via `codebase/modules/argu_god/engine/topic_store.py`; `data/topics/*/graph.json` derived (`system_devpt_reports/kernel/README.md` §3.1) |
| Markets/paper ledger | `stock_analyser` (`data/market.db`) | Separate venture; findings mirrored to kernel `sim_stock` (`module.json`; `system_devpt_reports/stock_analyser/README.md`) |
| Workflow graph documents | `data/workflows/*.json` + `*.md` | Authored by graph_editor, consumed by agent runtime (`system_devpt_reports/graph_editor/README.md`; `system_devpt_reports/agent_runtime/README.md` §4) |
| Audit/session/cost logs | `data/logs/{agent_audit,agent_sessions,llm_cost}.db` | Store registry owner `agent_core/logs`; not kernel cognition store |
| Service/job state | `data/orchestrator.db` | Owner orchestrator; worker disabled (`module.json`; `deploy/pie-orchestrator.service`) |
| Contact-identifying pilot data/config | Economy stores + `data/privacy_retention.json`; external FF notes separately | Generated map `system_devpt_reports/economy/privacy_data_map.md` lists 14 stores/tables incl backups/external FF; external FF NOT erasable by PIE tool; retention periods placeholders pending counsel (`ORG-G20`) |

## 3. Duplicates, overlapping responsibilities and unclear ownership

| ID | Finding | Evidence pointer + label | Disposition / gap ref |
|---|---|---|---|
| O-01 | **Memory/knowledge surfaces span multiple stores:** kernel semantic/episodic/working memory, debate belief/mindmap JSON, agent session/audit/cost logs, tool stats/session facts in kernel, stock `market.db`. Boundaries are documented, but no single shared "organism memory ownership" map existed. | `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` §2; `scripts/ops/store_registry.json`; `system_devpt_reports/agent_core/README.md`; DOCUMENTED | Keep per-store owners; confirm shared memory contract — `ORG-D10`, `ORG-G24` |
| O-02 | **Contradiction/belief logic spans kernel and ArguGod:** kernel generalized contradiction detector + patterns; ArguGod belief tracking/edge check + sub-agent signal bridge. Docs say ArguGod contradiction now runs through kernel detector, but ownership of belief vs pattern semantics spans two domains. | `system_devpt_reports/debate_argu/README.md` §2/§4; `system_devpt_reports/kernel/README.md` §3.3/§3.5; DOCUMENTED | Document responsibility boundary (no new module) — `ORG-D10`, `ORG-G24` |
| O-03 | **Store registry owner wording conflicts for `country_accounts.db`/twin artifacts:** registry owner `economy/world-accounts` vs `data_vault` descriptor/contract writer; `digital_twins` descriptor lists `kernel.db` while README describes twin JSON/series artifacts; `graph_editor` descriptor stores empty while README states `data/workflows/*.json`. | `scripts/ops/store_registry.json`; `codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `codebase/modules/digital_twins/module.json`; `system_devpt_reports/graph_editor/README.md`; DOCUMENTED | Reconcile descriptors/registry via normal docs/descriptor process — `ORG-G19`, `ORG-D16` |
| O-04 | **Calibration/validation spans twins, popula_dyn, model_discovery and scripts:** `codebase/modules/digital_twins/calibration_engine.py`, `codebase/modules/simulators/popula_dyn/core/calibration.py`, `model_discovery` validation/backcast, `scripts/sim/twins/calibrate_urban.py`. Collaboration documented, but logical owner for each artifact/contract is distributed. | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/populaDyn_simu/README.md` §3.2–§3.4; `codebase/modules/model_discovery/module.json`; DOCUMENTED | Keep documented interfaces; clarify ownership only if conflict emerges — `ORG-G24` |
| O-05 | **Planning/workflow responsibility split:** agent runtime enforces workflows, graph_editor writes workflow JSON, economy owns `economic_loop` subgraph, orchestrator runs jobs. All documented; strategic vs operational planning boundary remains open. | `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md` §1; `system_devpt_reports/economy/README.md` §2.1; `codebase/modules/orchestrator/module.json`; DOCUMENTED | Resolve strategic/operational planning split — `ORG-D04`, `ORG-G05` |
| O-06 | **Execution/operations boundary:** PIE orchestrator queue (jobs, worker disabled) vs FireFlow economic execution vs economy revenue runner. CONTRACT assigns real-world transactions to FF; unattended scheduler not documented. | `codebase/modules/orchestrator/module.json`; `system_devpt_reports/fireflow_app/README.md` §1/§5; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/agent_runtime/README.md` §8; DOCUMENTED | Define boundary in integration design — `ORG-D12`, `ORG-G04` |
| O-07 | **Module ownership UNK / no descriptor:** `astro_chart`, `content_planner`, `recipie_maker`, `virtual_silicon` have `owner: UNK`; `kernel`, `agent_core`, `development`, `agent_tools`, `frontend`, `scripts` have docs but no module.json; `popula_dyn` overlay lacks owner per `system_devpt_reports/sim_twn/MISSION_MAP.md`. | matching `module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED | Flag for human disposition (standalone tools vs organism scope) — `ORG-G19`, `ORG-D14` |
| O-08 | **Frontend plugin UIs are distributed:** core workspace + plugin manifests (planner, graph_editor, codebase_atlas, kernel_graph) served by main app or separate module processes. Ownership is per module/plugin manifest; no duplicate store. | `system_devpt_reports/frontend/README.md`; plugin manifests; `scripts/ops/store_registry.json`; DOCUMENTED | No action beyond plugin boundary note |
| O-09 | **External privacy boundary:** `system_devpt_reports/economy/privacy_data_map.md` explicitly says FireFlow external store is NOT erasable by PIE privacy tool; manual FF DSAR procedure required; retention classes all placeholders pending counsel. | `system_devpt_reports/economy/privacy_data_map.md`; `generated_reports/state_brief.md` §Docs privacy; DOCUMENTED/VERIFIED | Human/counsel decision — `ORG-G20`; do not claim full coverage |

## 4. Interfaces and dependency/integration boundaries

### 4.1 Documented public surfaces (existing; not new contracts)
- **Kernel:** memory/retrieval/signal/event APIs and CLI (`scripts/kernel/topic_ops.py`), topic store single writer, read-only graph API (`system_devpt_reports/kernel/README.md` §2/§3; `system_devpt_reports/kernel_graph/README.md`; DOCUMENTED).
- **Agent runtime:** shared loop `run_agent_turn()`, tool categories/MCP exposure, workflows/autonomy gate, approval inbox (`system_devpt_reports/agent_runtime/README.md` §1–§5; `system_devpt_reports/agent_core/README.md`; DOCUMENTED).
- **Data vault:** ingest API/store/manifests/checksums and anchor guards (`codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; DOCUMENTED).
- **Digital twins/popula_dyn:** twin models/calibration APIs, kernel connector/sim runs, policy registry (`system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/populaDyn_simu/README.md` §2–§3; DOCUMENTED).
- **Economy:** deterministic CLI/runner, 12 `economic_*` tools, approval inbox, FireFlow proposal envelope/gateway and outbox→poller→inbox (`system_devpt_reports/economy/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §3; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; DOCUMENTED).
- **Orchestrator:** CLI submit/list/status/logs/cancel/resume/purge/explain/worker over `orchestrator.db` (`codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H59; DOCUMENTED).
- **Frontend:** read-only API routes for twin calibration/findings; plugin routes; approvals/portal pages (`system_devpt_reports/frontend/README.md`; DOCUMENTED).
- **FireFlow (external):** documented gateway/outbox/events/ledger contracts in PIE docs only; repo external and source not audited here (`system_devpt_reports/fireflow_app/README.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; DOCUMENTED; `generated_reports/state_brief.md` fireflow_connected false VERIFIED).

### 4.2 Dependency/routing evidence from canonical generated artifacts
- `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` reports 603 AST nodes, 699 import edges, fan-out (`kernel` 151, `modules` 492, `agent_core` 56), 3 SCCs: kernel substrate cluster (8, legitimate-exception), `stock_analyser.backtest.validation` (5, `needs-inversion`), `stock_analyser.connector` (3, legitimate-exception) (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; VERIFIED/generated). It does not enumerate every per-module edge in this summary; ratchet is in `system_devpt_reports/sim_twn/rules_registry.json`.
- Import contracts: data_vault/model_discovery/SIM ext must not import economy ledger, stock store, or agent_core; kernel substrate must not import economy or stock_analyser (`.importlinter` as cited in `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED).
- Non-import boundaries tracked: PIE→FF HTTP path-whitelisted gateway; SQL SIM→FF DB forbidden; subprocess PIE CLIs; kernel topic_store single writer; shared SQLite stores; orchestrator job subprocesses (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED).
- Integration hard flows (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; D6 approved): vault→SIM read; SIM→reports claim tier; SIM→economy proposal only; economy→FF ledger via FF only; FF receipts→inbox; forbidden SIM→FF/ledger/evidence/anchor and secret paths. Current live loop efficiency remains bounded by measured `fireflow_connected: false` and sink outreach (`generated_reports/state_brief.md`; VERIFIED).

### 4.3 Ownership/interface gaps to carry forward
- Verify/repair stale store-registry vs descriptor ownership wording and master-doc statements (`ORG-G24`, `ORG-G19`, `ORG-G18`).
- Define ownership of shared strategic coordination, ingestion, and memory/contradiction boundaries without creating duplicate stores or competing cores (`ORG-D01`–`ORG-D05`, `ORG-D10`).
- Any future module/service proposal must pass the alternatives assessment and minimum-evidence rule in `decision_backlog.md`; no new module is proposed as fact here.
<!-- END organism_architecture/ownership_interfaces.md -->

## Gaps, decisions and roadmap

### `organism_architecture/gaps_uncertainties.md`

- group: Gaps, decisions and roadmap
- bytes: 28472
- lines: 88 of 88
- modified: 2026-12-15T14:12:30+00:00 (fresh, 14.95h old)
- sha256: `81a45f3338517d00903882cdfcc7b6525ce422bd6c3cf91a251b1275b08eb347`

<!-- BEGIN organism_architecture/gaps_uncertainties.md -->
# Gaps and Uncertainties Register — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Additive register of dormant/incomplete/missing/disconnected capabilities, conflicting/outdated statements, unclear ownership, and unresolved blueprint/roadmap questions. Does not activate or authorize anything.
**Inputs baseline:** `organism_architecture/organism_blueprint.md` §10, `organism_architecture/evolution_roadmap.md` §16, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `system_devpt_reports/sim_twn/rules_registry.json` + `system_devpt_reports/sim_twn/rules_registry.md`, `system_devpt_reports/sim_twn/decisions.json`, `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`, `system_devpt_reports/doc_parity.md`, module docs/descriptors, `generated_reports/state_brief.md` (2026-12-15T12:52:38+00:00, commit `c088690`), `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`.
**Evidence labels:** `DOCUMENTED`, `VERIFIED` (generated measurement/CI artefact only), `INFERRED`, `PROPOSED`, `UNKNOWN`, `CONFLICT`. Cross-refs: map IDs `H#/C#/A#/M#`; ownership findings `O-##`; decisions `ORG-D##`.
**Gap ID index:** G01 strategic coordination · G02 kernel interfaces · G03 event chain · G04 boundary conflicts · G05 planning split · G06 shared-vs-domain · G07 ingestion model · G08 operating modes · G09 homeostasis · G10 security/backup/recovery · G11 autonomy/self-architecture evidence · G12 economic controls · G13 scientific demonstration · G14 dynamic assembly · G15 dormant capabilities · G16 incomplete/spec-only · G17 disconnected feeds · G18 stale/conflicting docs · G19 unclear module ownership · G20 privacy/retention · G21 ecological/scientific data limits · G22 shared comms/event design · G23 mission trade-off governance · G24 overlap ownership.

## 1. Dormant capabilities (separate from incomplete/missing; no activation proposed)

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G15 | Kernel capability registry has documented DORMANT capabilities with no/limited external consumers (e.g., context builder, confidence engine, several ontology types, hierarchy retriever, anomaly detector, signal validator, logger/paths/timestamps; `system_devpt_reports/sim_twn/MISSION_MAP.md` lists 19 DORMANT with no consumer and owner groups with no ACTIVE capability). Some dormant items already have human decisions (DEPRECATE two; ACTIVATE deferred until consumer). | `codebase/kernel/capability_registry.yaml`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/decisions.json` (`DORMANT` decision); `generated_reports/state_brief.md` §Kernel registry_counts; DOCUMENTED/VERIFIED | Capability inventory overstates present organism function; activation could add cost without use; dormant branches may rot. | Monitor; do nothing by default; any activation requires explicit approved handout and consumer. | Named concrete consumer/use case, interface contract, owner, tests, security review, approved decision (respecting existing DORMANT decision — do not silently reverse). |

## 2. Incomplete, missing and disconnected capabilities

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G02 | Kernel stable/actively consumed interface set is not established as one contract; 77 capabilities span ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED and external consumers are documented by owner group rather than a verified per-interface usage contract. | `system_devpt_reports/kernel/README.md` §3; `codebase/kernel/capability_registry.yaml`; `generated_reports/state_brief.md` §Kernel; DOCUMENTED/VERIFIED | Hard to integrate new centres safely; risk of relying on dormant/duplicate kernel paths. | Resolve (documentation/interface inventory first; no new module). | Per-interface consumer/usage evidence from generated/CI sources or approved coding-agent audit, contract owner, stability/version note, gap alternatives. |
| ORG-G03 | Event→signal→pattern→memory→retrieval chain is only partly wired: bus/signal/event components exist but several ontology/retriever/validator components are DORMANT and kernel bus is described as thin/revived. | `system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; DOCUMENTED | Perception/Adaptive Intelligence lack an end-to-end proven cognitive loop. | Resolve (bounded integration investigation after gate). | End-to-end fixture or documented path with named interfaces, owner, baseline measurement, negative controls, and approved integration scope. |
| ORG-G16 | Incomplete/spec-only capabilities across arms: FireFlow connection is not live (`fireflow_connected: false`); outreach mode is `sink`; orchestrator/revenue runner systemd units ship disabled; no documented unattended economic scheduler; H83 technology/industry graph ADR node is PROPOSED/ladder locked; some standalone ventures have unclear organism linkage. | `generated_reports/state_brief.md` §Revenue/§Ops; `deploy/pie-orchestrator.service`; `deploy/pie-revenue-runner.service`; `system_devpt_reports/agent_runtime/README.md` §8; `system_devpt_reports/sim_twn/H83_tech_graph_ADR.md`; `system_devpt_reports/sim_twn/decisions.json` (`ADR-H83` PROPOSED); DOCUMENTED/VERIFIED | Organism cannot yet claim full reality-feedback or autonomous operations; roadmap phases remain Proposed. | Monitor and prioritize via `decision_backlog.md`; do not activate without approved scope. | Approved use case, gap/alternatives record, integration contract, human gates for money/outreach (D2/D3/D10 respected), measurable baseline and verification plan. |
| ORG-G17 | Disconnected capabilities/feeds: twin adapters documented as shaped/static with no network and missing city feeds; economy discovery has honest deferred stubs for live sources; FireFlow sensors/OOB connection unproven live; external plugins lazy/on-demand; blueprint target feedback loop is not operational end to end. | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/frontend/README.md`; `organism_architecture/organism_blueprint.md` §5.3; DOCUMENTED | Perception/Reality Interaction/Economic Activity remain local/draft; organism learning loop is conceptual. | Monitor; choose one integration gap only after gate (`ORG-D12`). | Live approved source/connector with provenance/licence checks, end-to-end path evidence, replay/negative tests, baseline measurement, owner and operations plan. |
| ORG-G21 | Ecological/scientific data and validation are data-thin: twin fields include placeholders/missing fields and README states water/energy/air unmapped in calibration; CCI scale composite covers 3/9 pillars; space pillar BLIND; prior simulation gate failures/held-out constraints documented. | `system_devpt_reports/digital_twins/README.md` §3/§7; `generated_reports/state_brief.md` §Index; `system_devpt_reports/sim_twn/MISSION_MAP.md` Moonshot Matrix; `system_devpt_reports/sim_twn/capability_index.md`; DOCUMENTED/VERIFIED | Risk of overclaiming validated predictive intelligence; ecological models could be built without decision value. | Future research/monitor; require real decision use before expanding models. | Approved data source/period/licence, uncertainty/provenance metadata, pre-registered validation gate, baseline vs held-out result, named decision use and owner. |

## 3. Conflicting, outdated or unclear statements and ownership

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G04 | PIE/Kernel/FireFlow transaction/data boundary is partly resolved but has conflicting or outdated statements: `00_README_master.md` store table says domain DB `data/market.db` owned by "economy (PIE side)" while later `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 + `system_devpt_reports/economy/README.md` assign `data/market.db` to `stock_analyser`; master registry counts/statuses differ from current registry; FF DB path listed unknown in master while later paths/store registry resolve it; `scripts/ops/store_registry.json` assigns `data/country_accounts.db` owner `economy/world-accounts` while `data_vault` descriptor/CONTRACT say `data_vault`. | `system_devpt_reports/00_README_master.md` §3.2/§4; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/economy/README.md` top; `scripts/ops/store_registry.json`; `codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/decisions.json` D6; CONFLICT/DOCUMENTED | Planners may misassign systems of record or duplicate stores. | Needs human decision/owner cleanup; do not silently edit master/CONTRACT; authoritative CONTRACT §1 + later economy docs used as current precedence in this baseline. | Owner confirmation of precedence, corrected canonical docs/descriptor/store-registry text, and documentation validation check; any actual contract change requires approved amendment. |
| ORG-G18 | Stale coordination/generated/architecture statements: `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` says H85 complete/H86 proposed while canonical `system_devpt_reports/sim_twn/PLAN_STATE.md` shows H86 complete; blueprint §5.1.1 cites `system_devpt_reports/sim_twn/rules_registry.json` 54 rules while current JSON has 55; `system_devpt_reports/sim_twn/rules_registry.md` header says Rules 53 / 45 ENFORCED etc. while JSON has 55 entries (generated md not refreshed); `system_devpt_reports/doc_parity.md` still describes DRAFT contract/pilot scope with initial small counts while `generated_reports/state_brief.md` measures 16 cards, 8 PASS/347 anchors; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md` logs C1–C5 stale paths/VERIFY items. | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H86 row; `organism_architecture/organism_blueprint.md` §5.1.1; `system_devpt_reports/sim_twn/rules_registry.json` + `system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md` §Docs; `system_devpt_reports/doc_parity.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; CONFLICT/DOCUMENTED/VERIFIED | Misreports freshness/coverage; blueprint anchor not matching current count is a stop/report condition; risks decisions based on stale evidence. | Report to human (`ORG-G18`; decision `ORG-D16`); refresh via normal generator/doc process after approval; do not edit blueprint or canonical state in ORG-01. | Human approval for docs/regeneration scope, exact corrected snapshot/descriptor/doc text, regeneration check evidence, no scope creep. |
| ORG-G24 | Duplicate/overlapping responsibilities and ownership ambiguity exist across documented domains: memory-like stores span kernel/debate/agent logs/stock; contradiction logic spans kernel detector + ArguGod belief checks; calibration/validation spans twins/popula_dyn/model_discovery/scripts; planning spans runtime workflows/graph_editor/economy loops/orchestrator; execution spans PIE orchestrator/economy runner/FF. | `organism_architecture/ownership_interfaces.md` §3 (`O-01`–`O-09`); `system_devpt_reports/kernel/README.md`; `system_devpt_reports/debate_argu/README.md`; `system_devpt_reports/digital_twins/README.md`; `system_devpt_reports/agent_runtime/README.md`; DOCUMENTED | Risk of duplicated state or conflict about which component owns a responsibility. | Resolve via ownership decisions (`ORG-D02`–`ORG-D05`, `ORG-D10`); preserve one persistence path. | Confirm or document owner per shared responsibility; prove no duplicate source-of-record; interface/contract note; alternatives (reuse/extend/do nothing) assessed before any new component. |
| ORG-G19 | Unclear module ownership and descriptor completeness: `astro_chart`, `content_planner`, `recipie_maker`, `virtual_silicon` have `owner: UNK`; kernel/agent_core/development/agent_tools/frontend/scripts have docs but no `module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md` flags grandfather gaps (missing stores/tests/docs/owner etc., including `popula_dyn` overlay/descriptor gaps); `digital_twins` descriptor stores `kernel.db` while docs describe twin artifacts; `graph_editor` descriptor lacks stores though README says workflow JSON persists under `data/workflows/`. | applicable `codebase/modules/**/module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; DOCUMENTED | Ownership register cannot attribute every module/domain cleanly; organism scope vs standalone tools unclear. | Needs human decision on whether to backfill/enrich descriptors and which domains map into organism responsibilities; docs-only change only if approved. | Human disposition per item/domain, approved owner assignment, descriptor/schema consistency check, doc validity evidence; no code/runtime change assumed. |
| ORG-G20 | Privacy/retention mechanics exist but are not legal decisions: `generated_reports/state_brief.md` privacy shows 7 retention placeholders, 0 decided; `system_devpt_reports/economy/privacy_data_map.md` says retention periods PLACEHOLDER-FOR-COUNSEL, FireFlow external store not erasable by PIE tool, backups aging-out not rewritten; H86 completion explicitly periods placeholder-for-counsel. | `generated_reports/state_brief.md` §Docs privacy; `system_devpt_reports/economy/privacy_data_map.md`; `system_devpt_reports/sim_twn/decisions.json` D2/HA open items; VERIFIED/DOCUMENTED | Compliance/privacy risk if pilot data expands; DSAR coverage external boundary manual. | Needs human/counsel decision; monitor until decided. | Counsel-approved retention periods per class, documented FF-side DSAR procedure, updated config/tests (separate approved handout), validation gate evidence. |

## 4. Unresolved blueprint/roadmap questions and governance gaps

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G01 | What is the authoritative owner/mechanism for system-wide strategic coordination? Current governance spans human-approved decisions, `system_devpt_reports/sim_twn/PLAN_STATE.md`, approvals inbox, coordination docs, and no single documented strategic coordinator. (Blueprint Q1/Q2/C1). | `organism_architecture/organism_blueprint.md` §3.2.1/§5.2/§10 Q1–Q2; `system_devpt_reports/sim_twn/PLAN_STATE.md`; `system_devpt_reports/economy/README.md` §2.1 approvals; DOCUMENTED/INFERRED | Unclear who prioritizes cross-centre conflicts; risk of implicit centralisation or fragmentation. | Needs human decision (`ORG-D01`). | Human-approved coordination responsibility statement, decision-rights map, escalation/approval boundaries, evidence from a small dry-run if changed. |
| ORG-G05 | Planning responsibilities split between strategic intelligence and agent runtime/operational scheduling is not defined; separate strategic planning vs workflow/scheduling ownership is open. (Blueprint Q6). | `organism_architecture/organism_blueprint.md` §5.2/§10 Q6; `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `codebase/modules/orchestrator/module.json`; DOCUMENTED | Potential duplicate planning surfaces or unclear authority for mission prioritization. | Needs human decision (`ORG-D04`). | Responsibility/decision-rights doc mapping strategic vs operational planning, interfaces to existing workflow/orchestrator/economy tools, no duplicate plan store. |
| ORG-G06 | Shared-service vs domain-specific boundary is unresolved (which capabilities should be shared services vs remain domain modules). (Blueprint Q7). | `organism_architecture/organism_blueprint.md` §10 Q7; `system_devpt_reports/kernel/README.md`; `codebase/modules/common/README.md`; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED/PROPOSED | Risk of duplicating shared utilities/contracts or over-centralizing domain logic. | Resolve via `ORG-D15`; default reuse existing domains. | Inventory of candidate shared responsibilities with consumers/owners, reuse/extend/do-nothing assessment, contract/import-boundary evidence. |
| ORG-G07 | Should reality ingestion remain distributed initially or evolve to a shared service? No decision; adapters/connectors are distributed and some are stubs/static. (Blueprint Q8). | `organism_architecture/organism_blueprint.md` §10 Q8; `system_devpt_reports/digital_twins/README.md` §3; `codebase/modules/data_vault/module.json`; `system_devpt_reports/economy/README.md` §2.2; DOCUMENTED | Unclear integration path for Perception/A1; premature shared service could add complexity. | Needs human decision (`ORG-D05`); monitor first concrete source use. | Named real ingestion use case, data source/licence/provenance review, reuse-vs-new alternatives, owner/contract and cost/risk note. |
| ORG-G08 | Required organism operating modes (research/development/normal/growth/survival/crisis/maintenance/controlled experiment) and per-mode permission/budget/approval changes are undefined; only scattered env flags/autonomy levels exist. (Blueprint Q9/M1). | `organism_architecture/organism_blueprint.md` §4.1/§10 Q9; `system_devpt_reports/economy/README.md` §2.2 (`OUTREACH_MODE`); `system_devpt_reports/fireflow_app/README.md` §2 (`MONEY_MODE`); `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED/PROPOSED | Risk of implicit permission changes or unclear crisis behavior; M1/M7 incomplete. | Needs human decision (`ORG-D06`); do nothing until concrete need. | Mode list justified by use cases, explicit permission/budget/approval matrix, observability/reversibility/rollback design, tests/evidence, human approval. |
| ORG-G09 | Homeostasis baselines/thresholds are incomplete: state brief measures revenue/kernel/ops/security/tests/docs and doctor warnings, but there is no unified baseline-before-target policy across compute/spend/context/backlog/failure/knowledge freshness/debt/economic variables; metabolism budgets are not unified across resource classes. (Blueprint Q11/M8/M10). | `organism_architecture/organism_blueprint.md` §4.8/§4.10/§10 Q11; `generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/agent_runtime/README.md` §5/§8; VERIFIED/DOCUMENTED | No explicit measurable response loop; warnings may be noticed without action; numeric targets risk being arbitrary. | Resolve via baselined metrics (`ORG-D08`); monitor existing measurements. | Measured baseline over defined window, candidate threshold/rationale and owner, explicit response, review/revision rule, no new numeric targets before baseline evidence. |
| ORG-G10 | Security/isolation/backup/recovery/containment controls exist but have open limitations: D1 off-machine target/key custody deferred; measured backups stale (52.5 h) and OFF_MACHINE unsatisfied; some FireFlow risk items accepted with expiry; anomaly detection DORMANT; unified PIE emergency/degraded-mode and suspend/revoke/recovery runbook not documented. (Blueprint Q12/M4/M6/M7/M9). | `generated_reports/state_brief.md` §Kernel/§Ops/§Security; `system_devpt_reports/sim_twn/decisions.json` D1; `system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/sim_twn/rules_registry.md`; `organism_architecture/organism_blueprint.md` §10 Q12; VERIFIED/DOCUMENTED | Recovery/incident readiness partial; off-machine loss remains a known accepted-risk gap pending human action. | Monitor existing controls; needs human decision for D1/ops runbook (`ORG-D09`); do not overturn D1. | For D1: configured off-machine target + restore drill evidence per canonical decision. For runbook: documented/tested containment/recovery steps, ownership and approval. |
| ORG-G11 | Safe/useful level of specialist/bounded autonomy and evidence required before PIE may recommend/execute changes to its own architecture are open; D8 mechanism freeze remains PENDING; validation gate levels exist but organism-level self-architecture evidence policy not unified. (Blueprint Q10/Q13/M11). | `organism_architecture/organism_blueprint.md` §10 Q10/Q13; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D8; `organism_architecture/evolution_roadmap.md` §9; DOCUMENTED | Risk of under-controlled self-modification or over-blocked improvement; D8 stop-rule status matters. | Needs human decision (`ORG-D07`). | Human-approved autonomy/permission matrix by action class, required evidence (pre-registration, tests, review, rollback), approval records, and dry-run/negative-control evidence. |
| ORG-G12 | Financial and operational controls required before autonomous economic activity expands are not yet specified as an organism-level control spec; current state is sink-only, 0 approvals/revenue, human gates, D2/D3/D10 accepted constraints. (Roadmap §16 Q6). | `organism_architecture/evolution_roadmap.md` §16 Q6; `generated_reports/state_brief.md` §Revenue; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/decisions.json` D2/D3/D5/D10; VERIFIED/DOCUMENTED | Expansion risk; control gaps around live money/outreach/autonomy if activated. | Needs human decision (`ORG-D12`) before any expansion; keep accepted decisions intact. | Control spec covering money/outreach/approval separation/cost caps/audit/monitoring/recovery, mapping to existing gates, approved handout + rehearsal evidence. |
| ORG-G13 | First scientific domain demonstration is not selected; held-out gate failures/mechanism stop-rule and capability-index coverage mean validated predictive intelligence is not yet demonstrated. (Blueprint Q15). | `organism_architecture/organism_blueprint.md` §10 Q15; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `system_devpt_reports/sim_twn/capability_index.md`; `system_devpt_reports/sim_twn/decisions.json` D8/D9; DOCUMENTED/VERIFIED | Scientific/ecological claims risk outrunning evidence. | Needs human decision on first demonstration (`ORG-D13`); do not pre-approve broad simulation expansion. | Proposed domain with decision use, data/provenance, baseline + held-out protocol/pre-registration, measurable success criteria, owner and approval. |
| ORG-G14 | Dynamic agent/capability assembly use cases are not established; blueprint says prefer dynamic composition over permanent modules but no documented use case justifies implementation. (Blueprint Q14/M2). | `organism_architecture/organism_blueprint.md` §4.2/§10 Q14; `system_devpt_reports/frontend/README.md` plugins; `codebase/kernel/capability_registry.yaml`; DOCUMENTED/PROPOSED | Risk of speculative complexity/agent sprawl; current plugin/workflow capabilities may suffice. | Future research / do nothing until use case (`ORG-D11`). | Concrete use case, reuse/extend/do-nothing comparison, safety/permission/observability requirements, cost/risk and human approval. |
| ORG-G22 | Evidence for "minimum shared communication/event architecture" across centres is not yet specified; kernel bus/schemas exist but cross-domain usage/contracts not inventoried into an organism communication design. (Roadmap §16 Q3, related G02/G03). | `organism_architecture/evolution_roadmap.md` §16 Q3–Q4; `system_devpt_reports/kernel/README.md` §3.4; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1–§2; DOCUMENTED | Risk of circular event dependencies or multiple messaging paths if new centres added. | Monitor/resolve after interface inventory (`ORG-D03`); reuse kernel contracts where proven. | Interface usage inventory, failure/latency/duplication constraints, approved contract note, no new store/engine without alternatives threshold. |
| ORG-G23 | Balance among economic growth, reliability, scientific progress and long-term mission development is not codified beyond human governance; risk of optimising one dimension narrowly (roadmap §16 Q9). | `organism_architecture/evolution_roadmap.md` §16 Q9; `organism_architecture/organism_blueprint.md` §8–§9; DOCUMENTED/PROPOSED | Strategic direction could drift or trade-offs undocumented. | Needs human decision (`ORG-D01`/`ORG-D08`); keep as governance review input. | Human-approved priority/trade-off statement referencing measured baselines, explicit review cadence and escalation. |

## 5. Blueprint §10 / roadmap §16 question traceability

| Source question | Covered by gap/evidence | Status |
|---|---|---|
| Blueprint §10 Q1 (strategic coordination owner) | `ORG-G01` | OPEN |
| Blueprint §10 Q2 (existing components performing nine responsibilities) | Component mapping in `architecture_map.md` §2 and `ownership_interfaces.md` §1; residual ownership gaps `ORG-G19`, `ORG-G24` | MAPPED — existing components/domains mapped; ownership ambiguities listed |
| Blueprint §10 Q3 (stable/consumed kernel interfaces) | `ORG-G02` | OPEN |
| Blueprint §10 Q4 (event→signal→pattern→memory/retrieval operation) | `ORG-G03` | OPEN |
| Blueprint §10 Q5 (PIE/Kernel/FireFlow boundaries) | `ORG-G04`; approved precedence in `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1, stale-doc conflicts reported | PARTIAL |
| Blueprint §10 Q6 (strategic vs runtime planning) | `ORG-G05` | OPEN |
| Blueprint §10 Q7 (shared services vs domain-specific) | `ORG-G06` | OPEN |
| Blueprint §10 Q8 (distributed vs shared ingestion) | `ORG-G07` | OPEN |
| Blueprint §10 Q9 (operating modes/permissions) | `ORG-G08` | OPEN |
| Blueprint §10 Q10 (safe specialist autonomy) | `ORG-G11` | OPEN |
| Blueprint §10 Q11 (homeostasis baselines) | `ORG-G09` | PARTIAL — measured signals exist; baselines/thresholds not unified |
| Blueprint §10 Q12 (security/isolation/backup/recovery) | `ORG-G10` | PARTIAL — controls exist; D1/off-machine/runbook gaps open |
| Blueprint §10 Q13 (evidence for self-architecture change) | `ORG-G11` | OPEN |
| Blueprint §10 Q14 (dynamic assembly use cases) | `ORG-G14` | OPEN — do nothing until use case |
| Blueprint §10 Q15 (first scientific demonstration) | `ORG-G13` | OPEN |
| Roadmap §16 Q1 (central strategic authority) | `ORG-G01`, `ORG-G23` | OPEN |
| Roadmap §16 Q2 (persistent vs dynamic specialist components) | `ORG-G14`, `ORG-G19` | OPEN |
| Roadmap §16 Q3 (minimum shared communication/event architecture) | `ORG-G22`, `ORG-G02` | OPEN |
| Roadmap §16 Q4 (distributed vs shared ingestion) | `ORG-G07` | OPEN |
| Roadmap §16 Q5 (essential kernel capabilities for first reality-feedback cycle) | `ORG-G02`, `ORG-G03`, `ORG-G17` | OPEN |
| Roadmap §16 Q6 (financial/operational controls before economic expansion) | `ORG-G12` | OPEN — existing decisions D2/D3/D5/D10 remain constraints |
| Roadmap §16 Q7 (evidence before architecture change) | `ORG-G11` | OPEN |
| Roadmap §16 Q8 (first scientific demonstration) | `ORG-G13` | OPEN |
| Roadmap §16 Q9 (balance growth/reliability/science/mission) | `ORG-G23` | OPEN |
| Roadmap §16 Q10 (capabilities conceptual until use case) | `ORG-G14`, `ORG-G15`, `ORG-G19` | OPEN — default do nothing/monitor |

All 15 blueprint §10 questions and 10 roadmap §16 questions are explicitly accounted for (`DOCUMENTED` source text; `INFERRED` mapping).

## 6. Reconciliation notes
- Dormant items (`ORG-G15`) are intentionally separated from incomplete/missing/disconnected items; this register does not propose activating everything and accepts existing human decisions in `system_devpt_reports/sim_twn/decisions.json` (including DORMANT disposition, D1, D2, D3, D5, D10, D8).
- Stale/conflicting statements (`ORG-G18`, `ORG-G04`) are reported, not repaired here; ORG-01 scope forbids editing canonical `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/decisions.json`, finalized blueprint/roadmap, or unrelated module docs. Proposed fixes belong to `decision_backlog.md` `ORG-D16`.
- Cross-register IDs: architecture map responsibilities referenced by status; ownership rows `O-01`–`O-09` in `ownership_interfaces.md`; decision proposals `ORG-D01`–`ORG-D16` in `decision_backlog.md`.
<!-- END organism_architecture/gaps_uncertainties.md -->

### `organism_architecture/decision_backlog.md`

- group: Gaps, decisions and roadmap
- bytes: 32481
- lines: 132 of 132
- modified: 2026-12-15T14:10:34+00:00 (fresh, 14.99h old)
- sha256: `7cc88d863659ff4a95864120acc829bade0e337c252de9135e05cc9f2e635266`

<!-- BEGIN organism_architecture/decision_backlog.md -->
# Architecture Decision Backlog — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15). All items are proposals, not approvals or implementation plans.
**Scope:** Prioritized architecture decisions/proposals derived from `architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`, blueprint §10, roadmap §16, and canonical decisions. **No item silently overturns `system_devpt_reports/sim_twn/decisions.json`** (accepted decisions D1–D14, ADR-H83, etc.); where an accepted decision exists it is treated as a constraint. No new module is proposed without an alternatives assessment; current recommendations favor reuse/extend/do nothing.
**Inputs baseline:** same canonical inputs listed in sibling registers; `generated_reports/state_brief.md` 2026-12-15T12:52:38+00:00, commit `c088690`. Evidence labels: `DOCUMENTED`, `VERIFIED` (generated measurement/CI artefact), `INFERRED`, `PROPOSED`, `UNKNOWN`, `CONFLICT`.
**Phase 0 readiness gate:** Human approval of the four baseline registers + coverage/validation results is requested separately in the ORG-01 completion report. Backlog items below begin after that gate; none authorizes Phase 1+ work by itself.
**Format key:** Priority `P0` = resolve before Phase 1 planning; `P1` = resolve before relevant integration/implementation; `P2` = hygiene/structural clarity. Human-owner flag = `YES` where human approval/decision is required (all items here are PROPOSED and require human acceptance before execution).

## 1. Prioritized summary

| ID | Pri | Decision question / proposal | Recommended disposition | Human owner | Gap refs |
|---|---|---|---|---|---|
| ORG-D01 | P0 | How is system-wide strategic coordination owned and exercised without creating a competing core? | Reuse existing human governance + coordination/approval surfaces; document decision-rights map; no dedicated coordinator module proposed now. | YES | ORG-G01, ORG-G23 |
| ORG-D02 | P0 | Which Kernel interfaces are stable, owned and actively consumed? | Reuse existing kernel; produce evidence-backed interface inventory/contract ownership map; no new engine. | YES | ORG-G02, ORG-G03, ORG-G22 |
| ORG-D03 | P0 | What is the authoritative precedence/boundary among PIE, Kernel, digital twins, economy and FireFlow data/state? | Reaffirm approved `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 + later decisions; correct conflicting docs/registry wording; no second store. | YES | ORG-G04, ORG-G24 |
| ORG-D04 | P0 | Where does strategic planning end and agent-runtime/operational scheduling begin? | Reuse runtime workflows/orchestrator/economy loops; document responsibility split; no new planning module. | YES | ORG-G05, ORG-G24 |
| ORG-D05 | P0 | Should reality ingestion stay distributed or become a shared service? | Keep distributed first with shared provenance/interface contract via `data_vault`; revisit only after concrete source use case. | YES | ORG-G07, ORG-G17 |
| ORG-D06 | P0 | Which organism operating modes are needed and what permissions change per mode? | Do nothing/new mode system on hold until a concrete need; document existing flags/autonomy mapping; no crisis-mode grant by default. | YES | ORG-G08 |
| ORG-D07 | P0 | What specialist autonomy and evidence are allowed before PIE changes its own architecture? | Reuse existing `validation_gate`/D8/roadmap stages; document action-class evidence matrix; respect D8 pending status. | YES | ORG-G11 |
| ORG-D08 | P1 | How should operational/economic baselines and thresholds drive homeostasis/metabolism? | Reuse state brief/doctor/durability/cost accounting; define baselines before targets; no new regulator module now. | YES (thresholds) | ORG-G09, ORG-G23 |
| ORG-D09 | P1 | What recovery/containment actions and backup/off-machine follow-through are required? | Reuse backup/drill/store guards; keep D1 deferred pending human target/key custody; document/test containment runbook later. | YES | ORG-G10 |
| ORG-D10 | P1 | How are memory, belief/contradiction and knowledge boundaries owned across kernel/ArguGod/runtime/stock? | Confirm kernel canonical + `topic_store` single writer; document boundary/contract; no new store or duplicate memory engine. | YES if ownership/boundary changes | ORG-G24, ORG-G02 |
| ORG-D11 | P1 | Do concrete use cases justify dynamic agent/capability assembly? | Do nothing / future research until a concrete use case beats existing plugins/workflows; no new assembly platform. | YES | ORG-G14 |
| ORG-D12 | P1 | What is the first real-world/economic feedback demonstration and its control spec? | Reuse existing economy↔FF contract, gates and approvals; choose one gap and control spec after gate; respect D2/D3/D5/D10. | YES | ORG-G12, ORG-G16, ORG-G17 |
| ORG-D13 | P1 | Which scientific domain is the first demonstrated validated predictive intelligence? | Reuse existing sim/twins/gates; choose one domain with pre-registered held-out protocol; respect D8/D8′/D9; no broad expansion. | YES | ORG-G13, ORG-G21 |
| ORG-D14 | P1 | What disposition applies to dormant capabilities and unclear standalone ventures? | Reuse H69 dormant pack + `DORMANT` decision; do nothing/keep standalone until consumer/owner decided; no blanket activation. | YES (any activation/owner change) | ORG-G15, ORG-G16, ORG-G19 |
| ORG-D15 | P2 | What criteria distinguish shared services from domain-specific responsibilities? | Document reuse-first criteria from existing `kernel`/`common`/`data_vault`/scripts examples; no new shared service now. | YES if ownership changes | ORG-G06 |
| ORG-D16 | P2 | How should stale/conflicting canonical docs and descriptors be reconciled? | Scoped docs/regeneration corrections via existing generators after human approval; report blueprint anchor count drift (`ORG-G18`); no blueprint/state edit in ORG-01. | YES | ORG-G18, ORG-G04, ORG-G19, ORG-G20 |

## 2. Decision details

### ORG-D01 — Strategic coordination ownership and mechanism (P0)
- **Question/proposal:** Decide whether Strategic Intelligence is exercised through existing human governance + coordination/approval documents (recommended), or requires a named persistent component. Keep central strategic alignment with distributed specialist reasoning and explicit escalation (`organism_architecture/organism_blueprint.md` §3.2.1–§3.2.3; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** human governance + `system_devpt_reports/sim_twn/PLAN_STATE.md`/coordination register/approval inbox and document decision-rights map (recommended); (b) **extend existing** agent runtime/approvals with a documented strategic route, only if a concrete gap is proven; (c) **shared service** dedicated coordinator engine (not recommended now — duplicates existing coordination and risks competing core); (d) **do nothing** (status quo works only implicitly; risks `ORG-G01` ambiguity and trade-off drift).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §3.2, §5.2, §10 Q1–Q2; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/economy/README.md` §2.1; `system_devpt_reports/sim_twn/PLAN_STATE.md`; DOCUMENTED.
- **Risk:** Implicit centralisation or unowned cross-centre conflicts; over-formalising coordination could add overhead. **Prerequisites/readiness gate:** Phase 0 gate approval; map of existing human approval/decision rights; no code authorization implied. **Recommended disposition:** Adopt human-led explicit coordination map reusing existing surfaces. **Human-owner flag:** YES.

### ORG-D02 — Kernel stable interface contract inventory (P0)
- **Question/proposal:** Establish which Kernel interfaces are stable and consumed, with owners and consumer evidence, before organism centres rely on them. This is proposed as documentation/interface inventory first, not new code (`system_devpt_reports/kernel/README.md` §3; `codebase/kernel/capability_registry.yaml`; `generated_reports/state_brief.md` §Kernel; DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** kernel docs/registry and add a compact interface/consumer ownership inventory linked to existing artefacts (recommended); (b) **extend existing** kernel docs with stable/unstable annotations only after evidence; (c) **shared service/new engine** (not justified; rejected without concrete gap); (d) **do nothing** (risks reliance on dormant/duplicate paths; acceptable only short-term).
- **Source evidence:** `system_devpt_reports/kernel/README.md`; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `codebase/kernel/capability_registry.yaml`; DOCUMENTED/VERIFIED.
- **Risk:** Interface inventory may stale without generation; misclassifying partially active as stable could mislead. **Prerequisites:** `ORG-D03` boundary clarity; generated usage evidence or approved coding-agent audit; no second inventory copied from canonical. **Recommended disposition:** Approve docs-only interface inventory scoped to Phase 1 planning. **Human-owner flag:** YES.

### ORG-D03 — PIE/Kernel/FireFlow data and transaction boundary precedence (P0)
- **Question/proposal:** Confirm authoritative precedence for conflicting statements: `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 + later economy/stock docs + `system_devpt_reports/sim_twn/decisions.json` D6 govern; older `00_README_master.md` store/ownership/count wording and store-registry owner wording need correction through normal docs/registry process. Preserve one persistence path and FireFlow money system-of-record (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/00_README_master.md` §3.2; `scripts/ops/store_registry.json`; DOCUMENTED/CONFLICT).
- **Alternatives:** (a) **Reuse existing** approved CONTRACT/decisions as precedence and schedule docs/registry corrections (recommended); (b) **extend existing** CONTRACT only via formal amendment if a real boundary change is desired (requires human approval; not proposed now); (c) **shared service/new store** (rejected — violates one persistence path and INT-04); (d) **do nothing** (leaves planners exposed to stale/conflicting ownership statements; not recommended).
- **Source evidence:** `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1–§2; `system_devpt_reports/sim_twn/decisions.json` D6, INT-04/INT-06; `system_devpt_reports/economy/README.md`; `scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; all DOCUMENTED.
- **Risk:** Wrong system-of-record could create duplicate ledger/state or privacy gaps; changing contract without amendment risks regression. **Prerequisites:** Human confirmation of precedence; any descriptor/registry text fix follows approved docs scope; no live DB/code edits. **Recommended disposition:** Reaffirm existing precedence; open scoped docs/registry cleanup (`ORG-D16`). **Human-owner flag:** YES.

### ORG-D04 — Strategic vs operational planning responsibility split (P0)
- **Question/proposal:** Document how strategic objectives become workflows and jobs: strategic priorities (human/strategic coordination) → agent runtime workflow graphs (`data/workflows/*.json`) → orchestrator jobs/worker → FireFlow execution where applicable; reuse existing surfaces (`system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/economy/README.md` §2.1; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** runtime workflow engine/graph editor/orchestrator/economy loop and add a responsibility map (recommended); (b) **extend existing** workflow/orchestrator docs with explicit strategic handoff fields if proven; (c) **new planning module/service** (not justified; risks duplicate plan store); (d) **do nothing** (ambiguous ownership persists).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §5.2/§10 Q6; `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED.
- **Risk:** Duplicate planning surfaces or authority confusion between workflow runtime and strategic intent. **Prerequisites:** `ORG-D01`; Phase 0 gate; reuse analysis showing no duplicate store. **Recommended disposition:** Adopt reuse-first responsibility split, docs-only first. **Human-owner flag:** YES.

### ORG-D05 — Reality ingestion: distributed first vs shared service (P0)
- **Question/proposal:** Keep ingestion distributed initially with `data_vault` owning provenance/anchors and documented connectors per domain; revisit shared ingestion only after a concrete source integration proves cross-domain need (`organism_architecture/organism_blueprint.md` §10 Q8; `codebase/modules/data_vault/module.json`; `system_devpt_reports/digital_twins/README.md` §3; `system_devpt_reports/economy/README.md` §2.2; DOCUMENTED).
- **Alternatives:** (a) **Reuse existing** distributed adapters + data_vault provenance contract, no new ingestion service (recommended); (b) **extend existing** data_vault connector pattern for approved new sources; (c) **shared service** unified ingestion engine (defer; complexity before concrete integration, possible later after evidence); (d) **do nothing** (source stubs/static adapters remain gaps but acceptable until approved use case).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §10 Q8; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; `codebase/modules/data_vault/module.json`; `system_devpt_reports/digital_twins/README.md` §3; DOCUMENTED.
- **Risk:** Premature shared service adds ownership/security complexity; staying distributed could duplicate connectors or provenance handling if no contract. **Prerequisites:** Named source/decision use, source/licence/provenance gate, alternatives assessment, owner. **Recommended disposition:** Distributed-first with reuse and explicit provenance contract. **Human-owner flag:** YES.

### ORG-D06 — Operating modes and permission changes (P0)
- **Question/proposal:** Do not invent a mode system now; first map existing switches (`OUTREACH_MODE`, `MONEY_MODE`, tool packs, autonomy levels) and require explicit, observable, reversible permission changes for any future mode (`organism_architecture/organism_blueprint.md` §4.1/§10 Q9; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** flags/autonomy levels and document mapping; defer new mode registry (recommended); (b) **extend existing** config/approval settings only for a concrete need; (c) **new mode service** (not justified; risks crisis mode silently broadening permissions); (d) **do nothing** (acceptable short-term; risk of ad hoc switches persists).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §4.1; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED.
- **Risk:** Ad hoc mode changes could widen permissions or obscure operator state. **Prerequisites:** Named operational need, permission/approval matrix, observability/reversibility design, tests if implementation later. **Recommended disposition:** Defer new mode system; docs-only mapping if approved. **Human-owner flag:** YES.

### ORG-D07 — Specialist autonomy and evidence before self-architecture changes (P0)
- **Question/proposal:** Reaffirm existing `validation_gate` levels and human approval boundaries; define an organism-level evidence matrix by action class (documentation, data/config, simulation, workflow, kernel, architecture) without replacing existing gate (`system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D8; `organism_architecture/evolution_roadmap.md` §9; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** gate/D8/roadmap stages + docs-only evidence matrix (recommended); (b) **extend existing** validation gate later for gaps proven by use; (c) **new autonomy engine** (not justified); (d) **do nothing** (risk of under-specified self-modification expectations).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §10 Q10/Q13; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D8 (PENDING; do not overturn); `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; DOCUMENTED.
- **Risk:** Over-broad autonomy increases safety risk; over-restrictive process blocks useful work. **Prerequisites:** Human decision rights, D8 status respected, matrix mapping to existing approvals, dry-run evidence before any expansion. **Recommended disposition:** Reuse existing gate; document evidence matrix; no new autonomy engine. **Human-owner flag:** YES.

### ORG-D08 — Homeostasis/metabolism baselines and thresholds (P1)
- **Question/proposal:** Use measured baselines (state brief, doctor, durability, CI, cost logs, approval/funnel) before setting thresholds; assign owner/response for each variable; keep resource budgeting proportional and mission-linked (`organism_architecture/organism_blueprint.md` §4.8/§4.10/§10 Q11; `generated_reports/state_brief.md`; `system_devpt_reports/agent_runtime/README.md` §5/§8; DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** measurements and doctor/durability warnings, add baseline thresholds only after evidence (recommended); (b) **extend existing** State Brief/doctor probes for missing variables after approval; (c) **new homeostasis/metabolism engine** (not justified; risk duplicate monitoring); (d) **do nothing** (warnings such as stale backup may persist without explicit response; not recommended).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §4.8/§4.10; `generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/sim_twn/PLAN_STATE.md` H46/H71; VERIFIED/DOCUMENTED.
- **Risk:** Arbitrary numeric targets; alert fatigue; missing mission-level opportunity-cost view. **Prerequisites:** Defined measurement window/baseline; owner/threshold/response per variable; human approval for thresholds; no target without baseline. **Recommended disposition:** Baselined reuse-first control review; no new engine now. **Human-owner flag:** YES for threshold/target decisions.

### ORG-D09 — Recovery/containment runbook and D1 follow-through (P1)
- **Question/proposal:** Keep existing backup/drill/store guards and D1 deferred constraint; human to provision off-machine target/key custody to satisfy D1; document a PIE-wide containment/degraded-mode/suspend/revoke/recovery runbook that reuses existing controls and FireFlow kill switch (`organism_architecture/organism_blueprint.md` §4.4/§4.6/§4.7; `generated_reports/state_brief.md` §Ops/§Kernel; `system_devpt_reports/sim_twn/decisions.json` D1; `system_devpt_reports/fireflow_app/README.md` §2/§5; VERIFIED/DOCUMENTED).
- **Alternatives:** (a) **Reuse existing** backup/drill/guards/kill switch and add a documented/tested runbook after approval (recommended); (b) **extend existing** durability probes/runbook coverage for gaps; (c) **new recovery engine/service** (not justified); (d) **do nothing** (off-machine loss and incident response ambiguity remain accepted/known risks; acceptable only pending human action, but runbook gap persists).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §4.6–§4.7/§10 Q12; `generated_reports/state_brief.md` §Ops (backup stale, OFF_MACHINE unsatisfied); `system_devpt_reports/sim_twn/decisions.json` D1; `system_devpt_reports/sim_twn/rules_registry.md` DUR-01/SIG-01; VERIFIED/DOCUMENTED.
- **Risk:** Data loss/off-machine gap; unclear emergency ownership; ad hoc containment might be non-auditable. **Prerequisites:** Human D1 provisioning/key custody action; approved runbook scope; restore-drill evidence; no claim of self-repair authority. **Recommended disposition:** Reuse controls; human D1 action; runbook proposal later. **Human-owner flag:** YES.

### ORG-D10 — Shared memory/knowledge and contradiction boundary confirmation (P1)
- **Question/proposal:** Confirm kernel (`kernel.db` + `topic_store` single writer) as canonical cognition store; document boundaries with ArguGod belief files, agent logs/session facts, stock `market.db`; clarify kernel vs ArguGod contradiction/belief semantics without a new store or competing memory engine (`system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` §2/§4; `system_devpt_reports/agent_core/README.md`; `scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; DOCUMENTED).
- **Alternatives:** (a) **Reuse existing** stores/owners and document responsibility/interface boundaries (recommended); (b) **extend existing** docs/contracts for one ambiguous boundary if proven; (c) **shared new memory/contradiction service/store** (rejected — duplicates canonical stores, risks competing cognition); (d) **do nothing** (documented boundaries exist but no single organism ownership map; acceptable only if no conflict arises).
- **Source evidence:** `organism_architecture/ownership_interfaces.md` §3 (`O-01`–`O-02`); `system_devpt_reports/kernel/README.md`; `system_devpt_reports/debate_argu/README.md`; `scripts/ops/store_registry.json`; DOCUMENTED.
- **Risk:** Silent divergence/duplicate truth; privacy/retention gaps across stores. **Prerequisites:** Ownership confirmation from human; privacy/retention implications reviewed; no code/store migration. **Recommended disposition:** Reuse existing canonical stores; docs-only boundary note. **Human-owner flag:** YES if ownership/boundary changes.

### ORG-D11 — Dynamic agent/capability assembly use cases (P1)
- **Question/proposal:** Do not build dynamic assembly now; collect concrete use cases where static plugins/workflows/tools are insufficient; only then assess reuse/extend vs implementation (`organism_architecture/organism_blueprint.md` §4.2/§10 Q14; `system_devpt_reports/frontend/README.md` plugins; `codebase/kernel/capability_registry.yaml`; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** plugin manifests/workflow graphs/tool packs (recommended); (b) **extend existing** composition features only for a demonstrated use case; (c) **new dynamic assembly service/platform** (not justified); (d) **do nothing** (recommended until use case exists).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §4.2/§10 Q14; `system_devpt_reports/frontend/README.md`; `system_devpt_reports/agent_runtime/README.md` §3–§4; DOCUMENTED/PROPOSED.
- **Risk:** Speculative complexity/agent sprawl/permission ambiguity. **Prerequisites:** Concrete use case, cost/benefit vs reuse/do-nothing, safety/permission/observability design, human approval. **Recommended disposition:** Do nothing/future research; revisit with use case. **Human-owner flag:** YES.

### ORG-D12 — First real-world/economic feedback demonstration and control spec (P1)
- **Question/proposal:** After gate, select one highest-value integration gap and document its control spec and verification plan; reuse existing economy↔FireFlow contract/gates/approvals; keep accepted constraints D2 (sink-only, counsel pending), D3 (runner host/cap), D5 (ICP/SKUs), D10 (manual pilot), D6 (contract) intact (`organism_architecture/evolution_roadmap.md` §15; `system_devpt_reports/sim_twn/decisions.json` D2/D3/D5/D6/D10; `system_devpt_reports/economy/README.md` §2.2; `generated_reports/state_brief.md` §Revenue; DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** contract/gates and pick one gap with control spec (recommended); (b) **extend existing** integration path after approved gap/alternatives; (c) **new economic engine/store or unrestricted live activation** (rejected — violates CONTRACT/owner boundaries/human decisions); (d) **do nothing** (no paid-customer evidence and loop stays conceptual; acceptable until gate but does not advance learning).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §5.3; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/sim_twn/decisions.json`; `generated_reports/state_brief.md` §Revenue; DOCUMENTED/VERIFIED.
- **Risk:** Premature live money/outreach or unverified integration; duplicated work; privacy/compliance issues. **Prerequisites:** Phase 0 gate; one gap selected; control spec/approval separation/audit/cost caps/recovery mapping; source/licence/privacy review; separate implementation handout approved. **Recommended disposition:** Reuse contract/gates; propose control spec for selected gap only after gate. **Human-owner flag:** YES.

### ORG-D13 — First validated scientific demonstration domain (P1)
- **Question/proposal:** Choose one scientific/ecological domain with existing data and decision use; require baseline + held-out/pre-registered validation before claims; respect D8 pending freeze/mechanism regime D8′/D9; reuse existing sim/twins/gates (`organism_architecture/organism_blueprint.md` §10 Q15; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `generated_reports/state_brief.md` §Index; `system_devpt_reports/sim_twn/decisions.json` D8/D9; DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** simulator/twin/validation stack and pick one domain after evidence (recommended); (b) **extend existing** domain data/calibration for approved use case; (c) **new broad simulator/ecological platform** (rejected until data/decision use/validation); (d) **do nothing** (no validated intelligence demonstration; acceptable until a funded/decision use exists but leaves gap).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §10 Q15; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `system_devpt_reports/sim_twn/capability_index.md`; `system_devpt_reports/sim_twn/decisions.json` D8/D9; DOCUMENTED/VERIFIED.
- **Risk:** Choosing a domain without data/licence/decision use wastes effort; overclaiming validation; violating mechanism pre-registration. **Prerequisites:** Named domain/decision use; source/licence/provenance plan; baseline/held-out/pre-registration protocol; human approval of scope. **Recommended disposition:** Defer selection to post-gate decision with reuse-first criteria. **Human-owner flag:** YES.

### ORG-D14 — Dormant capability and standalone venture disposition (P1)
- **Question/proposal:** Accept no blanket activation; reuse existing H69 dormant pack recommendations and `DORMANT` decision (only specified deprecations done; activation deferred until consumer). Decide owner/organism scope for standalone tools/ventures (`astro_chart`, `content_planner`, `recipie_maker`, `virtual_silicon`, plus unclear linkages) via explicit human disposition (`codebase/kernel/capability_registry.yaml`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/decisions.json` `DORMANT`; DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** registry/mission map/dormant pack and keep dormant/standalone by default (recommended); (b) **extend existing** descriptors/owner docs only after approved disposition (not code); (c) **new activation/module program** (not justified; rejected); (d) **do nothing** (recommended for runtime; accepted decisions remain, gaps remain visible).
- **Source evidence:** `organism_architecture/ownership_interfaces.md` §1/§3; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/decisions.json` `DORMANT`; DOCUMENTED/VERIFIED.
- **Risk:** Wasted activation cost or stale branches; unclear ownership of standalone tools; accidental scope creep into unrelated ventures. **Prerequisites:** Named consumer/use case for any activation; human owner assignment; descriptor/docs scope approval; separate implementation handout if ever needed. **Recommended disposition:** Keep dormant/standalone default; approve only explicit owner/scope decisions. **Human-owner flag:** YES for activation/owner changes.

### ORG-D15 — Shared-service vs domain-specific criteria (P2)
- **Question/proposal:** Document reuse-first criteria/examples for shared services vs domain modules (existing shared substrate: kernel, common, data_vault, scripts/dev+ops, frontend host) without creating a new service (`organism_architecture/organism_blueprint.md` §8.1/§10 Q7; `system_devpt_reports/kernel/README.md`; `codebase/modules/common/README.md`; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED/PROPOSED).
- **Alternatives:** (a) **Reuse existing** domains/shared services and document criteria (recommended); (b) **extend existing** shared services only when a named cross-domain consumer proves duplication; (c) **new shared platform** (not justified); (d) **do nothing** (criteria remain implicit; acceptable short term).
- **Source evidence:** `organism_architecture/organism_blueprint.md` §8.1/§10 Q7; `system_devpt_reports/kernel/README.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; DOCUMENTED.
- **Risk:** Duplicated utilities/contracts or over-centralisation. **Prerequisites:** Consumer/ownership inventory; reuse/do-nothing analysis; human approval if ownership changes. **Recommended disposition:** Docs-only criteria; no new shared service. **Human-owner flag:** YES if ownership changes.

### ORG-D16 — Canonical documentation drift cleanup and regeneration scope (P2)
- **Question/proposal:** Approve a scoped docs/regeneration cleanup after Phase 0 gate: refresh stale coordination snapshot (`pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`), reconcile/report master-doc and store-registry wording conflicts (`ORG-G04`), refresh `system_devpt_reports/sim_twn/rules_registry.md` from canonical JSON if generator works, and decide how to correct blueprint §5.1.1 stale rule count (54 vs 55) without silently altering finalized blueprint (`system_devpt_reports/sim_twn/rules_registry.json`; `system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; CONFLICT/DOCUMENTED/VERIFIED).
- **Alternatives:** (a) **Reuse existing** generators/docs workflow and apply only approved text/regeneration corrections (recommended); (b) **extend existing** doc checks to detect snapshot/rule-count drift after approval; (c) **new documentation store/generator** (rejected — one persistence path/existing generators); (d) **do nothing** (drift persists and can mislead Phase 1 planning; blueprint anchor mismatch remains prominently reported).
- **Source evidence:** `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H86; `organism_architecture/organism_blueprint.md` §5.1.1; `system_devpt_reports/sim_twn/rules_registry.json` + `system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md` §Docs; `system_devpt_reports/doc_parity.md`; CONFLICT/DOCUMENTED/VERIFIED.
- **Risk:** Scope creep into canonical state/blueprint; stale docs mislead decisions; unauthorized edits violate ORG-01 constraints. **Prerequisites:** Human explicit authorization for any canonical snapshot/blueprint/module doc/state update; separate scoped handout (docs-only); validation check before/after; no Batch 10/H-series interference. **Recommended disposition:** Report drift now; request scoped docs-only cleanup authorization after gate. **Human-owner flag:** YES.

## 3. Human decision points requested at Phase 0 readiness gate
1. Approve/reject Phase 0 baseline registers (`architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`, `decision_backlog.md`) before any Phase 1 handout; no implementation is authorized by this backlog.
2. Confirm precedence handling and authorize (or defer) docs-only drift cleanup for `ORG-G04`/`ORG-G18` (not applied in ORG-01).
3. Provide decisions/dispositions on P0 items `ORG-D01`–`ORG-D07` (all PROPOSED; human-owner YES); accept/defer P1/P2 items.
4. Confirm that existing accepted decisions in `system_devpt_reports/sim_twn/decisions.json` (especially D1 deferred, D2 sink-only, D3, D5, D6, D8 pending, D9, D10, DORMANT) remain in force; no item here overturns them.
<!-- END organism_architecture/decision_backlog.md -->

### `organism_architecture/evolution_roadmap.md`

- group: Gaps, decisions and roadmap
- bytes: 41042
- lines: 1012 of 1012
- modified: 2026-12-15T13:35:55+00:00 (fresh, 15.56h old)
- sha256: `7ac47aca37cacf9f2f749b4b610920092bdcd615b30c05942d935e9accddeb91`

<!-- BEGIN organism_architecture/evolution_roadmap.md -->
# PIE Organism Evolution Roadmap

**Document:** `organism_architecture/evolution_roadmap.md`  
**Status:** FINAL — approved as shared architecture reference (2026-12-15); phases remain Proposed/Exploratory  
**Scope:** Strategic architecture and evolutionary implementation roadmap  
**Planning horizon:** 3–5 years, adaptive  
**Related document:** `organism_architecture/organism_blueprint.md`

---

## 1. Purpose

This roadmap defines how PIE can evolve toward the organism architecture described in `organism_blueprint.md`.

Its purpose is to translate the organism's conceptual design into a staged, measurable and controlled evolution of PIE's existing systems.

It must answer:

1. What capabilities already exist?
2. Which capabilities are incomplete, disconnected, dormant or missing?
3. Which existing modules should be extended or integrated?
4. Which architectural changes are justified?
5. What should be documented before code changes begin?
6. What sequence minimizes risk and maximizes strategic value?
7. How will each stage be verified?
8. How will PIE learn from real-world outcomes and improve?

The roadmap is not an instruction to implement every biological concept as a software module. The organism model is a way to organize responsibilities and guide evolution, not a mandate to reproduce biology literally.

## 2. Strategic direction

### 2.1 Long-term identity

PIE aims to evolve into a universal Pattern Intelligence Engine and autonomous digital organization capable of:

- Perceiving and understanding complex environments.
- Acquiring, organizing and validating knowledge.
- Discovering patterns, relationships and causal mechanisms.
- Building scientific models and digital twins.
- Predicting outcomes and evaluating scenarios.
- Planning and coordinating complex missions.
- Creating and operating specialized agents and systems.
- Performing useful economic and operational activities.
- Learning from measured outcomes.
- Improving its own architecture and capabilities under human governance.

The long-term ambition is not simply to create a larger collection of agents. It is to develop a coherent intelligence-and-action system that can turn observations into reliable decisions and measurable real-world outcomes.

### 2.2 Evolutionary principle

The central development principle is:

**Connect and strengthen existing capabilities before creating new engines.**

A missing capability does not automatically justify a new module. First evaluate whether it can be provided by:

1. An existing module.
2. An extension of an existing module.
3. An interface or integration between existing modules.
4. A reusable shared service.
5. A new specialist module, only when the preceding alternatives are inadequate.

### 2.3 The reality-feedback cycle

The long-term operating cycle is:

**Reality → Perception → Knowledge → Models → Prediction → Decisions → Execution → Measurement → Learning**

Each transition must have an identifiable mechanism, responsible component, evidence trail and verification method.

The cycle should progressively become operational rather than remain a conceptual architecture diagram.

## 3. Roadmap governance and evidence rules

### 3.1 Evidence classifications

Every significant roadmap statement must use an appropriate evidence classification.

| Classification | Meaning |
|---|---|
| DOCUMENTED | Described in an available project document. |
| VERIFIED | Supported by documented implementation or test evidence. This does not imply independent source-code inspection by a planning agent. |
| INFERRED | Reasonable conclusion derived from available evidence. |
| PROPOSED | Recommended future work awaiting approval. |
| UNKNOWN | Insufficient evidence to establish the current state. |
| CONFLICT | Available sources disagree. |

Planning agents without source-code access must not describe a documented capability as independently verified.

### 3.2 Work-status classifications

Roadmap activities must also be distinguished by approval status.

- **Existing:** Already documented as part of PIE.
- **Adopted:** Explicitly approved by the human development director.
- **Proposed:** Recommended but awaiting approval.
- **Exploratory:** A potential future direction requiring research or experimentation.
- **Rejected:** Explicitly declined or superseded.
- **Blocked:** Cannot proceed until a prerequisite is satisfied.

Previous planning recommendations are not automatically adopted work.

### 3.3 Decision authority

| Participant | Responsibility |
|---|---|
| Human Development Director | Final authority over mission, architecture, priorities and implementation approval. |
| External Development Council | Independent architecture, research, review and challenge. |
| Coding agent | Source-code inspection, implementation, technical verification and completion reports. |
| PIE internal intelligence | Future internal coordination, learning and architecture-evolution capabilities. |

The external Development Council is independent of PIE's internal organism. It must not be treated as one of PIE's cognitive centres or internal modules.

### 3.4 Change-control principles

1. Preserve approved architecture decisions and their rationale.
2. Do not silently rewrite approved handouts or historical records.
3. Record amendments as separately identifiable proposals.
4. Require human approval before implementation.
5. Maintain a recoverable baseline before high-risk changes.
6. Keep implementation evidence separate from planning-agent conclusions.
7. Revisit decisions when new evidence materially changes their assumptions.

## 4. Evolution strategy

Three possible strategies should be considered.

| Strategy | Description | Advantages | Risks |
|---|---|---|---|
| Conservative | Strengthen documentation, reliability and existing integrations before adding capabilities. | Lower disruption and easier verification. | Slower capability expansion. |
| Balanced | Strengthen existing systems while selectively developing missing shared capabilities. | Combines measurable progress with architectural evolution. | Requires disciplined prioritization. |
| Aggressive | Rapidly create new engines, autonomous workflows and broad capabilities. | Potentially faster capability expansion. | Higher complexity, integration and reliability risk. |

**Recommended planning baseline: Balanced.**

This is a proposal, not an approved implementation decision. The actual choice should be reviewed against the organism blueprint, existing module capabilities and implementation evidence.

## 5. Evolution phases

The phases below describe a recommended sequence. They are readiness-based, not calendar commitments. A phase may overlap another only when dependencies, ownership and integration boundaries are clear.

### Phase 0 — Establish the organism architecture baseline

**Type:** Documentation and architecture validation  
**Priority:** Foundational  
**Status:** Proposed

**Objective**

Establish a reliable relationship between the conceptual organism model and PIE's existing architecture.

**Activities**

1. Finalize the organism blueprint.
2. Map the three hearts, nine cognitive centres and eight capability arms to existing modules and documented responsibilities.
3. Identify duplicate responsibilities and unclear ownership.
4. Identify capabilities that exist but are disconnected.
5. Identify dormant, incomplete and missing capabilities.
6. Document module dependencies and communication boundaries.
7. Reconcile conflicting or outdated architecture documents.
8. Establish an architecture decision register.
9. Identify which concepts are responsibilities, shared services, modules or future research areas.
10. Define the minimum evidence needed to move each proposal into implementation.
11. Reuse existing canonical artefacts (`state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `deliverable_audit.md`, `rules_registry.json`) as inputs before creating new inventories.

**Deliverables**

- Approved organism blueprint.
- Current architecture map.
- Capability-to-module mapping.
- Module ownership and interface register.
- Dependency and integration map.
- Gap and uncertainty register.
- Prioritized architecture decision backlog.

**Acceptance criteria**

- Every organism responsibility has a documented treatment.
- Existing modules are mapped using supporting documentation.
- Unknown and conflicting information is explicitly recorded.
- No new module is proposed without an alternatives assessment.
- The blueprint and roadmap do not contradict approved architecture decisions.

**Readiness gate**

Human approval of the architecture baseline.

---

### Phase 1 — Activate the existing organism

**Type:** Documentation, integration and selective code changes  
**Priority:** Very high  
**Status:** Proposed

**Objective**

Make PIE's existing capabilities operate as a coherent system rather than a collection of isolated modules.

**Activities**

1. Identify existing modules that already implement organism responsibilities.
2. Identify dormant capabilities and determine which have meaningful consumers.
3. Define the minimum interfaces required for communication.
4. Establish explicit ownership of shared data and operational state.
5. Identify duplicated functionality and unnecessary parallel implementations.
6. Connect high-value capabilities through tested integration paths.
7. Establish observable execution and failure reporting.
8. Ensure central coordination does not unnecessarily eliminate specialist autonomy.

**Important constraint**

Do not activate every dormant capability merely to increase an activation percentage. Activate capabilities only when a real use case, consumer and verification method exist.

**Deliverables**

- Updated module capability registry.
- Interface and ownership contracts.
- Integration specifications.
- Activation plans for selected dormant capabilities.
- Integration test specifications.
- Updated architecture and dependency documentation.

**Acceptance criteria**

- Selected capabilities have identifiable consumers.
- Module ownership and data contracts are documented.
- Integration paths can be tested independently.
- Failures can be detected and attributed.
- Existing functionality is not silently duplicated.
- Integration changes have regression and recovery procedures.

**Readiness gate**

Demonstration of at least one complete, evidence-backed cross-module workflow.

---

### Phase 2 — Establish the reality-to-intelligence feedback loop

**Type:** Integration and operational capability  
**Priority:** Very high  
**Status:** Proposed strategic initiative

**Objective**

Enable PIE to ingest real operational observations, convert them into persistent intelligence and use the resulting knowledge to improve subsequent decisions.

This phase is the practical foundation for the organism's perception, memory, planning, execution and adaptive capabilities.

**Proposed integration**

| Existing system | Intended responsibility |
|---|---|
| Kernel | Persistent observations, events, signals, relationships and learning. |
| Economy | Opportunity evaluation, economic decisions, resource allocation and outcomes. |
| Agent runtime | Task coordination, scheduling, execution and approvals. |
| FireFlow | Operational task execution, payment workflows and delivery evidence. |
| Digital Twins | Updating models from verified observations and outcomes. |

The exact contracts and responsibilities must be reconciled against current module documentation before implementation.

**Workstream A — Operational event integration**

1. Identify a concrete operational event generated by an existing workflow.
2. Define its event schema, source identity and provenance.
3. Establish reliable delivery into the Kernel.
4. Support duplicate detection and idempotent replay.
5. Make the event retrievable by the appropriate intelligence components.
6. Verify that the event can be traced to its original operation.

**Initial demonstration candidate**

A real FireFlow task and a test-mode payment should produce traceable operational events that become retrievable in the Kernel.

This is a proposed demonstration, not a claim that the integration currently exists.

**Workstream B — Operational and financial controls**

1. Define transaction and settlement ownership.
2. Establish reconciliation procedures.
3. Define backup and restore requirements.
4. Establish operational failure handling.
5. Provide a manual recovery path where automation is unavailable.
6. Ensure financial operations are auditable.

**Workstream C — Outcome feedback**

1. Record task completion and failure outcomes.
2. Associate outcomes with the decisions and resources that produced them.
3. Make the outcomes available to relevant analytical components.
4. Identify patterns and recurring failures.
5. Feed verified observations into relevant models and planning processes.

**Deliverables**

- Event integration contract.
- Operational event bridge.
- Provenance and idempotency rules.
- Financial and operational control specifications.
- Integration and recovery tests.
- Outcome feedback specification.

**Acceptance criteria**

- A selected real operational workflow produces a traceable event.
- The event is persistently retrievable.
- Duplicate replay does not create duplicate logical outcomes.
- Failed delivery is observable and recoverable.
- The original operation can be traced from the stored evidence.
- Financial and operational records can be reconciled.

**Readiness gate**

A complete end-to-end demonstration with documented evidence, failure handling and human-approved operating boundaries.

---

### Phase 3 — Develop economic self-sustainability

**Type:** Operational, economic and organizational capability  
**Priority:** Very high  
**Status:** Proposed

**Objective**

Move PIE from primarily developmental activity toward repeatable, measurable economic value.

Economic self-sustainability is important because it can support compute, infrastructure, research, tools and further development.

**Workstream A — First commercial delivery**

1. Identify a specific customer problem.
2. Define a deliverable that PIE can reliably produce.
3. Establish scope, cost and delivery expectations.
4. Use an approved operational workflow.
5. Include independent quality verification.
6. Capture customer acceptance or documented rejection.
7. Record actual delivery cost and economic outcome.

A first paid pilot is a candidate milestone, not an assumed commitment to a particular market or product.

**Workstream B — Repeatable delivery**

1. Analyze the first delivery.
2. Identify reusable workflows.
3. Improve estimation and quality controls.
4. Measure delivery time and cost.
5. Track customer feedback and repeat demand.
6. Identify where specialist agents can safely automate work.

**Workstream C — Economic intelligence**

Progressively develop the ability to:

- Discover opportunities.
- Estimate costs and expected returns.
- Compare alternative uses of resources.
- Monitor actual economic performance.
- Detect unsustainable activities.
- Recommend changes to the operating strategy.

**Deliverables**

- Commercial opportunity assessment.
- Delivery and quality-control workflow.
- Unit-economics measurement.
- Revenue and cost reporting.
- Repeatability assessment.
- Economic decision evidence.

**Acceptance criteria**

- A defined deliverable has measurable acceptance criteria.
- Actual costs and outcomes are recorded.
- Quality is independently assessed.
- Economic performance is distinguishable from projections.
- Repeatability is evaluated using evidence rather than assumptions.

**Readiness gate**

Human approval of the operating model and demonstrated evidence of sustainable or improving unit economics.

---

### Phase 4 — Build scientific and environmental intelligence

**Type:** Research, modelling, simulation and validation  
**Priority:** High  
**Status:** Proposed

**Objective**

Strengthen PIE's ability to understand complex environments through evidence-based scientific modelling.

This phase develops the organism's scientific intelligence, perception, memory and planning capabilities.

**Workstream A — Evidence acquisition**

Progressively establish reusable mechanisms for:

1. Connecting external data sources.
2. Normalizing incoming information.
3. Resolving entities and relationships.
4. Detecting duplicates and inconsistencies.
5. Recording provenance and confidence.
6. Tracking freshness and data limitations.
7. Representing observations in the appropriate knowledge systems.

A general Reality Ingestion Engine is a long-term architectural possibility. Initially, implement the smallest ingestion mechanisms needed by approved operational use cases.

**Workstream B — Scientific modelling**

1. Define explicit model objectives.
2. Identify measurable variables.
3. Acquire and validate source data.
4. Document assumptions and causal hypotheses.
5. Compare alternative model structures.
6. Test against historical observations.
7. Use out-of-sample validation where applicable.
8. Run multiple seeds and sensitivity experiments when appropriate.
9. Record uncertainty and model limitations.
10. Preserve reproducible experiment configurations.

**Workstream C — City digital twins**

Kanpur and other selected environments can serve as scientific modelling domains.

Potential areas include:

- Water systems.
- Energy.
- Air quality.
- Infrastructure.
- Population and spatial dynamics.
- Economic activity.
- Public services.

These are candidate research domains, not an instruction to implement all domains simultaneously.

**Acceptance criteria**

- Model inputs have traceable sources.
- Assumptions are explicit.
- Validation is independent of model fitting where appropriate.
- Out-of-sample performance is reported.
- Sensitivity and uncertainty are evaluated.
- Model limitations are documented.
- Predictions are compared with subsequent observations when possible.

**Readiness gate**

A selected model demonstrates reproducible results and useful predictive or explanatory performance against an appropriate baseline.

---

### Phase 5 — Develop homeostasis, resilience and immune capabilities

**Type:** Reliability, security and operational governance  
**Priority:** High  
**Status:** Proposed

**Objective**

Enable PIE to maintain stable operations, detect abnormal conditions and recover safely.

The biological mechanisms of homeostasis and immunity should be implemented as practical engineering capabilities rather than decorative architectural concepts.

**Workstream A — Homeostasis**

Monitor relevant operating variables, such as:

- Compute and API expenditure.
- Agent availability.
- Task completion and failure rates.
- Memory and context utilization.
- Knowledge freshness.
- Queue backlogs.
- Infrastructure availability.
- Economic performance.
- Technical debt.

The system should progressively learn acceptable operating ranges and detect deviations.

**Workstream B — Resilience**

1. Detect failed or stalled operations.
2. Support safe retries.
3. Isolate failing components.
4. Preserve recoverable state.
5. Support backup and restoration.
6. Provide degraded operating modes.
7. Recover from unavailable providers and external dependencies.

**Workstream C — Security and integrity**

1. Validate external inputs.
2. Protect against malicious instructions in retrieved content.
3. Restrict agent permissions.
4. Audit sensitive actions.
5. Detect abnormal tool use.
6. Protect critical data and operational records.
7. Isolate compromised or untrusted components.
8. Maintain evidence for investigation and recovery.

**Workstream D — Resource metabolism**

Define budgets for:

- Compute.
- Time.
- External API expenditure.
- Storage.
- Data acquisition.
- Human attention.

Resource allocation should be based on mission priority, expected value, risk and available capacity.

**Acceptance criteria**

- Critical operational conditions are observable.
- Failure states have documented responses.
- High-risk actions have appropriate approval boundaries.
- Recovery procedures are tested.
- Resource expenditure is measurable.
- Security incidents and integrity failures are auditable.

**Readiness gate**

Demonstrated recovery from selected failure scenarios without loss of critical state or unauthorized execution.

---

### Phase 6 — Controlled adaptation and evolutionary intelligence

**Type:** Advanced architecture and self-improvement  
**Priority:** Medium to high, dependent on earlier maturity  
**Status:** Exploratory / Proposed

**Objective**

Enable PIE to identify capability gaps, propose architectural improvements, evaluate alternatives and evolve through controlled experiments.

This phase must not grant uncontrolled authority to modify its own production architecture.

**Workstream A — Architecture intelligence**

1. Maintain an up-to-date architecture and dependency graph.
2. Compare documented architecture with implementation evidence.
3. Detect duplicated responsibilities and circular dependencies.
4. Identify missing interfaces and capability gaps.
5. Evaluate alternative designs.
6. Score proposals against strategic impact, cost, reliability and maintainability.
7. Produce human-reviewable architecture proposals.

**Workstream B — Dynamic specialist assembly**

Investigate whether PIE should dynamically create or assemble specialist agents based on:

- Mission requirements.
- Required expertise.
- Available models and tools.
- Expected cost.
- Reliability.
- Permission boundaries.
- Existing specialist capabilities.

Dynamic assembly should reuse existing agents and capabilities where practical rather than create unnecessary agents.

**Workstream C — Evolutionary laboratory**

1. Create isolated experimental environments.
2. Define hypotheses and success criteria.
3. Compare alternative implementations.
4. Run controlled benchmarks.
5. Record experiment results.
6. Evaluate operational and security risks.
7. Require approval before production promotion.
8. Support rollback to a known-good state.

**Workstream D — Controlled regeneration**

Investigate safe replacement and repair of failing components while preserving:

- Data.
- Configuration.
- Interfaces.
- Provenance.
- Audit history.
- Recovery capability.

**Acceptance criteria**

- Proposals are supported by evidence and alternatives.
- Experiments are reproducible.
- Production and experimental environments are isolated.
- Promotion requires explicit approval.
- Failed experiments can be discarded safely.
- Architecture decisions remain traceable.

**Readiness gate**

Human-approved demonstration of a complete proposal → experiment → evaluation → approval → controlled deployment cycle.

---

### Phase 7 — Expand environmental and organizational intelligence

**Type:** Long-term research and capability expansion  
**Priority:** Long-term  
**Status:** Exploratory

**Objective**

Expand PIE's intelligence beyond individual workflows and projects toward complex multi-system environments.

Potential directions include:

- Organizations and enterprises.
- Cities and infrastructure.
- Regional and national economies.
- Human and population systems.
- Environmental systems.
- Technology ecosystems.
- Markets and industries.
- Natural resources.
- Space infrastructure and long-horizon missions.

The ambition is to develop interconnected models that can explain relationships across multiple domains.

**Constraints**

1. Each domain must have a clear research or operational objective.
2. Models must distinguish observations from assumptions.
3. Cross-domain relationships must be evidence-based.
4. Simulations must be validated against appropriate observations.
5. Uncertainty must remain visible.
6. Ethical, legal and safety boundaries must be respected.
7. No large-scale simulation should be justified solely by architectural ambition.

**Readiness gate**

A selected domain demonstrates validated models, useful decision support and a sustainable evidence-acquisition process.

---

## 6. Cross-phase capability evolution

The organism's biological mechanisms should develop progressively across phases.

| Organism mechanism | Initial treatment | Mature capability |
|---|---|---|
| Three hearts | Document responsibility and ownership boundaries. | Coordinated cognition, action and resource management. |
| Nine cognitive centres | Map responsibilities to existing modules. | Distributed specialist intelligence with central strategic coordination. |
| Eight arms | Identify existing capability groupings. | Goal-driven capability orchestration. |
| Chromatophores | Define operating modes and permissions. | Context-aware adaptation of system behaviour. |
| Papillae | Modular interfaces and replaceable components. | Dynamic capability composition. |
| Suckers | Fine-grained input and interaction mechanisms. | Distributed sensing and evidence acquisition. |
| Ink defence | Failure isolation and incident records. | Safe threat containment and forensic recovery. |
| Soft body | Modular architecture and adapters. | Flexible restructuring within stable contracts. |
| Regeneration | Backup, restore and replacement procedures. | Controlled self-repair and component replacement. |
| Jet propulsion | Safe mode and emergency response. | Coordinated emergency operation. |
| Homeostasis | Operational metrics and thresholds. | Adaptive resource and reliability regulation. |
| Immune system | Input validation and access controls. | Continuous integrity and threat monitoring. |
| Metabolism | Resource budgets. | Mission-aware resource allocation. |
| Evolutionary laboratory | Isolated tests and benchmarks. | Controlled architectural experimentation. |
| Ecological intelligence | Domain-specific environmental models. | Connected multi-domain environmental understanding. |

These capabilities should not be implemented as separate modules by default. Their placement should be decided through the architecture and ownership analysis in Phase 0.

## 7. Strategic workstream prioritization

The following is an initial planning assessment. Scores are qualitative estimates, not measured PIE performance or approved project priorities.

| Workstream | Strategic importance | Recommended treatment |
|---|---:|---|
| Architecture baseline and documentation reconciliation | Foundational | Phase 0 prerequisite |
| Existing capability integration | Very high | Phase 1 |
| PIE–FireFlow reality feedback | Very high | Phase 2 |
| First commercial delivery and quality control | Very high | Phase 3 |
| Financial and operational safety | Very high | Phase 2–3 |
| Evidence acquisition and provenance | High | Progressive development from Phase 2 |
| Kernel capability activation | High | Selective, use-case-driven |
| Scientific and city-twin validation | High | Phase 4 |
| Homeostasis and immune capabilities | High | Phase 5 |
| General causal discovery | Future capability | Research and validate demand |
| Dynamic specialist assembly | Future capability | Phase 6 |
| Broad organizational and environmental intelligence | Long-term | Phase 7 |
| Separate new economic, stock or city simulation engines | Not currently justified by available evidence | Reassess only when a concrete gap is demonstrated |

Prioritization must be revisited when implementation evidence, operational results or strategic conditions change.

## 8. Prioritization method

Every proposed initiative should be assessed using one consistent scoring framework.

Suggested dimensions:

| Dimension | Evaluation question |
|---|---|
| Strategic alignment | How directly does this advance PIE's mission? |
| Capability gain | What new or improved capability becomes available? |
| Economic value | What measurable economic or resource benefit is expected? |
| Integration value | Does it connect or strengthen existing capabilities? |
| Reliability | Does it improve operational stability or reduce risk? |
| Reusability | Can multiple modules or missions use the result? |
| Readiness | Are prerequisites and evidence available? |
| Cost and complexity | What implementation and maintenance burden is introduced? |
| Risk | What can fail, and how severe would the consequences be? |

A weighted score may be used, but the weights must be approved and documented.

**Priority must not be determined by score alone.** Security, data integrity, financial control and critical dependencies may require precedence even when their immediate economic value appears lower.

## 9. Documentation and implementation lifecycle

Every phase must distinguish documentation work from code implementation.

### Stage A — Discover

- Review relevant module documentation.
- Inspect architecture and dependency records.
- Identify evidence gaps and contradictions.
- Determine whether the capability already exists.

### Stage B — Design

- Define the problem and intended outcome.
- Compare alternatives.
- Identify affected modules and interfaces.
- Specify dependencies and failure handling.
- Define acceptance criteria.
- Prepare rollback and recovery requirements.

### Stage C — Review

- Obtain independent architectural review where required.
- Challenge assumptions and duplicated capabilities.
- Resolve material conflicts.
- Obtain human approval.

### Stage D — Implement

- Assign approved handouts to the coding agent.
- Implement only the approved scope.
- Preserve existing contracts unless a change is approved.
- Record actual changes and deviations.

### Stage E — Verify

- Run relevant tests.
- Check acceptance criteria.
- Validate integration behaviour.
- Record evidence and limitations.
- Distinguish tested results from implementation assertions.

### Stage F — Integrate and learn

- Update module documentation.
- Update architecture and dependency maps.
- Record discoveries and unresolved issues.
- Update the roadmap and next priorities.
- Produce a new shared project snapshot.

No proposal should silently move from design to implementation.

## 10. Development handout lifecycle

PIE's external Development Council may use multiple AI agents with different perspectives.

Initial agent prefixes:

| Prefix | Agent |
|---|---|
| H | Claude |
| C | ChatGPT |
| G | Gemini |
| X | Grok |
| D | DeepSeek |
| M | Muse |

The registry may add future agents with unique prefixes.

### Rules

1. The prefix identifies original authorship.
2. Each agent maintains its own sequential numbering.
3. Reviews do not change the original handout identity.
4. Original handouts remain immutable.
5. Amendments are separately authored and reviewed.
6. Human approval is required before implementation.
7. Completion reports must reference the exact handouts implemented.
8. The next planning agent must receive the latest shared state, including work completed while it was unavailable.

### Completion reports

Each report should include:

- Batch and handout identifiers.
- Implementation status for each handout.
- Actual files and modules changed.
- Tests and verification evidence.
- Acceptance criteria results.
- Deviations and explanations.
- Discoveries and unresolved problems.
- Architecture and interface impact.
- Regressions or affected existing functionality.
- Recovery or rollback information.
- Recommended next steps.

Use explicit statuses: `COMPLETE`, `PARTIAL`, `BLOCKED`, `FAILED` and `NOT STARTED`.

## 11. Risk and recovery framework

| Risk | Potential impact | Required mitigation |
|---|---|---|
| Architecture over-expansion | Complexity and maintenance burden | Require gap analysis and alternatives assessment. |
| Duplicate engines | Conflicting implementations and wasted resources | Maintain capability and ownership registries. |
| Incorrect documentation | Planning based on nonexistent or outdated capabilities | Reconcile against implementation evidence. |
| Integration failure | Broken cross-module workflows | Explicit contracts and integration tests. |
| Data corruption or loss | Loss of critical knowledge or operational state | Backup, restore and integrity verification. |
| External provider outage | Interrupted planning or execution | Provider-independent state and resumable workflows. |
| Uncontrolled autonomy | Unauthorized or unsafe actions | Permissions, approval gates and audit logs. |
| Resource exhaustion | Unstable operations and unexpected cost | Budgets, monitoring and safe degradation. |
| Model or data errors | Misleading conclusions and poor decisions | Provenance, confidence and independent validation. |
| Self-improvement failure | Production instability | Isolated experiments, approval and rollback. |
| Groupthink in the Development Council | Shared blind spots | Independent reviews and red-team challenges. |
| Economic over-optimism | Unsustainable operating commitments | Measure actual costs, revenue and outcomes. |

High-risk changes involving the Kernel, shared interfaces, database ownership, event transport, authentication, payments, security or agent permissions require heightened review.

Critical changes should require human approval, independent review, verification evidence and a tested recovery plan.

## 12. Measurement and success criteria

PIE must measure actual capability rather than count modules, agents, documents or lines of code.

### 12.1 Architecture health

Potential measurements:

- Percentage of critical modules with current documentation.
- Percentage of critical interfaces with defined contracts.
- Number of unresolved ownership conflicts.
- Number of unexplained dependency cycles.
- Number of duplicated capabilities.
- Documentation-to-implementation discrepancies.

### 12.2 Intelligence quality

Potential measurements:

- Evidence provenance coverage.
- Knowledge freshness.
- Retrieval relevance.
- Prediction accuracy against appropriate baselines.
- Model calibration and uncertainty.
- Reproducibility of experiments.
- Quality of decisions based on observed outcomes.

### 12.3 Operational performance

Potential measurements:

- Workflow completion rate.
- Failure and recovery rates.
- Mean time to detect and recover.
- Agent availability.
- Integration reliability.
- Percentage of critical actions with complete audit evidence.

### 12.4 Economic performance

Potential measurements:

- Revenue.
- Operating expenditure.
- Compute and API cost.
- Cost per delivered outcome.
- Gross margin or relevant contribution margin.
- Repeat customer demand.
- Economic return on resource allocation.

### 12.5 Evolutionary performance

Potential measurements:

- Time from identified gap to approved solution.
- Time from approval to verified implementation.
- Regression rate.
- Percentage of proposals supported by evidence.
- Experiment success and rollback rates.
- Reduction in recurring technical debt.

### Measurement rule

Do not invent numerical targets before establishing baselines.

For each metric:

1. Define its meaning.
2. Identify its data source.
3. Record a baseline.
4. Set a target with a rationale.
5. Define the measurement interval.
6. Identify the responsible component.
7. Reassess whether the metric actually reflects useful capability.

## 13. Roadmap dependencies

The major dependencies are:

| Dependency | Enables |
|---|---|
| Approved organism blueprint | Architecture mapping and phase planning |
| Reconciled module documentation | Reliable integration and implementation design |
| Module ownership and contracts | Safe cross-module communication |
| Kernel event and evidence mechanisms | Persistent reality feedback |
| Agent runtime and approval mechanisms | Controlled execution |
| FireFlow operational evidence | Practical operational feedback |
| Financial controls | Safe economic activity |
| Validated data acquisition | Scientific modelling |
| Reproducible experiments | Scientific and evolutionary intelligence |
| Monitoring and recovery | Reliable autonomy |
| Architecture and dependency intelligence | Controlled self-improvement |

A phase must not be declared ready merely because its calendar position has arrived. Its prerequisites must be demonstrated.

## 14. Roadmap maintenance

This roadmap is a living strategic document.

It should be reviewed:

- After each major implementation batch.
- When a material architecture decision is approved.
- When new evidence invalidates a roadmap assumption.
- When a critical dependency changes.
- When an initiative becomes unnecessary or is superseded.
- During periodic strategic reviews.

Each update should record:

- Previous and new roadmap versions.
- Changed priorities.
- Completed and blocked phases.
- New evidence.
- Changed assumptions.
- Approved and rejected decisions.
- Reasons for changes.
- Impact on dependencies and future phases.

The roadmap must preserve historical decisions rather than erase the reasoning behind them.

## 15. Immediate next actions

The following sequence is recommended after approval of the organism blueprint.

| Order | Action | Output |
|---:|---|---|
| 1 | Review and approve the organism blueprint. | Approved conceptual architecture |
| 2 | Reconcile module documentation and current architecture. | Evidence-backed architecture baseline |
| 3 | Map organism responsibilities to existing modules. | Capability mapping and ownership register |
| 4 | Identify the highest-value integration gap. | Prioritized integration proposal |
| 5 | Review the proposed PIE–FireFlow feedback workflow. | Approved integration design or alternative |
| 6 | Define operational, financial and recovery controls. | Control and verification specifications |
| 7 | Select the first measurable operational demonstration. | Approved implementation scope |
| 8 | Prepare and review implementation handouts. | Approved development batch |
| 9 | Implement and verify through the coding agent. | Completion report and evidence |
| 10 | Update the snapshot, architecture and roadmap. | New development baseline |

This sequence does not pre-approve any implementation. Each implementation batch remains subject to human approval.

## 16. Open strategic questions

These questions should be resolved through the blueprint review and subsequent architecture decisions.

1. How much authority should central strategic intelligence have over distributed cognitive centres?
2. Which responsibilities require persistent specialist components, and which can be assembled dynamically?
3. What is the minimum shared communication and event architecture needed across existing modules?
4. Should reality ingestion initially remain distributed among modules or evolve toward a shared ingestion service?
5. Which Kernel capabilities are essential for the first complete reality-feedback cycle?
6. What financial and operational controls are mandatory before autonomous economic activity expands?
7. What evidence is required before PIE may propose or execute changes to its own architecture?
8. Which scientific domain offers the best first demonstration of validated predictive intelligence?
9. How should PIE balance economic growth, reliability, scientific progress and long-term mission development?
10. Which organism capabilities should remain conceptual until a concrete use case justifies implementation?

## 17. Definition of successful evolution

The organism architecture should be considered successful not when PIE has implemented every named centre, arm or biological mechanism, but when the system demonstrates progressively stronger integrated capabilities.

The intended progression is:

1. **Understand itself:** Maintain accurate architecture, capability and dependency knowledge.
2. **Understand reality:** Acquire observations with provenance and confidence.
3. **Build knowledge:** Organize evidence and discover meaningful patterns.
4. **Model systems:** Develop reproducible scientific models and digital twins.
5. **Predict outcomes:** Evaluate predictions against real observations.
6. **Make decisions:** Compare options using strategic, economic and risk-aware reasoning.
7. **Act:** Coordinate approved workflows and specialist capabilities.
8. **Measure:** Record operational and economic outcomes.
9. **Learn:** Use verified outcomes to improve knowledge, models and decisions.
10. **Evolve:** Propose, test and safely introduce improvements under human governance.

**The ultimate objective is a coherent, resilient and economically useful intelligence organism that continuously improves its ability to understand and influence the real world while remaining observable, accountable and controllable.**

---

**Document status:** FINAL — approved as shared architecture reference (2026-12-15); phases remain Proposed/Exploratory  
**Implementation authorization:** None granted by this document  
**Next step:** Convert Phase 0 into a documentation-only reconciliation handout; phases remain Proposed until human-approved handouts and readiness gates.  
<!-- END organism_architecture/evolution_roadmap.md -->

## Phase-0 reconciliation and console design

### `organism_architecture/ORG_01_phase0_architecture_reconciliation.md`

- group: Phase-0 reconciliation and console design
- bytes: 20475
- lines: 131 of 131
- modified: 2026-12-15T15:15:41+00:00 (fresh, 13.9h old)
- sha256: `5a22352a53d82663a87f66733a199b33a599271a6cb6feb8c9379857080edc4e`

<!-- BEGIN organism_architecture/ORG_01_phase0_architecture_reconciliation.md -->
# ORG-01 — Phase 0 Organism Architecture Baseline & Reconciliation

| | |
|---|---|
| **Author** | PIE Development Director (ORG workstream; separate from H-series) |
| **Prefix / ID** | ORG-01 |
| **Batch / order** | Phase 0 · 1st (documentation-only; independent of Batch 10) |
| **Target module** | None — documentation only under `organism_architecture/`; no module/code changes |
| **Risk level** | Low (docs-only; human approval gate) · **Effort:** M |
| **Dependencies** | `organism_blueprint.md` + `evolution_roadmap.md` FINAL (2026-12-15); H86 complete per canonical `PLAN_STATE.md` |
| **Related handouts** | None. Do not consume/replace H-series or Batch 10 handouts. |
| **Snapshot used** | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (verify current facts against canonical `PLAN_STATE.md`; report stale snapshot facts, do not treat them as blockers) |
| **Status** | APPROVED & EXECUTED — Phase 0 baseline ACCEPTED at human readiness gate 2026-12-15 |

## 1. Objective
Establish a reliable, evidence-linked baseline mapping the organism model (3 hearts, 9 cognitive centres, 8 capability arms, cross-cutting mechanisms) to PIE's existing modules, responsibilities, ownership, interfaces, gaps and decisions — reusing existing canonical artefacts before creating any new inventory. Produce registers and a prioritized architecture decision backlog sufficient for human approval of the Phase 0 readiness gate. No implementation is authorized.

## 2. Current Context
**DOCUMENTED (facts):**
- `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md` are FINAL as shared architecture references (2026-12-15); implementation authorization none; roadmap phases remain Proposed/Exploratory.
- Blueprint §5.1.1 names canonical reconciliation anchors: `state_brief.md`, `MISSION_MAP.md` (17 module dirs / 77 capabilities), `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, H85 `deliverable_audit.md`, `rules_registry.json`, module descriptors `codebase/modules/*/module.json`, module READMEs, `doc_parity.md`, and external FireFlow docs (outside repo; document only via available pointers).
- `pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md` and `governance/DECISION_REGISTER.md` define coordination rules; canonical project state stays in existing files (one persistence path; no duplicate stores).
- H86 is complete per canonical `PLAN_STATE.md`; Batch 10 is handled separately by another agent.

**Assumptions (verify during work, never assert as fact):**
- Existing generated artefacts may be stale relative to latest H86 changes; note freshness/evidence dates rather than regenerating unrelated modules.
- Some organism responsibilities map to external FireFlow domains or to no existing capability; mark as UNKNOWN/missing, not as existing.

## 3. Required Changes
Create four documents under `organism_architecture/` (names fixed; split only if a file exceeds 500 lines, linking clearly):

1. **`architecture_map.md`** — map every blueprint responsibility (three hearts, nine centres, eight arms, and the cross-cutting biological mechanisms where applicable) to: existing module(s)/docs, canonical evidence pointer + evidence label (`DOCUMENTED`/`VERIFIED`/`INFERRED`/`PROPOSED`/`UNKNOWN`/`CONFLICT`), maturity/status (existing / partial / dormant / disconnected / missing / research-only), and notes. Include a compact summary table plus per-responsibility detail. Reuse `MISSION_MAP.md` capability IDs where possible.
2. **`ownership_interfaces.md`** — module/domain ownership register (owner from `module.json` or docs, canonical data/state ownership, documented interfaces, known dependency edges from `ARCHITECTURE_AS_BUILT.md`), duplicates/overlapping responsibilities, unclear ownership, and integration boundaries. Distinguish shared services/responsibilities from modules and future research concepts; no new contracts invented as facts.
3. **`gaps_uncertainties.md`** — explicit register of dormant/incomplete/missing capabilities, disconnected capabilities, conflicting/outdated architecture statements, and unresolved questions inherited from blueprint §10. Each row: ID, description, evidence pointer + label, impact, disposition (resolve / monitor / needs human decision / future research), and minimum evidence needed to move to implementation.
4. **`decision_backlog.md`** — prioritized architecture decisions/proposals (not implementation plans). Each item: ID (`ORG-D##`), decision question or proposal, alternatives considered (including "reuse existing" and "do nothing"), source evidence, risk, prerequisites/readiness gate, recommended disposition, and human-owner flag where applicable. Respect accepted decisions in `decisions.json`; never silently overturn them.

## 4. Architectural Constraints
- **Docs-only:** no production code, tests, schemas, scripts, data stores, module config, or runtime behavior changes. Do not modify `codebase/` modules or Batch 10/H-series files. Do not touch canonical `PLAN_STATE.md` unless the human explicitly approves a coordination ledger update (prefer listing needed updates in the completion report).
- **No duplicate stores/inventories:** read canonical artefacts and cross-link them; record only the new reconciliation facts (mapping, ownership/gaps, decisions). No copying whole canonical tables without a pointer.
- **Evidence discipline:** every architectural claim cites a doc path (and symbol where applicable) and an evidence label. Never infer source implementation from docs as VERIFIED; planning agents without code access must not claim code verification. Explicitly mark stale/unknown/conflicting content.
- **No scope expansion:** no module/engine creation, no dormant activation, no numeric targets before baseline measurement, no new architecture decision made unilaterally. Proposals belong in `decision_backlog.md` as PROPOSED.
- **Blueprint/roadmap consistency:** do not contradict the finalized blueprint/roadmap or accepted decisions; if a genuine contradiction is found, record it in `gaps_uncertainties.md` and stop/report rather than silently editing the blueprint.

## 5. Functional Requirements
1. Coverage: every one of the 3 hearts, 9 centres, 8 arms and listed cross-cutting mechanisms has a documented treatment (mapped, partially mapped, missing, research-only, or UNKNOWN with reason).
2. Reuse anchors: `state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, `deliverable_audit.md`, `rules_registry.json`, `doc_parity.md`, `decisions.json`, `module.json` and module READMEs are used as inputs before creating any inventory; cite them with paths.
3. Existing modules mapped using supporting documentation; unknown/conflicting info recorded explicitly.
4. No new module proposed without an alternatives assessment (reuse existing / extend existing / shared service / do nothing) and minimum evidence threshold.
5. Ownership register distinguishes data/state ownership from logical responsibility; flags duplicates and unclear ownership.
6. Gap register includes dormant capabilities separately from incomplete/missing; does not propose activating everything.
7. Decision backlog is prioritized and each item has a clear human approval point where needed.
8. Cross-reference IDs (`ORG-D##`, gap IDs) consistently across the four documents.

## 6. Integration Requirements
- Place deliverables in `organism_architecture/`; add them to `organism_architecture/README.md` document list with status/freshness pointers.
- Update coordination status only as appropriate (`pie_development_intelligence/state/NEXT_TURN.md`, and `DECISION_REGISTER.md` where a coordination decision changes); never duplicate canonical project decisions/state there.
- Report suggested updates for canonical docs (e.g., `PLAN_STATE.md`, module docs) in the completion report; do not apply them unless explicitly authorized.
- Completion report follows §11; human reviews and approves at the Phase 0 readiness gate before any Phase 1 handout is drafted.

## 7. Documentation Requirements
- Four registers authored with clear headings, summary tables, IDs, evidence labels and doc-path citations.
- Update `organism_architecture/README.md` with document entries/status and link this handout while in progress (subject to normal handout cleanup convention; retain durable facts in the registers).
- No other module README/status updates are required because no module changes occur. Note any canonical doc drift discovered instead of rewriting unrelated docs.
- Record baseline metadata (date, snapshot/commit context if available, artifacts inspected) inside each register or a short `reconciliation_notes` section.

## 8. Testing / Validation Requirements
No code tests are authorized or required. Perform documentation validation and record evidence in the completion report:
- Coverage check: count responsibilities covered vs blueprint list (all accounted for).
- Citation check: every row/claim has a doc path and evidence label; broken paths flagged.
- Consistency check: `decisions.json` and finalized blueprint/roadmap not contradicted; any contradiction listed as gap.
- Diff/scope check: no changes outside `organism_architecture/` and coordination status files (plus authorized docs); canonical files untouched.
- Human gate: Phase 0 readiness gate marks baseline acceptance.

## 9. Acceptance Criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| ORG-01-1 | `architecture_map.md` covers all 3 hearts, 9 centres, 8 arms and applicable cross-cutting mechanisms; each has evidence pointer + label and maturity/status classification |
| ORG-01-2 | `ownership_interfaces.md` records module/domain ownership, shared state/data ownership and interface boundaries, with duplicates/unclear ownership flagged and evidence cited |
| ORG-01-3 | `gaps_uncertainties.md` records dormant/incomplete/missing/disconnected/conflicting items with evidence, impact, disposition and minimum evidence for implementation |
| ORG-01-4 | `decision_backlog.md` contains prioritized `ORG-D##` proposals with alternatives (including reuse/do nothing), risks, prerequisites and human-owner flags; no new module without alternatives assessment |
| ORG-01-5 | Existing canonical artefacts are reused and cited before new inventories; no duplicate stores or copied canonical state; reconciliation facts are additive only |
| ORG-01-6 | All unknown/conflicting claims are explicitly marked; no unsupported code-level verification claims; stale snapshot/doc facts reported |
| ORG-01-7 | No code/module/runtime/schema/canonical-state files modified (scope check evidence); no Batch 10/H-series interference; live stores untouched |
| ORG-01-8 | `organism_architecture/README.md` updated with document list/status pointers; coordination status updated without duplicating canonical state |
| ORG-01-9 | Validation checks in §8 are recorded (coverage count, citation check, consistency, scope diff) with results |
| ORG-01-10 | Completion report follows §11 and flags human decisions/approvals needed; baseline submitted for Phase 0 readiness gate |

## 10. Out of Scope
Implementation, code/tests/scripts, module creation/refactoring, activating dormant capabilities, integrating modules, regenerating unrelated state artefacts, editing accepted decisions in `decisions.json`, modifying FireFlow, editing Batch 10/H-series files or numbering, approving roadmap Phase 1+ work, selecting numeric targets without baseline.

## 11. Completion Report Requirements (coding/planning agent appends)
```markdown
### ORG-01 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria ORG-01-1…ORG-01-10: <MET|PARTIAL|NOT MET> each + evidence
Inputs inspected (path + date/freshness) · Coverage count (responsibilities mapped/partial/missing/UNKNOWN)
Validation: coverage/citation/consistency/scope-diff results
Unknowns/conflicts prominent list · Human decisions requested (from decision_backlog)
Suggested canonical doc updates (not applied) · Docs updated · Open items · Stop conditions encountered
```

## 12. Stop / Report Conditions
Stop and report if: finalized blueprint/roadmap conflict with accepted `decisions.json` in a way needing human decision; required canonical inputs are missing/unreadable; a scope request would require code/module changes; Batch 10/H-series files appear modified by this task or ownership is ambiguous; evidence cannot be separated from speculation without a human choice. Do not silently resolve contradictions; record them in `gaps_uncertainties.md` and request approval.

### ORG-01 — PASS — 2026-12-15

Criteria ORG-01-1…ORG-01-10:
- **ORG-01-1 MET** — `architecture_map.md`: 32/32 responsibilities mapped (3 hearts + 9 centres + 8 arms + 12 mechanisms) in summary table and per-responsibility detail; each row/entry has maturity/status, evidence pointer(s) and evidence label; validation count 32/32.
- **ORG-01-2 MET** — `ownership_interfaces.md`: 17 module descriptors plus documented domains without descriptors, canonical systems of record, documented public surfaces, SCC/import/non-import boundary evidence, integration flows; duplicates/overlaps and unclear ownership flagged as `O-01`–`O-09`.
- **ORG-01-3 MET** — `gaps_uncertainties.md`: 24 gaps (`ORG-G01`–`ORG-G24`) with dormant separated (`ORG-G15`), incomplete/missing/disconnected/conflicting/outdated/ownership/governance rows; each row has evidence pointer + label, impact, disposition and minimum evidence; traceability table covers all 15 blueprint §10 and 10 roadmap §16 questions.
- **ORG-01-4 MET** — `decision_backlog.md`: 16 prioritized proposals (`ORG-D01`–`ORG-D16`); each detail has question/proposal, alternatives including reuse existing and do nothing, source evidence, risk, prerequisites/readiness gate, recommended disposition and human-owner flag; no new module proposed without alternatives assessment.
- **ORG-01-5 MET** — Existing canonical artefacts reused and cited before new inventories (`state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, `decisions.json`, `rules_registry.json`, `doc_parity.md`, module descriptors/READMEs, `CONTRACT.md`, `store_registry.json`); new content additive only, no duplicate stores or copied canonical tables.
- **ORG-01-6 MET** — Evidence labels used; no independent source-code verification claimed; unknown/conflicting claims marked; stale snapshot/doc facts reported under `ORG-G18`/`ORG-G04` rather than silently altered.
- **ORG-01-7 MET** — Scope check: only allowed docs updated: `organism_architecture/{architecture_map,ownership_interfaces,gaps_uncertainties,decision_backlog,ORG_01_phase0_architecture_reconciliation,README}.md`, `pie_development_intelligence/state/NEXT_TURN.md`, `pie_development_intelligence/governance/DECISION_REGISTER.md`; no code/module/runtime/schema/canonical-state files (`PLAN_STATE.md`, `decisions.json`, `state_brief.md`, finalized blueprint/roadmap) modified; no Batch 10/H-series files touched; no live stores touched.
- **ORG-01-8 MET** — `organism_architecture/README.md` updated with four deliverables and current status; coordination `NEXT_TURN.md` and `DECISION_REGISTER.md` updated without duplicating canonical project state.
- **ORG-01-9 MET** — Validation recorded below (coverage, citation, consistency, scope); no code tests run.
- **ORG-01-10 MET** — Completion report appended; Phase 0 readiness gate and human decisions explicitly requested; no Phase 1 implementation authorized.

Inputs inspected (path + date/freshness): `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md` (FINAL 2026-12-15); `generated_reports/state_brief.md` (generated 2026-12-15T12:52:38+00:00, commit `c088690`); `system_devpt_reports/sim_twn/MISSION_MAP.md`; `ARCHITECTURE_AS_BUILT.md`; `PLAN_STATE.md` (H86 complete); `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; `decisions.json`; `rules_registry.json` + `rules_registry.md`; `system_devpt_reports/doc_parity.md`; `integration/CONTRACT.md`; `scripts/ops/store_registry.json`; `codebase/modules/*/module.json` plus `simulators/popula_dyn/module.json`; relevant module READMEs and `00_README_master.md`; `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (stale H85/H86 status noted). · **Coverage count:** responsibilities mapped 32/32; unmapped 0; gaps 24; decision proposals 16; question mappings 15 blueprint + 10 roadmap.
Validation: **coverage** 32/32 summary rows and 32/32 detail sections match expected H/C/A/M IDs; all rows labelled. **Citation** across the four registers, 76 explicit backtick path tokens reconciled (75 existing paths + 1 intentional absence claim `codebase/kernel/module.json`; globs/placeholders excluded); gap rows 24/24 with 6 columns and evidence labels; decision details 16/16 pass field checks. **Consistency** accepted `decisions.json` constraints (D1 deferred off-machine, D2 sink-only, D3 runner cap, D5 ICP/SKUs, D6 CONTRACT, D8 pending, D9/D10, `DORMANT`) are preserved as constraints; finalized blueprint/roadmap not edited; stale/conflicting facts recorded as gaps. **Scope diff** no code/tests/scripts/schema/module/canonical-state/live-store edits; only docs and coordination status listed above.
Unknowns/conflicts prominent list: stale `PIE_SNAPSHOT_001.md` says H85 complete/H86 proposed vs canonical `PLAN_STATE.md` H86 complete and current `state_brief.md`; blueprint §5.1.1 cites 54 rules while `rules_registry.json` has 55 and `rules_registry.md` header says 53/45 ENFORCED; `00_README_master.md`/store-registry owner wording conflicts with `CONTRACT.md` §1 + economy/data_vault docs (e.g., `data/market.db`, `data/country_accounts.db`); `digital_twins`/`graph_editor` descriptor store/store-registry wording gaps; D1 off-machine deferred, measured backup stale 52.5 h/OFF_MACHINE unsatisfied; privacy retention 7 placeholders/0 decided and external FF DSAR manual; `fireflow_connected: false`, outreach sink, 0 revenue/approvals, orchestrator/revenue units disabled; D8 mechanism freeze pending/one stop-rule strike; capability index 3/9 pillars computable and space blind; standalone venture owners `UNK` and domains without descriptors.
Human decisions requested (from `decision_backlog.md`): (1) approve/reject Phase 0 baseline at readiness gate before any Phase 1 handout; (2) decide P0 `ORG-D01`–`ORG-D07` and accept/defer P1/P2 items; (3) confirm precedence handling and authorize or defer docs-only drift cleanup for `ORG-G04`/`ORG-G18` (`ORG-D16`); (4) confirm existing accepted decisions in `decisions.json` remain in force.
Suggested canonical doc updates (not applied): refresh `PIE_SNAPSHOT_001.md` status after human approval; correct blueprint §5.1.1 rule count (54→55) only if explicitly authorized; regenerate `rules_registry.md` from JSON; reconcile `00_README_master.md`/`store_registry.json` owner wording and descriptor stores; update stale `doc_parity.md` contract counts/wording; add ORG-01/Phase 0 gate status to canonical `PLAN_STATE.md` once authorized.
Docs updated: `organism_architecture/architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`, `decision_backlog.md`, `ORG_01_phase0_architecture_reconciliation.md`, `README.md`; `pie_development_intelligence/state/NEXT_TURN.md`; `pie_development_intelligence/governance/DECISION_REGISTER.md`.
Open items: Phase 0 human readiness gate; human disposition of P0/P1/P2 decisions; stale/conflict doc cleanup authorization; all implementation/dormant activation/Phase 1+ remains unauthorized.
Stop conditions encountered: none blocking. Stale/conflicting blueprint-anchor, snapshot and master-doc facts were recorded in `gaps_uncertainties.md` (`ORG-G04`, `ORG-G18`) and reported rather than silently edited.

### ORG-01 — Human approval — 2026-12-15
- Phase 0 readiness gate: **ACCEPTED** by the human (instruction: "ORG-1 approved. Start implementation").
- Baseline registers accepted as the Phase 0 reference; existing accepted decisions in `decisions.json` remain in force.
- Implementation authorized by the same human instruction is limited to the read-only ORG-02 Operator Console slice (`ORG_02_operator_console_design.md`). Architecture/coordination action persistence, action slice and roadmap Phase 1+ remain separate human gates.
- No canonical `PLAN_STATE.md`, `decisions.json`, finalized blueprint/roadmap, Batch 10/H-series files or live stores were edited by this approval record.
<!-- END organism_architecture/ORG_01_phase0_architecture_reconciliation.md -->

### `organism_architecture/ORG_02_operator_console_design.md`

- group: Phase-0 reconciliation and console design
- bytes: 24995
- lines: 138 of 138
- modified: 2026-12-15T15:17:41+00:00 (fresh, 13.87h old)
- sha256: `fea09a584a0c6bf07f46fd86adc46e86bc51bb407d30d2491e4673930f41f18a`

<!-- BEGIN organism_architecture/ORG_02_operator_console_design.md -->
# ORG-02 — Operator Console Design (Existing Frontend Extension)

| | |
|---|---|
| **Author** | PIE Development Director (ORG workstream; separate from H-series) |
| **Prefix / ID** | ORG-02 |
| **Batch / order** | Phase 0 companion design · 1st (documentation-only; independent of Batch 10) |
| **Target module** | None for this handout — docs-only under `organism_architecture/`. Later implementation target (not authorized): existing frontend + `agent_core/server` integration. |
| **Risk level** | High for later implementation (cross-module UI, auth, human decisions, evidence access); docs-only design now · **Effort:** S–M |
| **Dependencies** | ORG-01 Phase 0 baseline/readiness gate; `organism_blueprint.md` + `evolution_roadmap.md` FINAL as architecture references; existing frontend, auth and approval documentation. |
| **Related handouts** | ORG-01 (`ORG_01_phase0_architecture_reconciliation.md`). Do not consume/replace Batch 10 or H-series handouts. |
| **Snapshot used** | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (known stale H85/H86 facts noted in ORG-01; verify against canonical files, do not rely on snapshot status) |
| **Status** | APPROVED (read-only slice) — IMPLEMENTED & smoke-tested 2026-12-15; action slice NOT authorized |

## 1. Objective
Design one user-facing **Operator Console** as an extension view inside the existing frontend so a human can understand PIE, see current health and evidence, and guide agents through clear decisions. Agents remain responsible for code and canonical documentation; there is no parallel application, no new persistence path and no UI-driven direct code/doc editing. This handout is a design-only proposal; it authorizes no implementation.

## 2. Current Context
**DOCUMENTED / VERIFIED facts (doc-path evidence):**
- The frontend is plain HTML/JS served by the existing FastAPI app at `/`, with no Node/build step (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/__init__.py`; DOCUMENTED).
- The shell has built-in editor/twin/approvals/paper views; extension-bar plugins are discovered from `codebase/frontend/plugins/*.json`, rendered in an iframe, and a manifest without `start` opens its `url` directly without spawning a process (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/plugin_routes.py`; `codebase/frontend/store.js`; DOCUMENTED).
- Authentication helpers provide JWT `require_auth` and role-gated `require_role`; existing roles include approver (`admin`, `approver`) and operator (`admin`, `operator`), with an explicit local-dev `AGENT_SKIP_AUTH` bypass that is not for deployed hosts (`codebase/agent_core/server/auth.py`; DOCUMENTED). Existing approvals/paper pages use a `pie_jwt` token input/localStorage pattern (`codebase/frontend/approvals.js`; `codebase/frontend/stock_paper/paper.js`; DOCUMENTED).
- Existing human approvals live in the economy approval queue (`/api/economy/approvals`, SQLite `data/economy.db` `approvals` table, audit/integrity chain, tier rules and approve/reject verbs) (`codebase/agent_core/server/economy_routes.py`; `codebase/modules/economy/approval_store.py`; `system_devpt_reports/frontend/README.md`; DOCUMENTED).
- Canonical project decisions are in `system_devpt_reports/sim_twn/decisions.json` (rendered into `generated_reports/state_brief.md`); Phase 0 proposals are in `organism_architecture/decision_backlog.md`; coordination decisions are in `pie_development_intelligence/governance/DECISION_REGISTER.md`; active work/next gate is in `pie_development_intelligence/state/NEXT_TURN.md`; canonical handout state is `system_devpt_reports/sim_twn/PLAN_STATE.md` (DOCUMENTED). No generic architecture/coordination decision write endpoint exists today (`codebase/agent_core/server/economy_routes.py`; DOCUMENTED).
- Generated state values carry timestamps and commit context, and unknowns are explicit rather than zero/OK (`generated_reports/state_brief.md`; `system_devpt_reports/frontend/README.md`; VERIFIED/DOCUMENTED). Known stale/conflicting docs are recorded in ORG-01 `gaps_uncertainties.md` (e.g., `ORG-G18`; DOCUMENTED/CONFLICT).

**Assumptions (verify in implementation; not facts):**
- Same-origin browser access and one human operator role are sufficient for the first slice.
- Existing marker-style IDs (`ORG-D##`, `ORG-G##`, `D#`, `HA#`, handout IDs) are stable enough to link cards to source documents; brittle parsing must fail visibly, not invent items.
- Existing JWT token entry is acceptable for the first slice; a new login/identity system is not in scope.

## 3. Required Changes (design outcomes for later implementation)
No code, routes, manifests, tests or stores are changed by this handout. The approved implementation should deliver an extension view with these capabilities, read-only first:
1. **Extension entry:** an extension-bar entry that opens the same-origin console page in the existing iframe host, with no separate server process or build toolchain.
2. **Home (one-screen brief):** what PIE is (short canonical summary link), measured health and explicit unknowns, active work/blocked items, next human gate, top decisions needing the human, and freshness (`last updated`, source timestamp/commit, stale/conflict marker).
3. **Decision Inbox:** cards from canonical sources showing ID, question/proposal, context, options/alternatives, recommended disposition, priority, owner, risk/prerequisites, evidence links, and outcome/history. Filter by source/priority/freshness. No silent hidden items.
4. **Work & System views:** compact drill-downs for active work/next gate, architecture map responsibilities, ownership/interfaces, gaps/conflicts and decision backlog; links to canonical sources instead of copied canonical tables.
5. **Evidence drawer:** every claim/card links to its source path (and section/line when available) with evidence label, timestamp/commit where available, and freshness status. Missing or broken references show an explicit error, never a fabricated value.
6. **Outcome and audit visibility:** the UI shows confirmation and the canonical destination/record after any action, with actor, timestamp, decision and reason. Agents consume that canonical outcome and update docs/code; the UI never edits code or canonical docs directly.
7. **Operator measures:** decision latency, open decisions, stale/broken evidence count, blocked/overdue items and active task/handout completion. **Do not track or display a code-to-doc ratio.**

Scope boundaries: no new frontend framework/build step, no parallel auth/identity system, no new database/JSON/markdown state, no direct canonical-file writes, no autonomous execution, no bulk approval of high-risk decisions.

## 4. Architectural Constraints
- **Reuse, don't fork:** use the existing extension-bar manifest/iframe host, FastAPI static serving, `require_auth`/`require_role` helpers, existing approval/economy route contract and state-brief conventions (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/auth.py`; `codebase/agent_core/server/economy_routes.py`).
- **One persistence path / no duplicate state:** the console is a read model plus a thin action client. Do not create UI-owned tables/files/queues for decisions, evidence, audit or status. UI-only preferences (view/filter) may stay local; token handling reuses the existing pattern. No canonical tables are copied into a new store.
- **Canonical decision flow:** actions must terminate in an existing canonical decision/approval mechanism (or an explicitly approved adapter to it), returning a canonical record ID/audit evidence. If a decision type has no approved persistence path, the console must keep it read-only and stop/report rather than invent one.
- **Read-only first:** first implementation slice adds no mutation endpoints; actions are a separately gated slice. The existing `approvals` queue is economy-scoped and currently supports `approve`/`reject`, not generic architecture-decision `defer`/`comment` (`codebase/modules/economy/approvals.py`; `approval_store.py`; DOCUMENTED). Enabling architecture/coordination actions requires an approved persistence/action design first.
- **Security and privacy:** all console data/action APIs require authentication; mutations require existing roles; deny by default. Do not trust unauthenticated plugin discovery metadata for data authorization or expose secrets/personal data/excluded files. Evidence reads use an explicit allowlist of canonical documentation roots with path-traversal protection. Unknown is shown as unknown/null; no secrets in logs/UI.
- **Evidence discipline:** every displayed claim carries a source pointer, evidence label and freshness; stale/conflicting/unknown facts remain visible (`DOCUMENTED`/`VERIFIED`/`INFERRED`/`PROPOSED`/`UNKNOWN`/`CONFLICT`). Do not silently resolve contradictions; report them.
- **Agent ownership:** UI actions produce human input records only; agents remain the writers of code, `PLAN_STATE.md`, `decisions.json`, blueprint/roadmap and module docs.
- **Review:** later implementation is cross-module/high-risk under `pie_development_intelligence/governance/REVIEW_POLICY.md` (independent review, human approval, recovery plan, tests as applicable); do not start before approval.
- **Respect repo testing rules:** no frontend tests or Playwright tests. Implementation checks use small smoke tests and documentation/contract validation.

## 5. Functional Requirements
- **FR-1 Extension host:** manifest/page integration is discoverable through the existing extension bar, loads lazily, works in the iframe host, and fails visibly if unavailable or unauthorized.
- **FR-2 Home:** answers "what is PIE, how healthy is it, what is active/blocked, what needs me now?" on one screen with links to source evidence, timestamps/commit and explicit unknowns/stale markers.
- **FR-3 Decision cards:** each card names source system, ID, status, options/trade-offs, recommendation, human-owner flag, prerequisites and evidence; cards from different sources remain distinguishable; no cross-source duplicate decision is invented.
- **FR-4 Read-only action safety:** read-only slice exposes no mutation controls. Later action controls appear only for items with an approved canonical action path; require confirmation and display actor/outcome/audit link; never silently act or approve a different item.
- **FR-5 Work/System navigation:** users can move from Home to active work, architecture responsibilities, ownership, gaps/conflicts and decision backlog with provenance and freshness on every view.
- **FR-6 Evidence behavior:** source links resolve safely; missing/unreadable/stale artifacts are labeled; source text is not silently reworded into "VERIFIED" claims.
- **FR-7 Metrics:** operator metrics are computed from canonical timestamps/records and shown with measurement time; no code-to-doc ratio; unknown durations remain unknown.
- **FR-8 Accessibility/reliability:** readable plain HTML/CSS/JS consistent with existing read-only pages, keyboard reachable, responsive in the iframe, clear loading/empty/error/unauthorized states.

## 6. Integration Requirements
- **Surface:** serve a same-origin console page from the existing frontend static directory and register it via an extension manifest (no `start` process) in `codebase/frontend/plugins/`; no change to core shell is expected beyond any minimal integration gap found during approval.
- **Read APIs:** authenticated same-origin read endpoints under `/api/operator/*` (exact names finalized in implementation) compose views from existing sources on request; absence returns an explicit missing/unknown state, not zero. Candidate source mapping:
  - `generated_reports/state_brief.md` → Home health/unknowns/measures; show generated timestamp/commit and source measurement times.
  - `pie_development_intelligence/state/NEXT_TURN.md` → active work/next gate; show file freshness.
  - `system_devpt_reports/sim_twn/decisions.json` + `PLAN_STATE.md` → project decision/handout status; preserve canonical IDs/status.
  - `organism_architecture/decision_backlog.md`, `gaps_uncertainties.md`, `architecture_map.md`, `ownership_interfaces.md` → Inbox/Work/System cards; show document status/freshness and evidence labels.
  - `pie_development_intelligence/governance/DECISION_REGISTER.md` → coordination proposal status/history.
  - Existing `/api/economy/approvals` → economy approval cards/link and later action proxy; do not copy its storage.
- **Auth:** read endpoints use existing authentication; mutation endpoints require existing roles and explicit authorization. Reuse the existing `pie_jwt`/token pattern in the first slice; show a clear token-required state when unauthenticated.
- **Actions later (separately gated):** for economy approvals, call the existing role-gated approval endpoints and surface their canonical audit result. For architecture/coordination decisions, do not wire writes until a human-approved design specifies the canonical persistence mechanism; prefer extending the existing audited approval mechanism via an explicit namespaced adapter over creating a new store, and never write markdown/code from the browser. `defer`/`comment` support requires explicit approval of its canonical record semantics; if not available, those controls stay absent rather than being simulated locally.
- **Freshness/links:** return source path, evidence label, artifact timestamp/commit (where available) and explicit stale/unknown flags; links open canonical documents/artifacts rather than duplicating their content.
- **No new infrastructure:** no new server process, database, queue, build pipeline or third-party analytics.

## 7. Documentation Requirements
- **This handout (docs-only):** update `organism_architecture/README.md` with the ORG-02 entry/status; update coordination status in `pie_development_intelligence/state/NEXT_TURN.md` and, if approved as a coordination item, `pie_development_intelligence/governance/DECISION_REGISTER.md`. Do not edit canonical `PLAN_STATE.md`, finalized blueprint/roadmap, `decisions.json` or Batch 10/H-series files.
- **Later implementation (not authorized now):** update `system_devpt_reports/frontend/README.md` (extension entry, pages, endpoints, auth/read-only scope) and affected agent/server docs; append a completion report to this handout. Generated `state_brief.md` remains generated, not hand-edited. Any canonical `PLAN_STATE.md` update requires explicit human authorization.

## 8. Testing / Validation Requirements
**Docs-only now:** no code tests authorized. Validate structure against `governance/HANDOUT_STANDARD.md`, citation paths/evidence labels, no code/module/schema/store/canonical-state/Batch 10 changes, and no duplicate-persistence design. Record validation in the completion report when this design handout is executed.

**Later implementation:** no frontend tests and no Playwright tests. Use small smoke tests and checks proportionate to risk: authenticated vs unauthenticated GET behavior; role denial on any action route; read-only slice performs no canonical/doc/store writes (verify mtimes/hashes unchanged); evidence path allowlist rejects traversal/outside paths; missing sources render explicit unknown/missing; manifest/page loads in existing frontend smoke; source-status/ID consistency and no secrets in responses. High-risk review/security check and recovery plan apply before enabling actions; action-slice smoke tests must verify canonical record creation, confirmation and audit/trail linkage.

## 9. Acceptance Criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| ORG-02-1 | Design defines one existing-frontend extension view with Home, Decision Inbox, Work & System views, Evidence drawer, and confirmation/audit behavior |
| ORG-02-2 | Design reuses existing extension host, static frontend, auth helpers, approval/economy contracts and state-brief conventions; no parallel app/auth/build/server/store |
| ORG-02-3 | Design enforces one persistence path/no duplicate state; actions terminate in canonical mechanisms or remain blocked; UI never edits code/canonical docs directly |
| ORG-02-4 | Read-only first slice is clearly separated from actions; later actions require approved canonical path, roles, confirmation, audit and separate approval |
| ORG-02-5 | Every claim/card exposes source pointer, evidence label and freshness; missing/stale/conflict/unknown states are explicit; evidence access is safely allowlisted |
| ORG-02-6 | Auth/security/privacy constraints are explicit (deny-by-default, role-gated mutations, no secrets/personal data leak, safe evidence paths) |
| ORG-02-7 | Metrics cover decision latency, stale/broken evidence, open/blocked decisions and task completion; code-to-doc ratio is excluded |
| ORG-02-8 | Canonical source mapping and missing-persistence-path handling are documented; economy approvals reuse paths, architecture decisions do not invent storage |
| ORG-02-9 | Docs-only scope validation passes (no code/tests/scripts/schema/module/store/canonical-state/Batch 10 changes); implementation remains gated on ORG-01 readiness gate + ORG-02 approval |
| ORG-02-10 | Completion report requirements, open decisions and stop/report conditions are explicit; no implementation authorization is implied |

## 10. Out of Scope
Implementation code/routes/manifests/tests/schemas/modules; creating or migrating stores; direct canonical doc/decision/PLAN_STATE edits from the UI; editing `decisions.json` or finalized blueprint/roadmap; autonomous agent execution or automatic approvals; new auth/identity/SSO system; real-time collaboration/notifications; mobile/native apps; external FireFlow UI; analytics/telemetry vendors; code-to-doc ratio; batch approval of high-risk items; Phase 1+ roadmap implementation; Batch 10/H-series work.

## 11. Completion Report Requirements
Append a report using the reporting standard with: status (`PASS`/`PARTIAL`/etc.) and ORG-02-1…ORG-02-10 `MET`/`PARTIAL`/`NOT MET` + evidence; inputs with date/freshness; design validation results (structure, citations, duplicates/persistence, scope); open human decisions (including canonical architecture/coordination decision persistence and whether token-entry auth is acceptable for first slice); suggested canonical doc updates not applied; docs updated; open items; stop conditions encountered. Do not claim implementation or browser verification for a docs-only execution.

## 12. Stop / Report Conditions
Stop and report rather than silently proceeding if: the design would require a duplicate store/state or a new persistence path; architecture/coordination actions cannot map to an existing canonical mechanism without an approved extension; authentication/role/privacy boundaries would need weakening or a new identity system; canonical sources cannot provide trustworthy evidence/freshness; accepted decisions in `decisions.json` or finalized blueprint/roadmap would be overturned; required changes would touch Batch 10/H-series/canonical `PLAN_STATE.md` without authorization; or later implementation would violate repo testing/review rules. Human gates: (1) ORG-01 Phase 0 readiness gate accepted; (2) ORG-02 design approved; (3) read-only implementation verified before any action slice; (4) canonical action persistence/auth decisions approved before enabling writes.

### ORG-02 — PASS (read-only slice) — 2026-12-15

Human gate record: human instruction "ORG-1 approved. Start implementation" (2026-12-15) accepted the ORG-01 Phase 0 readiness gate and authorized starting implementation of the read-only Operator Console slice described here. The action slice is not authorized; canonical architecture/coordination action persistence remains an open human decision. Single-session/no-Gemini-or-Claude instruction means independent reviewer sign-off was not performed; high-risk action-slice review remains required before any future mutation path.

Criteria ORG-02-1…ORG-02-10:
- **ORG-02-1 MET** — Read-only same-origin extension implemented at `codebase/frontend/operator/index.html` with Home, Decisions, Work, System views and Evidence drawer (`operator.js`, `operator.css`); registered via `codebase/frontend/plugins/operator_console.json` (no `start` process) and manifest appears in `/api/plugins` with `autoStart: false`.
- **ORG-02-2 MET** — Reuses existing FastAPI static serving, extension-bar iframe host, `require_auth` JWT helper and `pie_jwt` token pattern; no new app/auth/build/server/store. Minimal shell tweak hides Restart/Stop for static no-process manifests in `codebase/frontend/index.html`.
- **ORG-02-3 MET** — One persistence path preserved: no new DB/table/JSON/markdown store; read-only GET endpoints compose existing docs on request; UI has no code/canonical-doc editing or mutation controls.
- **ORG-02-4 MET** — Read-only slice exposes no action/mutation controls; POST returns 405 (tested). Actions remain in existing approval inbox link; action slice and canonical persistence design remain separately gated.
- **ORG-02-5 MET** — Every card/claim returns `source_path`, evidence label and source freshness metadata (`operator_docs.py`); missing/unknown/stale states are explicit; evidence reads use allowlisted roots (`generated_reports`, `system_devpt_reports`, `organism_architecture`, `pie_development_intelligence`) with traversal/outside-path rejection.
- **ORG-02-6 MET** — `GET /api/operator/{home,decisions,work,system,evidence}` all require auth; unauthenticated requests return 401 (tested); no secrets/live-store access; invalids return 400; missing evidence returns `ok:false` error without fabricated data.
- **ORG-02-7 MET** — Metrics return open backlog proposals (16), human-owner count, pending canonical decisions (`D8`, `D9`), proposed coordination decisions, gaps recorded (24), stale/missing source list, explicit unknown decision latency/overdue notes, and handout completion counts; code-to-doc ratio absent (tested).
- **ORG-02-8 MET** — Source mapping implemented over `state_brief.json`, `NEXT_TURN.md`, `decisions.json`, `PLAN_STATE.md`, `ci_local_run.json`, decision backlog, gaps, architecture map, ownership register and decision register; economy approvals stay on existing `/approvals.html`/`/api/economy/approvals` link with no copied store and no invented architecture decision storage.
- **ORG-02-9 MET** — Scope validation: only implementation/docs/tests added for console plus frontend README/status docs; no canonical `PLAN_STATE.md`, `decisions.json`, finalized blueprint/roadmap, Batch 10/H-series files or live stores modified.
- **ORG-02-10 MET** — Completion report documents evidence, open decisions, suggested canonical updates not applied and gated stop conditions.

Inputs inspected (date/freshness): `generated_reports/state_brief.json` (2026-12-15T12:52:38+00:00, commit `c088690`, fresh), `NEXT_TURN.md`, `decisions.json`, `PLAN_STATE.md`, `ci_local_run.json` (2026-12-15T12:51:07+00:00, full pass), four ORG-01 registers, `DECISION_REGISTER.md`, existing frontend plugin/approval code. Inputs remain untouched by console requests (hash check in test).

Validation: `conda run -n myenv python -m pytest tests/test_operator_console.py` → 7 passed (auth, home brief/unknowns, manifest/page/static assets served, decisions/register/canonical separation, work/system views, evidence allowlist/missing states, no-write hash check); `node --check codebase/frontend/operator/operator.js` → ok; endpoint smoke counts: architecture map 32, ownership modules 17, gaps 24, decision backlog 16, decision cards 49 (16 backlog + 8 coordination + 25 canonical), handouts 68 (62 complete/5 partial/1 other). No browser/Playwright/frontend tests run.

Suggested canonical doc updates (not applied): add ORG-01/ORG-02 read-only implementation status to canonical `PLAN_STATE.md` if authorized; action-stream status/decision update after human approves canonical architecture/coordination persistence design; any docs drift cleanup remains `ORG-D16`. Docs updated: `organism_architecture/{ORG_01_phase0_architecture_reconciliation,ORG_02_operator_console_design,README}.md`, `pie_development_intelligence/{state/NEXT_TURN,governance/DECISION_REGISTER}.md`, `system_devpt_reports/frontend/README.md`.

Open items: action slice not authorized; canonical action persistence and whether token-entry auth is sufficient for deployed operator use need human approval; Phase 1+ roadmap work remains separately gated; ORG-01 backlog decisions `ORG-D01`–`ORG-D16` remain pending human disposition.

### ORG-02 — Human gate — 2026-12-15
- ORG-01 Phase 0 readiness gate: ACCEPTED (user instruction 2026-12-15).
- Read-only Operator Console slice: authorized and implemented/smoke-tested 2026-12-15.
- Action slice, canonical architecture/coordination decision persistence, and Phase 1+ roadmap work: NOT authorized; remain gated on explicit human approval and required review.
<!-- END organism_architecture/ORG_02_operator_console_design.md -->

## Product vision

### `system_devpt_reports/vision.md`

- group: Product vision
- bytes: 21312
- lines: 897 of 897
- modified: 2026-10-25T11:53:52+00:00 (stale, 1241.26h old)
- sha256: `e0b780e5eb1c2c2c6b16722cb52ae01f55c4ae492f1011f8555dc3c2104765f1`

<!-- BEGIN system_devpt_reports/vision.md -->
# 🧠 Agent_Unit_PIE

> **Level 2 — vision & engine catalog.** This is the original project vision, kept for intent and engine-level detail. **Start at `00_README_master.md` (Level 0)** for operating truth: maturity marks (✅/🟡/⬜/❓), master loops, the PIE↔FireFlow contract, invariants and the state snapshot. Where the two disagree, the Level-0 doc and the code win; the few stale claims here are corrected inline (DOC-03).

## Universal Unit Pattern Intelligence Engine (PIE) 

### Human-in-Loop Argument Intelligence System 
### A filesystem-backed LLM-powered Pattern Intelligence System.
### A Self-Evolving Intelligence Operating System

# 🔮 Core Vision

Agent_Unit_PIE is about **Building Persistent Machine Cognition** that builds **A Recursive World Modeling Infrastructure** which continuously:

```text
observe reality
understanding systems
compress knowledge
finds hidden patterns
extract meaning
modeling reality
simulate future possibilities
generates strategies
optimizes systems
recursively evolve understanding
improves itself
improving civilizations
augmenting human intelligence
```

while maintaining:

* temporal awareness
* causal understanding
* hierarchical memory
* multi-domain reasoning
* adaptive compression
* persistent cognition

across all scales of systems and across every type of unit:

* humans
* codebases
* software projects
* organizations
* companies
* cities
* states
* countries
* markets
* ecosystems
* civilizations
* AI societies
* knowledge systems

The project aims to build persistent evolving world models and digital twins for all kinds of systems.The system transforms raw observations into evolving structured knowledgebases using a signal-centric architecture that scales beyond LLM context limits. The final goal of Agent_Unit_PIE is to create system that continuously:

* ingests information
* organizes knowledge
* extracts signals
* discovers patterns
* models reality
* simulates futures
* generates strategies
* improves itself recursively

### 🧩 Fundamental Philosophy

Traditional AI systems are:

```text
query → retrieve → answer
```

Agent_Unit_PIE is designed around:

```text
observation → signal extraction 
→ pattern formation → world modeling 
→ simulation → prediction → refinement
```

The project is fundamentally **Signal-Centric and Pattern-Centric**, NOT document-centric. Documents are evidence sources.

True intelligence emerges from:

* signals
* patterns
* causal chains
* simulations
* hypotheses
* abstractions
* evolving world models

## Key Principles

1. **Signals, not documents** — Everything eventually becomes signal → pattern → hypothesis
2. **Schema-first** — Define structure before building
3. **Self-compressing** — System must recursively compress itself to scale
4. **Modular** — Core kernel + independent domain modules
5. **Evolutionary** — KB evolves from LLM latent prior → evidence-grounded model
6. **Confidence-tracked** — Every claim needs evidence, source, confidence, counterarguments

---

# 🚀 Agent Orchestrator Overview

It is a tool-driven autonomous AI agent designed to :

> Observe → Execute → Learn → Store → Evolve

It is designed to **analyze data, execute code, and persist structured knowledge** using markdown files.

## 📌 Design Principles

* Persistent structured memory via markdown
* Structured knowledge extraction
* Deterministic actions
* File size limits enforced
* Path traversal (`..`) blocked

---

# 🌍 Core Concept: Universal Units

Everything in the system is represented as a **Unit**. A Unit is any entity that has: state, signals, behaviors, relations, patterns, and a timeline.

### Supported Unit Types

| Category | Examples |
|----------|----------|
| Human | body, mind, behavior, psychology |
| Organization | company, agency, institution |
| Geographic | city, state, country, civilization |
| Digital | codebase, server, software project |
| Abstract | stocks, market, economy, policy |
| Society | ideology, religion, social movement |
| Simulated | population agents, digital twins |

All units share a universal schema.

## 🧬 Universal Unit Schema

Every unit may contain:

```python
{
    "unit_id": "user_001",
    "unit_type": "human",
    "subtype": "body | mind | finance | codebase | organization | city | country | sim_agent",
    "created_at": "ISO-8601",
    "identity": {},
    "state": {
      "health": 80,
      "energy": 60,
      "age": 32
    },
    "traits": {},
    "resources": {
      "food": 20,
      "money": 100,
      "energy": 90,
      "knowledge": 30,
      "cpu": 80,
      "trust": 40
    },
    "signals": [],
    "events": [],
    "patterns": [],
    "relations": [],
    "behaviors": [
      "move",
      "consume",
      "trade",
      "reproduce"
    ],
    "beliefs": [],
    "hypotheses": [],
    "metrics": {},
    "subunits": [],
    "timeline": [],
    "memory": {},
    "digital_twin": {},
    "simulations": [],
    "predictions": [],
    "risks": [],
    "strategies": [],
    "health_score": 0.0,
    "improvement_suggestions": []
}
```

This universal abstraction allows the same infrastructure to model:

* a human mind
* a city economy
* a company
* a government
* a stock market
* a software ecosystem

using the same core architecture.

---

# Core Engines

# ⚙️ Kernel

The kernel becomes the true cognitive core.

Responsibilities:

* schema management
* signal processing
* event processing
* pattern management
* memory coordination
* retrieval orchestration
* cognitive compilation
* ontology enforcement

The kernel owns cognition.

All other systems become modules around the kernel.

## Ontology Engine

Defines:

* unit types
* signal types
* pattern types
* relation types
* behavior types
* event types
* hypothesis types
* resource types
* simulation types

The ontology layer prevents chaos as the project scales.

Everything in the project must map to ontology definitions.

## Signal Engine

Converts raw observations into structured signals.

**Universal Signal Format:**
```json
{
  "signal_id": "sig_xxx",
  "unit_id": "unit_xxx",
  "signal_type": "pain|bug_frequency|cpu_spike|...",
  "category": "body|code|devops|economic|...",
  "location": "body_region|file|server|...",
  "intensity": 0-10,
  "timestamp": "ISO8601",
  "metadata": {},
  "source": "conversation|pdf|website|...",
  "confidence": 0.0-1.0,
  "trend": "increasing|decreasing|stable"
}
```

**Signal Extraction Examples:**

| Unit Type | Observation | Signal Generated |
|-----------|-------------|------------------|
| Human Body | "knee hurts after running" | pain, intensity=3, trigger=running |
| Codebase | repeated auth failures | error_frequency, increasing |
| City | newspaper reports | economic_stress, infrastructure_gap |
| Stock | quarterly filing | revenue_growth, debt_pressure |

## Pattern Engine

Detects patterns from signals across temporal, correlation, trend, and structural dimensions.

**Pattern Types:**

| Type | Description | Example |
|------|-------------|---------|
| Temporal | Repeated over time | knee pain every Monday |
| Trend | Increasing/decreasing | bug frequency rising |
| Correlation | A correlates with B | stress → headaches |
| Contradiction | A and not-A both true | contradictory beliefs |
| Structural | Missing data/weak coverage | no test coverage |
| Recursive | Self-reinforcing loops | stress → poor sleep → more stress |

---

## Ingestion Engine

Needed before city/company intelligence. Converts raw data into observations/signals.

Files in `ingestion/`:
* document_ingestor.py
* pdf_ingestor.py
* web_ingestor.py
* news_ingestor.py
* transcript_ingestor.py
* observation_extractor.py

Responsible for ingesting:

```text
PDFs
websites
newspapers
videos
podcasts
maps
annual reports
stock data
government reports
social media
research papers
conversation logs
```

Pipeline:

```text
ingest → extract → structure → timestamp 
→ connect → signal extraction
→ pattern detection → summarization
→ memory update
```

---

# 🧠 Memory Engine - Multi-Layer Cognitive Memory

The project uses **hierarchical self-compressing memory**.
The system is designed specifically to overcome LLM context limitations.

## Self-Compressing Memory (7 Layers)

| Layer | Purpose | Size | LLM Access |
|-------|---------|------|------------|
| 1. Raw Observation | Documents, podcasts, reports | Unlimited | Never direct |
| 2. Signal Memory | Structured observations | Large | Rare |
| 3. Event Memory | Important events only | Medium | Selective |
| 4. Pattern Memory | Detected patterns | Small | Frequent |
| 5. Knowledge Memory | Abstract models | Tiny | Regular |
| 6. Hypothesis Memory | Evolving theories | Very small | When testing |
| 7. Working Memory | Active context | 5-50 KB | Always |

### Layer 1 — Raw Observation Memory

Stores:

* raw documents
* videos
* transcripts
* newspaper archives
* scraped websites
* PDFs
* reports

This layer is archival only.

### Layer 2 — Signal Memory

Stores structured observations.

Example:

```json
{
  "unit": "Lucknow",
  "signal": "population_growth",
  "timestamp": "1985",
  "confidence": 0.82
}
```

### Layer 3 — Event Memory

Stores important events.

Examples:

* elections
* floods
* wars
* market crashes
* infrastructure launches

### Layer 4 — Pattern Memory

Stores discovered patterns.

Examples:

```text
migration rises after drought cycles
rapid urbanization correlates with crime growth
```

### Layer 5 — Abstract Knowledge Memory

Stores compressed mental models.

Example:

```text
Lucknow is a historically administrative and education-centric city with uneven modernization patterns.
```

### Layer 6 — Hypothesis Memory

Stores uncertain evolving ideas.

Example:

```text
River-connected cities show stronger cultural continuity.
```

### Layer 7 — Working Memory

This is the only layer fully loaded into LLM context.

Contains:

* current task
* relevant patterns
* relevant summaries
* active hypotheses
* compressed world models

This architecture allows infinite-scale knowledge while using finite LLM context.

## Cognitive Compilation Pipeline:

The project treats raw knowledge like source code.Raw data is compiled into higher-order cognition.

```text
raw observations → signals → events 
→ relations → patterns → abstractions 
→ compressed_world_models → working_memory_packets
```

## Retrieval Philosophy

The project is NOT vector-first. Vector retrieval alone is insufficient because:

```text
semantic similarity ≠ causal relevance 
≠ temporal relevance ≠ strategic relevance
```

Instead the project uses **Hierarchical Cognitive Retrieval**. Layered retrieval instead of pure vector similarity.Retrieval order:

1. **Unit relevance** — Is this unit relevant?
2. **Relation relevance** — Are units connected?
3. **Temporal relevance** — Is timing relevant?
4. **Pattern relevance** — Are patterns relevant?
5. **Semantic similarity** — Vector comparison (secondary)

**Important:** Vector DB is secondary — NOT primary cognition. Vector databases are optional supporting systems.

## Storage Architecture

| Layer | Technology | Purpose |
|-------|------------|---------|
| Source of Truth | Markdown + JSON | Human-readable, LLM-editable |
| Machine State | Structured JSON | Fast parsing |
| Relations | Graph (internal) | Causality, dependencies |
| Semantic Index | Vector DB (optional) | Discovery only |
| Patterns | Pattern DB | Emergent abstractions |
| Timeline | Time-series | Temporal evolution |

**Small modular files instead of giant documents** — enables structural retrieval.

---

# 🧠 Debate Engine - Argu_God 

ArguGod transforms the agent into a system that:

* Continuously learns from data
* Builds a structured knowledge base
* Improves its reasoning over time

> From execution → to intelligence → to pattern awareness

> **Interactive reasoning + debate + belief tracking system** with:
* 🧠 AI reasoning engine
* ⚖️ Debate simulator
* 📚 Knowledge explorer
* 🧬 Belief evolution tracker 

`Argu_God` is a working debate-graph explorer. It compiles topics into a `graph.json` via an LLM (`llm_compiler.py` → `compile_topic_llm`, rewritten onto the shared orchestrator; the hardcoded absolute paths are gone), renders the graph with Three.js over WebSocket, tracks the user's belief state in a JSON file, detects logical contradictions, and indexes argument nodes in ChromaDB for semantic retrieval. `graph.json` is a **derived view** exported by `engine/topic_store.py`, the single writer — never hand-edit it (DBT-01). The mindmap layer exists only as a schema stub.

Final role **Epistemic Validation Engine** with responsibilities:

* contradiction detection
* counterargument generation
* hypothesis testing
* evidence comparison
* uncertainty analysis
* belief tracking
* perspective exploration
* simulation of alternative viewpoints

The system evolves from simple debate into **Recursive Epistemic Intelligence**

## Key Constraints

* **3 predefined options per question**, plus a custom-text option always added by the frontend (4 total)
* Break complex reasoning into multiple steps
* Never overwrite user history
* Maintain separation:

  * LLM knowledge
  * Human beliefs

## System Evolution

The system evolves from:

```
Static Knowledge → Interactive Debate → Belief Tracking → Adaptive Intelligence
```

---

# 🧬 Behavioral Intelligence Engine

Builds and Tracks **Human Behavior Maps** including:
- speech patterns, decision patterns, emotional cycles
- social tendencies, conflict tendencies, learning style
- belief evolution, risk behavior, goal persistence
- habits, motivation patterns, productivity trends

The system continuously updates behavioral models during interaction.

## Soft Sciences Layer

The system may include:

* astrology
* numerology
* palmistry
* symbolic archetype systems

These are NEVER treated as truth.Instead they are treated as **Hypothesis Systems**

Cross-references behavior maps with astrology/soft science hypotheses:

```json
{
  "hypothesis_system": "vedic_astrology",
  "claim": "mars_in_1st_house_correlates_with_assertiveness",
  "confidence": 0.31,
  "supporting_cases": 154,
  "contradicting_cases": 93
}
```

The system continuously compares symbolic claims against observed behavior maps.

## Hypothesis Engine

The system automatically generates and tests hypotheses:

```json
{
  "hypothesis": "Cities near river systems maintain stronger cultural continuity",
  "evidence_count": 45,
  "contradiction_count": 12,
  "confidence": 0.65,
  "test_results": []
}
```

```text
* transport stress increases political polarization
* sleep deprivation increases impulsive investing behavior
```

The system then:

* searches evidence
* finds contradictions
* updates confidence
* refines models

This creates **evolving machine-assisted scientific reasoning**.

---

# 🌍 Digital Twin Engine

Digital twins are continuously evolving synthetic models of real systems units.

### Human Twin: 
Tracks behavior, speech, beliefs, habits, psychology, health, astrology, social patterns, decision trends, finances, goals, learning patterns

### Company Twin:
Tracks revenue, org structure, capital allocation, risk, market position, leadership behavior

## 🗺️ Spatial Intelligence Engine

Responsible for:

* geographic understanding
* district mapping
* infrastructure graphs
* transport flow analysis
* land use modeling
* spatial clustering
* economic geography
* urban evolution analysis

The spatial engine allows the system to build **spatially aware digital twins**.

### City Twin: 
Tracks economy, population, migration, crime, infrastructure, culture, transport, spatial patterns, historical events, politics, capital flow, environment patterns

The system should be able to ingest:

* newspapers
* GIS data
* maps APIs
* satellite data
* reports
* public budgets

and generate evolving city models.

### Country Twin: 
Tracks GDP dynamics, trade flows, governance systems, public spending, infrastructure, innovation systems, corruption patterns, capital allocation, demographic changes, market activity

# 🧠 Simulation Engine

**`popula_dyn`** is a fully working Mesa-inspired agricultural ABM. It has a clean model/agent/grid separation, a FastAPI + WebSocket game server, real-time PixiJS rendering, and a good data-collection layer.

The simulation engine evolves from a civilization simulator into **Universal Emergent Simulation Infrastructure**

The simulation engine models:

* humans
* organizations
* economies
* markets
* supply chains
* governments
* ecosystems
* AI societies
* civilizations

using:

* unit schemas
* behaviors
* resources
* events
* signals
* relations
* environments

## 🔄 Simulation Philosophy

Simulation is based on:
resource flows + signal propagation + behavioral interaction + emergent dynamics

NOT hardcoded civilization roles.

## 🧩 Modular Behavior System

Behaviors are composable modules.

```text
move
consume
trade
cooperate
compete
learn
heal
optimize
produce
invest
coordinate
```

Units dynamically attach behaviors.This enables universal simulation.

# 📈 Economic Intelligence Engine

| Component | Purpose |
|-----------|---------|
| capital_flow_engine | Track fund movements, detect anomalies |
| opportunity_engine | Find underserved sectors, high-leverage industries |
| corruption_engine | Detect abnormal routing, budget mismatches |
| gdp_engine | Model productivity, bottleneck detection |
| investment_engine | Personal advisor, wealth generation |

## 💰 Personal Wealth Intelligence

The project should act as a **Strategic Economic Advisor**
using:

* behavioral models
* mindmaps
* psychology
* risk profile
* skills
* economic data
* market trends
* simulation outputs

to suggest:

* business opportunities
* investment strategies
* wealth pathways
* high-leverage domains
* company creation ideas
* career strategies

## 🏛️ Corruption and Public Flow Analysis

The project aims to model:

```text
public budgets
→ departments
→ contractors
→ subcontractors
→ outcomes
```

and detect:

* anomalies
* inefficiencies
* leakage
* suspicious fund routing
* procurement irregularities
* capital concentration patterns

The goal is **civilization optimization through systemic transparency**.

---

## 📊 Stock Market Intelligence

Stocks become units.

Each stock tracks:

* financials
* market signals
* leadership changes
* capital allocation
* sector relations
* macroeconomic exposure
* historical patterns
* behavioral market trends

The system should:

* analyze historical stock behavior
* simulate market dynamics
* discover hidden patterns
* identify opportunities
* generate investment hypotheses


# 🧠 Pattern Intelligence Engine

This becomes the true heart of the system.

The project continuously extracts:

* behavioral patterns
* economic patterns
* social patterns
* organizational patterns
* political patterns
* market patterns
* spatial patterns
* psychological patterns
* civilizational patterns

Patterns become first-class entities in the system.

# 🌐 Global Knowledge Base

The system maintains:

* local unit knowledge bases
* global pattern repositories
* cross-domain causal graphs
* temporal knowledge evolution

The knowledge base is:

* hierarchical
* recursive
* temporal
* evolving
* self-organizing

##  Self-Evolving Intelligence

The project is intended to evolve itself over time using **Self-Evolution Mechanisms**:

### 1. Self-Summarization
1000 observations → 100 signals → 20 patterns → 5 mental models

### 2. Self-Reorganization
The system restructures its own knowledge hierarchy as patterns emerge.

### 3. Self-Hypothesis Generation
The system creates new hypotheses automatically.

### 4. Self-Contradiction Detection
The system continuously audits itself.

### 5. Self-Prioritization
The system decides:

* what matters
* what is noise
* what should be compressed
* what should be archived

---

# 🧱 Core Design Principles

### 1. Ontology First: 
All systems must map to explicit ontology definitions.

### 2. Signal-Centric Architecture
Signals and patterns are primary.Documents are secondary.

### 3. Hierarchical Memory
Infinite knowledge through recursive compression.

### 4. Self-Compression
The system continuously summarizes and restructures itself.

### 5. Temporal Awareness
All knowledge is time-aware.

### 6. Confidence Tracking
Every claim should track:

* evidence
* confidence
* uncertainty
* contradictions
* source chains

### 7. Modular Cognition
Every engine is modular and composable.

### 8. Human-in-the-Loop Intelligence
The system augments human reasoning.
It is about **Improving how humans think.**
It does not replace human judgment.

---

# ⚠️ Important Constraints

The project intentionally avoids:

* giant monolithic memory files
* vector-only cognition
* hardcoded domain assumptions
* static knowledge systems
* fully autonomous uncontrolled agents

The project prioritizes:

* structured cognition
* explainability
* compression
* ontology consistency
* recursive refinement
* modular intelligence

Limitations:

* No parallel execution
* Basic contradiction logic
* Limited reasoning depth
* Requires clean graph data

---
<!-- END system_devpt_reports/vision.md -->

## Current state for next-batch planning

### `pie_development_intelligence/state/PROJECT_STATE.md`

- group: Current state for next-batch planning
- bytes: 1064
- lines: 20 of 20
- modified: 2026-12-15T12:45:32+00:00 (fresh, 16.4h old)
- sha256: `52a7306a5095c8f63673ff74b8961f3b82fcef97432ccdd9a034137bcced7f9d`

<!-- BEGIN pie_development_intelligence/state/PROJECT_STATE.md -->
# Project State (Index)

This file is an index, not a second source of truth.

- Current approved snapshot: `snapshots/PIE_SNAPSHOT_001.md`
- Canonical living handout state: `system_devpt_reports/sim_twn/PLAN_STATE.md`
- Generated measured state: `generated_reports/state_brief.md`
- Decisions: `system_devpt_reports/sim_twn/decisions.json`
- Rules/guards: `system_devpt_reports/sim_twn/rules_registry.json`
- Latest iteration log: `system_devpt_reports/04_iteration_log.md`
- Completion reports: `system_devpt_reports/sim_twn/Handouts_completion_review/`
- Module descriptors/status: `codebase/modules/<m>/module.json` and module docs

Snapshot rules:
1. All agents receive the same approved snapshot version.
2. Agents do not edit canonical snapshots; proposals stay proposals.
3. Update snapshot only after processing implementation reports/approved decisions.
4. Historical snapshots remain immutable.
5. Snapshot summarizes current state and recent history; relevant module READMEs
   and architecture docs remain authoritative supplements, not replacements.
<!-- END pie_development_intelligence/state/PROJECT_STATE.md -->

### `pie_development_intelligence/state/NEXT_TURN.md`

- group: Current state for next-batch planning
- bytes: 1947
- lines: 33 of 33
- modified: 2026-12-15T15:17:41+00:00 (fresh, 13.87h old)
- sha256: `70027b3e40ab4a9c70d41a6eb490c2308aa515195d76375d6237e4fd1ee3a246`

<!-- BEGIN pie_development_intelligence/state/NEXT_TURN.md -->
# Next Turn

## Current planning status (2026-12-15)
- `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md` are
  FINAL as shared architecture references; roadmap phases remain
  Proposed/Exploratory; implementation authorization is limited to the
  read-only ORG-02 slice below.
- ORG-01 Phase 0 baseline ACCEPTED at the human readiness gate (instruction:
  "ORG-1 approved. Start implementation"); four baseline registers
  (`architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`,
  `decision_backlog.md`) accepted; decisions `ORG-D01`–`ORG-D16` still await
  human disposition.
- ORG-02 read-only Operator Console slice IMPLEMENTED & smoke-tested
  (2026-12-15): existing frontend extension `/operator/` +
  `plugins/operator_console.json` + authenticated read-only `/api/operator/*`
  endpoints over canonical docs; 7 smoke tests passed; no new store.
- Action slice NOT authorized; canonical architecture/coordination action
  persistence remains undecided. No Gemini/Claude review performed; Batch 10 /
  H-series is separate (H86 complete per canonical `PLAN_STATE.md`; do not
  touch Batch 10 files).

## Next steps
1. Human review of the read-only console evidence; decide canonical
   architecture/coordination action persistence (extend existing approval
   mechanism vs keep read-only) before any action slice design.
2. Human disposition of `decision_backlog.md` items `ORG-D01`–`ORG-D16`
   (including docs-drift cleanup `ORG-D16`); canonical `PLAN_STATE.md`,
   `decisions.json`, blueprint/roadmap edits require explicit authorization.
3. Action slice requires approved persistence/auth design, high-risk review,
   confirmation/audit smoke tests and recovery plan; never add UI-owned stores
   or let the browser write code/canonical docs.
4. Phase 1+ roadmap work remains separately gated; no new module/engine without
   mapped gap, alternatives and an approved handout/readiness gate.
<!-- END pie_development_intelligence/state/NEXT_TURN.md -->

### `pie_development_intelligence/state/OPEN_ISSUES.md`

- group: Current state for next-batch planning
- bytes: 929
- lines: 16 of 16
- modified: 2026-12-15T12:45:32+00:00 (fresh, 16.4h old)
- sha256: `e9dc000eb1deecf2b6b0fb9a562c8dea48ed5c8de599ca36bc6b10ce8c46a3e9`

<!-- BEGIN pie_development_intelligence/state/OPEN_ISSUES.md -->
# Open Issues (Coordination Index)

Operational issues remain canonical in State Brief / PLAN_STATE / decisions.json.
Known human gates currently surfaced by state hydration:
- H42 FireFlow outreach-policy document citation correction (external repo path).
- H57 pre-migration snapshot loss acknowledgement (ACCEPTED_MISSING expiry 2027-06-15).
- HA26 `human_inputs.json` human-owned input (S1).
- Healthcheck notes: backup sets stale, OFF_MACHINE UNSATISFIED (D1 deferred).

Coordination issues (process/templates/packet gaps) are appended below and
closed with a named check or decision reference.

| ID | Issue | Owner | Status | Note |
|---|---|---|---|---|
| MAD-I01 | Stage 2 scripts not yet built (validation, ingest, packet, snapshot) | Council | PLANNED | Build after Stage 1 validation |
| MAD-I02 | H40–H85 registry seed automated generation pending | Council | PLANNED | Manual registry view points to PLAN_STATE |
<!-- END pie_development_intelligence/state/OPEN_ISSUES.md -->

### `pie_development_intelligence/state/CONFLICT_REGISTER.md`

- group: Current state for next-batch planning
- bytes: 589
- lines: 13 of 13
- modified: 2026-12-15T12:45:32+00:00 (fresh, 16.4h old)
- sha256: `24bd47c34ddb977b860bb9237d4d504f954b95614632c1522e8f6401ca7d82b5`

<!-- BEGIN pie_development_intelligence/state/CONFLICT_REGISTER.md -->
# Conflict Register

Use this register when agents disagree or when proposals conflict. Do not
resolve by majority vote; human decides after evidence, targeted verification or
additional review.

| ID | Question/conflict | Affected IDs | Agent positions (evidence) | Status | Human decision / conditions to revisit |
|---|---|---|---|---|---|
| — | none recorded yet | — | — | — | — |

Format for positions: `AGENT: proposal — reasoning/evidence/confidence`.
Statuses: `OPEN`, `NEEDS_EVIDENCE`, `DECIDED`, `WITHDRAWN`, `SUPERSEDED`.
Preserve rejected alternatives and reasons.
<!-- END pie_development_intelligence/state/CONFLICT_REGISTER.md -->

### `pie_development_intelligence/state/HANDOUT_REGISTRY.md`

- group: Current state for next-batch planning
- bytes: 1140
- lines: 22 of 22
- modified: 2026-12-15T12:45:32+00:00 (fresh, 16.4h old)
- sha256: `a368b39d68633f5e8185bd5a04544b80edc7708c6d62ff4ae0179218f410d33d`

<!-- BEGIN pie_development_intelligence/state/HANDOUT_REGISTRY.md -->
# Handout Registry (Coordination View)

Authoritative existing history: `system_devpt_reports/sim_twn/PLAN_STATE.md`
(H01–H85 ledger), `Handouts_completion_review/` (batch reports), and
`pie_batch*/` handout files. Last completed: H85 (Batch 10). Next proposed: H86
(Batch 10, awaiting human approval).

This coordination registry tracks rotating-council artifacts. Stage 1 seeds
rows manually; Stage 2 adds a validator/ingest script. Do not duplicate full
PLAN_STATE rows here.

| ID | Author | Prefix | Snapshot | Status | Risk | Dependencies | Reviews/CRs | Evidence/Report |
|---|---|---|---|---|---|---|---|---|
| H40–H85 | Claude | H | legacy | complete (see PLAN_STATE) | varied | — | historical | batch reports |
| H86 | Claude | H | PIE_SNAPSHOT_001 | PROPOSED (awaiting human approval) | TBD | H85 | — | pending |

New artifact naming:
- Handouts: `handouts/<PREFIX>/<ID>_<slug>.md`
- Reviews: `reviews/<PREFIX>/<PREFIX>-REVIEW-<n>.md`
- Change requests: `change_requests/<PREFIX>/<PREFIX>-CR<n>.md`
- Completion reports: `completion_reports/CR<start-end>.md`
- Agent assessments/checkpoints: `agent_assessments/<agent>/`
<!-- END pie_development_intelligence/state/HANDOUT_REGISTRY.md -->

### `generated_reports/state_brief.md`

- group: Current state for next-batch planning
- bytes: 22575
- lines: 174 of 174
- modified: 2026-12-16T03:34:54+00:00 (fresh, 1.58h old)
- sha256: `9191b687de81409e6cbc4261170b8d31de9fbeb694e48d1dd33b0b47fcef9555`

<!-- BEGIN generated_reports/state_brief.md -->
# Measured State Brief

> Generated by `scripts/dev/state_brief.py` — do not hand-edit.
> Generated `2026-12-16T03:34:54+00:00` · commit `c088690` · branch `main`

## Unknowns (unmeasured — never zero/OK)

| Section | Key | Reason | Source |
|---|---|---|---|
| revenue | preflight | RuntimeError: no stored preflight snapshot (run GET /api/outreach/preflight) | fireflow.db:outreach_policy.last_preflight_snapshot |

## Revenue

| Key | Value | Source | Measured |
|---|---|---|---|
| funnel_stages | {"prospects": 20, "researched": 20, "contacted": null, "responses": null, "proposals": null, "pilots": null, "won": null, "revenue": 0, "cost": 0, "margin": 0, "meetings": null} | economy.db:funnel_report.build | 2026-12-16T03:34:16+00:00 |
| funnel_origin | {"prospects": {"system": 20, "manual": null}, "researched": {"system": 20, "manual": null}, "contacted": {"system": null, "manual": 0}, "responses": {"system": null, "manual": 0}, "proposals": {"system": null, "manual": 0}, "pilots": {"system": null, "manual": 0}, "won": {"system": null, "manual": 0}, "revenue": {"syst… | economy.db:funnel_report.build | 2026-12-16T03:34:16+00:00 |
| time_to_first_revenue | {"days": null, "status": "pending", "reason": "no contact recorded yet", "origins": {"contact": "system", "payment": "system"}} | economy.db:funnel_report.build | 2026-12-16T03:34:16+00:00 |
| missing_stages | ["contacted", "responses", "proposals", "pilots", "won"] | economy.db:funnel_report.build | 2026-12-16T03:34:16+00:00 |
| fireflow_connected | false | economy.db:funnel_report.build | 2026-12-16T03:34:16+00:00 |
| provenance_mix | {"total": 20, "by_source": {"press": 14, "marketplace": 2, "directory": 4}} | economy.db:prospects | 2026-12-16T03:34:16+00:00 |
| approvals | {"total": 0, "pending": 0} | economy.db:approvals | 2026-12-16T03:34:16+00:00 |
| outreach_mode | sink | env OUTREACH_MODE (default sink) | 2026-12-16T03:34:16+00:00 |
| preflight | **unknown**: RuntimeError: no stored preflight snapshot (run GET /api/outreach/preflight) | fireflow.db:outreach_policy.last_preflight_snapshot | 2026-12-16T03:34:16+00:00 |

## Kernel

| Key | Value | Source | Measured |
|---|---|---|---|
| registry_counts | {"ACTIVE": 28, "PARTIALLY_ACTIVE": 30, "DORMANT": 19, "EXPERIMENTAL": 0, "DEPRECATED": 11} | kernel.doctor.build_report | 2026-12-16T03:34:30+00:00 |
| doctor_warnings | ["OFF_MACHINE: UNSATISFIED — D1 deferred (git copies are public/stale, not a backup)", "backup stale: data set age=67.2h > 26.0h", "backup stale: workspace set age=67.2h > 26.0h", "backup stale: fireflow set age=67.2h > 26.0h"] | kernel.doctor.build_report | 2026-12-16T03:34:30+00:00 |
| db_integrity | ok | kernel.doctor.build_report | 2026-12-16T03:34:30+00:00 |
| embedding | {"status": "available", "dim": 384, "fallbacks": 0} | kernel.doctor.build_report | 2026-12-16T03:34:30+00:00 |
| fallback_counters | {"counts": {}, "reasons": {}, "total": 0, "jaccard_fallbacks": 0, "embedding_failed": false} | kernel.doctor.build_report | 2026-12-16T03:34:30+00:00 |
| eval_harness | {"passed": 6, "total": 6, "failed": []} | development.eval_harness.run_all | 2026-12-16T03:34:30+00:00 |
| smoke | {"status": "pass", "rc": 0, "duration_s": 6.2, "summary": "15 passed; ic node removed: argu__smoke_k_ClaimB \| [2026-12-16 09:03:24] [INFO] [agent_unit_pie.semantic_memory] Semantic edge removed: edge_supersedes_RefineB_RefineA \| [2026-12-16 09:03:24] [INFO] [agent_unit_pie.semantic_memory] Semantic node removed: argu… | ci_local_run.json:kernel smoke | 2026-12-16T03:34:30+00:00 |

## Ops

| Key | Value | Source | Measured |
|---|---|---|---|
| store_coverage | {"ok": true, "coverage_pct": 100.0, "gaps": ["data/orchestrator.db: covered by daily backup runs since H66 (2026-12-12 manifest includes it); off-machine copies UNSATISFIED (D1 deferred)", "external:fireflow/backend/database/reddit_clone.db: off-machine copies UNSATISFIED (D1 deferred)", "data/economy/provenance.json: … | scripts/ops/store_coverage.py --check | 2026-12-16T03:34:31+00:00 |
| backup | {"outdir": "/home/manigupt/Hello/Agentic_Unit_PIE/data/backups", "exists": true, "manifest": "20261213T082110Z-manifest.json", "age_hours": 67.2, "stale": true, "files": 13, "off_machine": "UNSATISFIED (D1 deferred — no BACKUP_REMOTE configured; git copies are not backups)", "fireflow": {"status": "ok", "kind": "firefl… | kernel.durability.report | 2026-12-16T03:34:31+00:00 |
| integrity | {"data/bhav_copy.db": true, "data/city_layer.db": true, "data/country_accounts.db": true, "data/economy.db": true, "data/kernel.db": true, "data/market.db": true, "data/orchestrator.db": true, "data/planner.db": true, "data/test_viewer.db": true, "data/logs/agent_audit.db": true, "data/logs/agent_sessions.db": true, "d… | kernel.durability.report | 2026-12-16T03:34:31+00:00 |
| missing_stores | [] | kernel.durability.report | 2026-12-16T03:34:31+00:00 |
| durability_issues | ["OFF_MACHINE: UNSATISFIED — D1 deferred (git copies are public/stale, not a backup)", "backup stale: data set age=67.2h > 26.0h", "backup stale: workspace set age=67.2h > 26.0h", "backup stale: fireflow set age=67.2h > 26.0h"] | kernel.durability.report | 2026-12-16T03:34:31+00:00 |
| ci | {"overall": "pass", "commit": "c088690", "recorded_at": "2026-12-16T03:33:25+00:00", "steps": 19, "failed": [], "skipped": []} | ci_local_run.json | 2026-12-16T03:34:31+00:00 |
| freeze_guard | {"status": "ok", "changed": [], "missing": [], "extra": ["codebase/modules/digital_twins/module.json"]} | scripts/ops/freeze_manifest.py:check | 2026-12-16T03:34:31+00:00 |
| audit_chain | {"approvals": {"status": "ok", "rows": 0, "linked": 0, "legacy_unlinked": 0, "broken": 0, "missing": 0}, "pilot_events": {"status": "ok", "rows": 0, "linked": 0, "legacy_unlinked": 0, "broken": 0, "missing": 0}} | economy.db:integrity_chain (H77) | 2026-12-16T03:34:31+00:00 |
| healthcheck | {"rc": 1, "paths": {"pie_root": "/home/manigupt/Hello/Agentic_Unit_PIE", "codebase": "/home/manigupt/Hello/Agentic_Unit_PIE/codebase", "data": "/home/manigupt/Hello/Agentic_Unit_PIE/data", "fireflow": "/home/manigupt/Hello/reddit-clone", "fireflow_db": "/home/manigupt/Hello/reddit-clone/backend/database/reddit_clone.db… | scripts/ops/healthcheck.py --json | 2026-12-16T03:34:38+00:00 |

## Security

| Key | Value | Source | Measured |
|---|---|---|---|
| secret_scan | {"status": "pass", "rc": 0, "duration_s": 1.5, "summary": "0 hit(s); files_scanned=2329", "recorded_at": "2026-12-16T03:33:25+00:00"} | ci_local_run.json:secret scan | 2026-12-16T03:34:38+00:00 |
| containment_guard | {"status": "pass", "rc": 0, "duration_s": 1.4, "summary": "5 skipped; commit guard [tracked]: 1717 checked, 0 blocked, 5 skipped (max 262144 B / 500 LOC)", "recorded_at": "2026-12-16T03:33:25+00:00"} | ci_local_run.json:containment | 2026-12-16T03:34:38+00:00 |
| path_check | {"status": "pass", "rc": 0, "duration_s": 0.0, "summary": "no personal paths", "recorded_at": "2026-12-16T03:33:25+00:00"} | ci_local_run.json:path check | 2026-12-16T03:34:38+00:00 |
| auth_mode | jwt | process env AGENT_SKIP_AUTH | 2026-12-16T03:34:38+00:00 |
| dependency_audit | {"schema": "ff_audit/1", "measured_at": "2026-12-14", "npm": "11.21.3", "backend_before": {"critical": 3, "high": 20, "moderate": 24, "low": 3, "total": 50}, "backend": {"critical": 1, "high": 3, "moderate": 20, "low": 2, "total": 26}, "frontend_before": {"critical": 3, "high": 18, "moderate": 27, "low": 2, "total": 50… | ff_audit_summary.json | 2026-12-16T03:34:38+00:00 |
| ff_accepted_risks | {"measured_at": "2026-12-14", "entries": 49, "by_severity": {"moderate": 39, "low": 2, "high": 7, "critical": 1}, "prod_critical": ["backend:tar"], "oldest_expiry": "2027-01-14"} | fireflow_accepted_risks.json (SEC-01) | 2026-12-16T03:34:38+00:00 |
| accepted_risks | [{"risk": "off-machine backup unsatisfied", "state": "DEFERRED", "owner": "human", "date": "2026-12-06"}, {"risk": "public git remote (history retained)", "state": "answered", "owner": "human", "date": "2026-12-06"}] | decisions.json | 2026-12-16T03:34:38+00:00 |

## Tests

| Key | Value | Source | Measured |
|---|---|---|---|
| suites | {"durability self-test (H40 A2/A3/A4)": {"status": "pass", "rc": 0, "counts": {"passed": 8}, "summary": "8 passed; ........                                                                 [100%] \| 8 passed in 6.92s"}, "fast tier (core sim guard suite)": {"status": "pass", "rc": 0, "counts": {}, "summary": "cached fing… | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| not_run_this_cycle | [] | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| tier | full | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| full_tier_present | true | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| record_age_days | 0.0 | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| stale_warning | null | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| slow_tier | {"status": "ok", "last_run": "2026-12-14T15:37:49.991195+00:00", "age_days": 1.5, "counts": {"failed": 0, "passed": 71, "skipped": 0, "errors": 0}, "overall": "pass"} | ci_slow_run.json (H80) | 2026-12-16T03:34:38+00:00 |
| fireflow_ci | {"status": "pass", "rc": 0, "counts": {"passed": 87}, "summary": "jest 87 passed/27 suites; bun 42 pass; 27 passed; (pass) SMTP blocks a remote host without the explicit opt-in [0.14ms] \| (pass) rendered message carries identity, postal address and unsubscribe [0.09ms] \|  42 pass \|  0 fail \|  188 expect() calls \| … | ci_local_run.json | 2026-12-16T03:34:38+00:00 |
| fireflow_legacy_suites | {"schema": "ff_suite_result/1", "measured_at": "2026-12-08", "runner": "npm test (jest) under Node v26.14.0 LTS", "suites_total": 26, "suites_pass": 26, "suites_fail": 0, "tests_total": 84, "tests_pass": 84, "tests_fail": 0, "failing": [], "classification": "green: 25 legacy suites plus the H48 digest suite (lib/digest… | ff_suite_result.json | 2026-12-16T03:34:38+00:00 |
| recorded_at | 2026-12-16T03:33:25+00:00 | ci_local_run.json | 2026-12-16T03:34:38+00:00 |

## Docs

| Key | Value | Source | Measured |
|---|---|---|---|
| doc_parity | {"cards": 16, "pass": 10, "verify": 6, "fail": 0, "anchors": 355, "resolved": 355} | scripts/dev/doc_parity_gate.py:collect | 2026-12-16T03:34:39+00:00 |
| failing_modules | [] | scripts/dev/doc_parity_gate.py:collect | 2026-12-16T03:34:39+00:00 |
| stale_doc_scan | {"stale": [], "current": 9, "unmapped": [], "classes": {"generated": 1, "hybrid": 8, "narrative": 0}} | filesystem:status stamps vs code mtime | 2026-12-16T03:34:39+00:00 |
| open_silent_fallbacks | [] | silent_fallbacks.md | 2026-12-16T03:34:39+00:00 |
| must_be_true_ledger | {"rows": 12, "by_status": {"DERIVED": 8, "UNSOURCED": 1, "NOT AVAILABLE": 3}, "by_tier": {"MECHANISTIC_SCENARIO": 10, "UNSOURCED": 2}, "by_sensitivity": {"fragile": 2, "stable": 7, "unknown": 3}, "by_source_status": {"sourced bound": 1, "sourced": 7, "unsourced": 1, "none": 1, "none for required": 2}, "reconciliation_v… | data/reports/must_be_true_ledger.json | 2026-12-16T03:34:39+00:00 |
| privacy | {"retention_decided": [], "retention_placeholders": 7, "pending_expiries": 0, "pending_by_class": {"prospect_without_contact": 0, "contacted_prospect": 0, "warm_lead": 0, "optout_record": 0, "approvals_audit": 0, "drafts_outbox": 0, "derived_analytics": 0}, "dsar_operations": 0, "last_dsar_at": null} | modules.economy.privacy:brief_summary | 2026-12-16T03:34:39+00:00 |
| deliverable_audit | {"examined": 650, "by_outcome": {"EXISTS": 197, "MOVED": 358, "UNVERIFIABLE": 90, "MISSING": 5}, "by_type": {"FILE": 411, "JOB": 91, "COMMAND": 9, "RULE": 120, "ARTEFACT": 16, "TEST": 1, "MODULE": 2}, "missing_open": [{"ref": "economy_pre_h57_20261210T143142Z.db", "handout": "H57", "severity": "S3", "allow_listed": tru… | data/reports/deliverable_audit.json | 2026-12-16T03:34:39+00:00 |

## Index

| Key | Value | Source | Measured |
|---|---|---|---|
| version | cci-v1.3 | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| coverage | {"coverage_fraction_ind": 0.333, "coverage_fraction_wld": 0.333, "min_indicators_per_pillar": 2, "min_pillars": 3, "pillars": {"civilizational_resilience": {"computed": false, "n_indicators": 1}, "economic_capacity": {"computed": true, "n_indicators": 3}, "energy_and_resources": {"computed": true, "n_indicators": 4}, "… | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| scale_composite_ind | {"cci": 2.41, "computed": true, "coverage_fraction": 0.333, "pillars_used": 3, "weights": {"economic_capacity": 0.3333, "energy_and_resources": 0.3333, "human_productivity": 0.3333}} | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| scale_composite_wld | {"cci": 1.491, "computed": true, "coverage_fraction": 0.333, "pillars_used": 3, "weights": {"economic_capacity": 0.3333, "energy_and_resources": 0.3333, "human_productivity": 0.3333}} | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| v1_reference_ind | {"cci": 2.162, "computed": true, "coverage_fraction": 0.778, "pillars_used": 7, "weights": {"economic_capacity": 0.1429, "energy_and_resources": 0.1429, "human_productivity": 0.1429, "industrial_capacity": 0.1429, "infrastructure": 0.1429, "scientific_capability": 0.1429, "technological_capability": 0.1429}} | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| pace | {"by_window": [{"cci": 2.127, "end": 2015, "pace": 0.0516, "start": 2000}, {"cci": 2.236, "end": 2016, "pace": 0.05158, "start": 2000}, {"cci": 2.353, "end": 2017, "pace": 0.05162, "start": 2000}, {"cci": 2.472, "end": 2018, "pace": 0.05156, "start": 2000}, {"cci": 2.466, "end": 2019, "pace": 0.04865, "start": 2000}, {… | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| versions | [{"admissible": null, "baseline_year": 1990, "cci_ind": 2.446, "cci_wld": 1.692, "coverage_fraction": 0.333, "guardrails": "PARTIAL", "latest_year": 2023, "pillars_used": 3, "retracted": ["WLD composite: world-aggregate cache defect fixed in H49"], "source": "H44 completion report (2026-12-05)", "version": "cci-v0"}, {… | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| classes | 31 | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| guardrails | {"admissible": false, "assessed": 3, "concerns": [{"assessed": true, "effective_breach": false, "id": "mortality", "raw_breach": false}, {"assessed": true, "effective_breach": false, "id": "inequality", "raw_breach": true}, {"assessed": true, "ceiling_pct": 0.0, "diagnostics": ["per_capita", "intensity", "absolute"], "… | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| registry_validation | {"checked": 27, "ok": true, "problems": []} | data/reports/capability_index.json | 2026-12-16T03:34:39+00:00 |
| last_regenerated | 2026-12-12T05:31:48+00:00 | data/reports/capability_index.json:mtime | 2026-12-16T03:34:39+00:00 |

## Cost

| Key | Value | Source | Measured |
|---|---|---|---|
| llm_spend | {"tasks": [{"task_id": "session_local_1797073566428274323", "calls": 62, "tokens": 436119, "inr": 54.8475}, {"task_id": "bench-20261212T154801", "calls": 4, "tokens": 16083, "inr": 2.2587}, {"task_id": "bench-20261212T154644", "calls": 5, "tokens": 15949, "inr": 1.9672}, {"task_id": "bench-20261212T160505", "calls": 5,… | data/logs/llm_cost.db (ro) | 2026-12-16T03:34:39+00:00 |

## Readiness

| Key | Value | Source | Measured |
|---|---|---|---|
| g1 | {"met": 5, "not_met": 3, "unknown": 6, "total": 14, "needs_input": 5, "offers_ready": 3, "offer_skus": ["supplier_discovery_100", "price_collection_50", "catalogue_cleaning_100"], "qc_defined_proposed": true, "human_inputs_outstanding": ["sender_identity", "delivery_capacity", "qc_thresholds", "refund_policy", "accepte… | modules.economy.readiness.compute | 2026-12-16T03:34:39+00:00 |
| scratch_preflight | {"label": "scratch preflight (NOT live; live item stays UNKNOWN)", "ok": false, "failures": 7, "unknowns": 0, "live_unchanged": true, "checked_at": "2026-12-16T03:32:18.161Z", "checks": {"caps": "pass", "dkim": "fail", "dmarc": "fail", "reply_mailbox": "fail", "sender_domain": "fail", "signature_identity": "fail", "spf… | generated_reports/scratch_preflight.json | 2026-12-16T03:34:39+00:00 |
| report | {"ok": true, "runtime_s": 0.35} | system_devpt_reports/sim_twn/rehearsal_result.json | 2026-12-16T03:34:39+00:00 |

## Rehearsal

| Key | Value | Source | Measured |
|---|---|---|---|
| fidelity | {"steps": 32, "cross_process": 0, "stubbed": 15, "in_process": 32} | rehearsal_map.py | 2026-12-16T03:34:39+00:00 |
| cross_process | {"ok": true, "finished_at": "2026-12-10T07:40:38+00:00", "age_days": 5.8, "runtime_s": 2.23, "checks": 26, "passed": 26, "failed": []} | cross_process_result.json | 2026-12-16T03:34:39+00:00 |
| stubs | [{"variant": "platform", "step": "send", "stub": "sink transport", "does_not_prove": "real provider delivery, bounce handling, legal send constraints"}, {"variant": "platform", "step": "reply", "stub": "synthetic reply text", "does_not_prove": "inbound webhook delivery and provider signature checks"}, {"variant": "plat… | rehearsal_map.py | 2026-12-16T03:34:39+00:00 |

## Rules

| Key | Value | Source | Measured |
|---|---|---|---|
| summary | {"rules": 55, "by_status": {"ENFORCED": 47, "PARTIAL": 5, "MANUAL": 3, "BROKEN": 0}, "by_enforcement": {"guard": 20, "import-contract": 2, "manual": 3, "probe": 5, "test": 25}} | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| closures | {"checked": 43, "s1_s2_total": 43, "unverified": 0} | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| burndown | {"verified": 40, "partial": 3, "manual_attested": 0, "failed": 0, "unverified": 0, "total": 43} | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| unverified_closures | [] | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| guards | {"descriptor": [], "unit_new": [], "unit_flagged_baseline": ["ff_inbox", "opportunities", "pilot_events", "pilot_leads", "pilot_optouts", "runner_runs", "tasks", "transactions"]} | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| invariants | {"machines": 7, "deep_last": {"date": "2026-12-10", "result": "pass", "duration_s": 35.3}} | scripts/dev/rules_registry.py:summarize | 2026-12-16T03:34:40+00:00 |
| stamps | {"boundaries": {"runtime_findings": {"fields_known": 5, "fields_total": 5, "pct": 100.0}, "fiscal_runs": {"total": 0, "complete": 0, "pct": null, "historical": 0}, "proposals": {"total": 0, "complete": 0, "pct": null}}, "stamp_sources": {"fee_policy_version": "file", "offer_template_version": "file", "app_commit": "git… | modules.economy.stamp_probe.completeness_probe | 2026-12-16T03:34:40+00:00 |
| units | {"gate_anchors": {"total": 4, "declared": 4, "inferred_needs_review": 0, "undeclared": 0, "pct_declared": 100.0}, "start_state": {"total": 6, "declared": 4, "inferred_needs_review": 2, "undeclared": 0, "pct_declared": 66.7}, "parameters": {"total": 133, "declared": 17, "inferred_needs_review": 102, "undeclared": 14, "p… | ext.units_layer.audit:coverage | 2026-12-16T03:34:40+00:00 |
| jobs | {"counts": {"failed": 3, "succeeded": 25}, "by_type": {"benchmark": {"succeeded": {"n": 6, "cpu_s": 2.63, "wall_s": 2.09}}, "gate-diagnosis": {"succeeded": {"n": 2, "cpu_s": 0.05, "wall_s": 0.42}}, "gates": {"succeeded": {"n": 6, "cpu_s": 128.48, "wall_s": 126.69}}, "raw": {"failed": {"n": 2, "cpu_s": 4.99, "wall_s": 4… | orchestrator.store:accounting | 2026-12-16T03:34:40+00:00 |
| architecture | {"cycles": 3, "intra_edges": 36, "admission": "clean", "ratchet": "clean"} | rules_registry.architecture_ratchet | 2026-12-16T03:34:42+00:00 |

## Mission

| Key | Value | Source | Measured |
|---|---|---|---|
| coverage | {"descriptors": "17/17", "grandfather_gap_modules": 17, "grandfather_gaps_total": 66, "pillars_no_active": ["civilizational_resilience", "energy_and_resources", "human_productivity", "industrial_capacity", "space_capability", "technological_capability"], "readiness": {"economic_capacity": {"confidence": "MEASURED", "av… | scripts/dev/mission_coverage.py:mission_coverage | 2026-12-16T03:34:42+00:00 |

## Safeguards

| Key | Value | Source | Measured |
|---|---|---|---|
| inventory | {"rows": [{"safeguard": "secret_scan_files", "status": "PASS", "evidence": 2330, "minimum": 100, "target_ok": true, "skip_reason": null, "detail": "files scanned (skips applied)"}, {"safeguard": "db_copy_guard_files", "status": "PASS", "evidence": 941, "minimum": 100, "target_ok": true, "skip_reason": null, "detail": "… | scripts/dev/safeguard_audit.py:run_all | 2026-12-16T03:34:54+00:00 |

## Work

| Key | Value | Source | Measured |
|---|---|---|---|
| decisions | {"D1": {"state": "DEFERRED", "decided_at": "2026-12-06"}, "D2": {"state": "DECIDED-SINK-ONLY", "decided_at": "2026-12-13"}, "D3": {"state": "DECIDED", "decided_at": "2026-12-13"}, "D4": {"state": "CONFIRMED", "decided_at": "2026-12-06"}, "D5": {"state": "DECIDED", "decided_at": "2026-12-13"}, "D6": {"state": "APPROVED"… | decisions.json | 2026-12-16T03:34:54+00:00 |
| human_actions | {"HA1": "answered", "HA2": "pending", "HA3": "pending", "HA4": "pending", "HA5": "pending", "HA6": "pending", "HA7": "pending", "HA8": "pending"} | decisions.json | 2026-12-16T03:34:54+00:00 |
| handouts | {"H01": "complete", "H02": "complete", "H03": "complete", "H04": "complete", "H05": "complete", "H06": "complete", "H07": "complete", "H08": "complete", "H09": "complete", "H10": "complete", "H11": "complete (scoped)", "H12": "complete", "H13": "complete", "H14": "complete", "H15": "complete", "H16": "complete (data bl… | PLAN_STATE.md | 2026-12-16T03:34:54+00:00 |

## Batch facts (paste into the next completion report)

```
- Rules (H55): {'ENFORCED': 47, 'PARTIAL': 5, 'MANUAL': 3, 'BROKEN': 0} · closures 43/43 checked · unverified=0 · H56 invariants=7 deep_last={'date': '2026-12-10', 'result': 'pass', 'duration_s': 35.3}
- CI (local): pass · 19 steps · failed=none · skipped=0
- Freeze guard: ok (changed=[])
- Doctor warnings: 4
- Doc parity: 10/16 PASS · FAIL 0
- Open silent fallbacks: 0
- Decisions: D1=DEFERRED, D2=DECIDED-SINK-ONLY, D3=DECIDED, D4=CONFIRMED, D5=DECIDED, D6=APPROVED, D7=RESOLVED, D8=PENDING, D9=OPEN, D10=DECIDED, D11=DECIDED, D14=IMPLEMENTED, QUARANTINE=DECIDED, FF-PATH=DECIDED, FF-DEPS=DECIDED, EMBEDDING=DECIDED, BACKUP-TIMER=DECIDED, COMMIT-PLAN=DECIDED, DORMANT=DECIDED, SD-037=IMPLEMENTED, SD-038=IMPLEMENTED, SD-039=IMPLEMENTED, SD-040=IMPLEMENTED, SD-041=IMPLEMENTED, ADR-H83=PROPOSED
```
<!-- END generated_reports/state_brief.md -->

### `system_devpt_reports/sim_twn/rules_registry.md`

- group: Current state for next-batch planning
- bytes: 14054
- lines: 151 of 151
- modified: 2026-12-14T16:48:13+00:00 (stale, 36.36h old)
- sha256: `c25568f6e2ccb094c31ce2edf44bcc416afe81a3d7518e4912d08d69dba27b8f`

<!-- BEGIN system_devpt_reports/sim_twn/rules_registry.md -->
# Rules Registry (H55) — generated, do not hand-edit

> Curated source: `rules_registry.json` · generator: `scripts/dev/rules_registry.py --write-doc`
> Rules: 53 · by status {'ENFORCED': 45, 'PARTIAL': 5, 'MANUAL': 3, 'BROKEN': 0} · by enforcement {'guard': 18, 'import-contract': 2, 'manual': 3, 'probe': 5, 'test': 25}

## Dependency

- Import Linter 2.17 (BSD-2-Clause), grimp 3.20; Python 3.11.17. Pin recorded in `requirements-dev.txt`.

## Import contracts (Import Linter, `.importlinter`)

4 forbidden contracts KEPT (see CI step). Exception, justified: SIM ext `governance.actions` may import `modules.economy.pie_protocol` (CONTRACT §2 proposal path); economy ledger writers, stock store and agent_core remain forbidden.
Import contracts **cannot see**: HTTP/SQL strings, dynamic `__import__`/importlib, subprocess calls. `tests/test_integration_contract.py` (static string/SQL scan) is retained for those.

## Rules

| ID | Sev | Class | Enforcement | Status | Artifact |
|---|---|---|---|---|---|
| PR-01 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-02 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-03 | S1 | boundary | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-04 | S2 | boundary | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-05 | S1 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| PR-06 | S1 | evidence-tier | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-07 | S1 | data-integrity | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-08 | S2 | evidence-tier | test | ENFORCED | `codebase/modules/model_discovery/registry.py` |
| PR-09 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/simulators/popula_dyn/ext/claim_adapter.py` |
| PR-10 | S1 | boundary | import-contract | ENFORCED | `.importlinter` |
| PR-11 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| PR-12 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| PR-13 | S1 | boundary | guard | ENFORCED | `scripts/ops/secret_scan.py` |
| PR-14 | S1 | boundary | guard | ENFORCED | `scripts/ops/operator_login_guard.py` |
| PR-15 | S2 | data-integrity | test | ENFORCED | `tests/test_h17_integrity.py` |
| PR-16 | S2 | data-integrity | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-17 | S2 | data-integrity | test | ENFORCED | `data/reports/data_use_ledger.json` |
| PR-18 | S2 | data-integrity | test | ENFORCED | `codebase/modules/common/run_store.py` |
| C2-1 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C2-2 | S1 | money | import-contract | ENFORCED | `.importlinter` |
| C2-3 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/data_vault/anchor_guard.py` |
| C2-4 | S1 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C2-5 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C2-6 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C3-1 | S2 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C4-1 | S2 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C5-1 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| C6-1 | S2 | data-integrity | test | ENFORCED | `codebase/modules/data_vault/ids.py` |
| HI-01 | S2 | process | test | ENFORCED | `tests/test_h61_guards.py` |
| HI-02 | S2 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-03 | S3 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-04 | S2 | boundary | test | ENFORCED | `tests/test_store_ownership.py` |
| HI-05 | S3 | process | guard | ENFORCED | `tests/test_h71_guards.py` |
| HI-06 | S1 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| M-01 | S1 | money | probe | PARTIAL | `closure_checks:FIN-01` |
| M-02 | S1 | money | probe | PARTIAL | `closure_checks:FIN-02` |
| M-03 | S1 | outreach | probe | PARTIAL | `closure_checks:REV-06` |
| M-04 | S1 | outreach | test | ENFORCED | `tests/test_h52_pilot_ledger.py` |
| S-01 | S2 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| U-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h58_units.py` |
| ORC-01 | S2 | process | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| ORC-02 | S1 | money | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| DUR-01 | S1 | data-integrity | guard | ENFORCED | `scripts/ops/store_coverage.py` |
| TST-01 | S1 | data-integrity | test | ENFORCED | `tests/conftest.py` |
| TST-02 | S2 | data-integrity | test | ENFORCED | `tests/test_h55_rules_registry.py` |
| SIG-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h66_durability_signals.py` |
| MOD-01 | S2 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| MOD-02 | S2 | doc | test | ENFORCED | `tests/test_h69_mission.py` |
| MOD-03 | S2 | doc | guard | ENFORCED | `tests/test_h72_pillars.py` |
| SEC-01 | S2 | boundary | guard | ENFORCED | `scripts/dev/check_ff_accepted_risks.py` |
| SEC-02 | S2 | boundary | guard | ENFORCED | `tests/test_h78_docs_hygiene.py` |
| MECH-01 | S2 | boundary | test | ENFORCED | `tests/test_h79_k3.py` |
| TST-03 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_test_tiers.py` |

## Closure verification (closed S1/S2 register items)

- S1/S2 closed total: 43 · with named check: 43 · UNVERIFIED CLOSURE: 0

| Item | Sev | Check | Probe status | Evidence |
|---|---|---|---|---|
| INT-01 | S1 | closure:INT-01 | VERIFIED | H54 cross-process loopback 26/26 ok=True |
| INT-02 | S1 | closure:INT-02 | VERIFIED | PIE agent_identity actor/scopes + FF pie/agent_account.js scope guards present |
| INT-03 | S2 | closure:INT-03 | VERIFIED | PIE cli_contract + FF pipeline_contract {'pie_unscored': True, 'pie_version': True, 'ff_contract': True} |
| INT-04 | S2 | closure:INT-04 | VERIFIED | store_ownership declares FireFlow system-of-record; ledger defaults to economy.db |
| INT-05 | S2 | closure:INT-05 | VERIFIED | economic_* tool defs in economic_ops.py: 12 (claim: 12) |
| INT-06 | S2 | closure:INT-06 | VERIFIED | provenance 5-field stamps + loud unknowns; fiscal_runs carries all stamp columns (H57) |
| FIN-01 | S1 | closure:FIN-01 | VERIFIED | FF money.js symbols {'MONEY_MODE': True, 'kill': True, 'cap': True} (static external probe, not a live run) |
| FIN-02 | S1 | closure:FIN-02 | VERIFIED | FF escrow gate symbols {'escrow_mode': True, 'legal_signoff': True} (static external probe) |
| FIN-03 | S2 | closure:FIN-03 | VERIFIED | FF tax invoice symbols {'gstin': True, 'cgst': True, 'tds': True, 'ca_export': True, 'invoice': True} (static external probe) |
| FIN-04 | S2 | closure:FIN-04 | VERIFIED | durability evidence {'ledger_WAL': True, 'ledger_busy_timeout': True, 'kernel_busy_timeout': True, 'backup_py': True, 'h40_tests': True} |
| FIN-05 | S2 | closure:FIN-05 | VERIFIED | FF reconciliation symbols {'provider': True, 'aging': True, '24h': True} (static external probe) |
| FIN-08 | S2 | closure:FIN-08 | VERIFIED | FF ledger DB-enforced state/idempotency symbols {'triggers': True, 'state_guard': True, 'idempotency': True} (static external probe) |
| REV-02 | S1 | closure:REV-02 | VERIFIED | gem_csv.parse on scratch CSV -> 1 item(s), bid_ok=True |
| REV-03 | S1 | closure:REV-03 | VERIFIED | assign_executors/capacity_plan/cost_per_verified_record behavioural ok=True |
| REV-04 | S2 | closure:REV-04 | VERIFIED | qc.policy() behavioural ['duplicate_ratio', 'gold_ratio', 'refund', 'sla_accuracy', 'spotcheck_ratio', 'statuses'] ok=True |
| REV-06 | S2 | closure:REV-06 | PARTIAL | FF outreach gate {'OUTREACH_MODE': True, 'live_gate': True}; PARTIAL by design while D2 (sender domain/counsel) is OPEN |
| REV-07 | S2 | closure:REV-07 | VERIFIED | magic-link portal proposal->accept->invoice {'magic_link': True, 'invoice_tx': True, 'accept_route': True, 'create': True} |
| KRN-01 | S2 | closure:KRN-01 | VERIFIED | registry total=77 counts={'ACTIVE': 18, 'PARTIALLY_ACTIVE': 29, 'DORMANT': 19, 'EXPERIMENTAL': 0, 'DEPRECATED': 11} deprecation_candidates=19 |
| KRN-02 | S2 | closure:KRN-02 | VERIFIED | explain(factory_1) paths=1 city_summary={'requires': 1, 'serves': 1} |
| KRN-03 | S2 | closure:KRN-03 | VERIFIED | corpus=10 pos=7 neg=3 fn_rate=0.571 fp_rate=0.0 sidecar_only=True |
| KRN-04 | S2 | closure:KRN-04 | VERIFIED | scratch KernelDB busy_timeout=5000 journal_mode=wal |
| KRN-05 | S2 | closure:KRN-05 | VERIFIED | usage.md Last verified=2026-12-04 age_days=10 smoke_kernel.py present=True |
| KRN-06 | S2 | closure:KRN-06 | VERIFIED | overstated -> HYPOTHESIS (downgraded=True); legit -> VALIDATED_OOS ok=True |
| KRN-08 | S1 | closure:KRN-08 | VERIFIED | episodic retrieval reads kernel.db across restart {'persisted_fallback': True, 'kernel_list_ro': True, 'kernel_load_ro': True} |
| SIM-01 | S1 | closure:SIM-01 | PARTIAL | scale_invariance API + level_drift([1.774, 1.773, 1.776]) ratio=1.001 ok=True; stored baselines not re-derived (sim rerun out of probe scope) |
| SIM-02 | S2 | closure:SIM-02 | VERIFIED | same-params equal=True, diff-params differ=True |
| SIM-03 | S2 | closure:SIM-03 | VERIFIED | profiles=['agrarian', 'urban'] urban_defaults_present=['firms_per_1000', 'power_capacity', 'water_capacity', 'wage_offer', 'profit_share'] |
| TWN-01 | S1 | closure:TWN-01 | VERIFIED | twin series cited rows {'delhi': 4, 'kanpur': 3}, uncited=0; remaining field gaps documented in series manifest (not filled) |
| DBT-01 | S1 | closure:DBT-01 | VERIFIED | bad hand-create-graph instruction present=False, derived-view warning present=True |
| DBT-02 | S2 | closure:DBT-02 | VERIFIED | live_paths()={"belief_state": "/home/manigupt/Hello/Agentic_Unit_PIE/data/mindmaps/local_user/belief_state.json", "interaction_log": "/home/manigupt/Hello/Agent |
| DBT-03 | S2 | closure:DBT-03 | VERIFIED | normalize_relation('refutes')='contradicts' |
| DBT-04 | S2 | closure:DBT-04 | VERIFIED | stale_hardcoded_path=False compile_topic_to_store=True batch_spec_behavioural=True |
| DBT-05 | S2 | closure:DBT-05 | VERIFIED | _persist_dir()=/home/manigupt/Hello/Agentic_Unit_PIE/data/chroma_db is_absolute=True |
| DBT-08 | S2 | closure:DBT-08 | VERIFIED | argu_god imports=[] independence_decision_in_docstring=True |
| OPS-01 | S1 | closure:OPS-01 | PARTIAL | CI overall=pass; backup/healthcheck=present; D1=DEFERRED (off-machine still open) |
| DUR-01 | S2 | closure:DUR-01 | VERIFIED | check_db_copy findings=0, online backup API used=True |
| OPS-02 | S2 | closure:OPS-02 | VERIFIED | ci.yml steps found 7/7: {'secret_scan': True, 'containment': True, 'path_check': True, 'freeze': True, 'db_copy_guard': True, 'kernel_smoke': True, 'fast_tier': |
| OPS-03 | S2 | closure:OPS-03 | VERIFIED | scan detects planted key=True .env.example hits=[] FF JWT<32 refusal present=True |
| OPS-04 | S2 | closure:OPS-04 | VERIFIED | hash-chain machinery verified=True (scratch tamper detected at row 2); live audit rows=471 chained=0 legacy_unlinked=471; H77 decision stores scratch_ok=True ta |
| OPS-07 | S2 | closure:OPS-07 | VERIFIED | Budget(10 tok).add(20).exceeded=True; CostLog scratch task_totals={'task_id': 'task_h71', 'calls': 1, 'tokens': 12, 'input_tokens': 5, 'output_tokens': 7, 'inr' |
| DOC-03 | S2 | closure:DOC-03 | VERIFIED | 'vendoring deferred' present=False; usage Last verified=2026-12-04 (age 10d) |
| STR-01 | S2 | closure:STR-01 | VERIFIED | freeze check changed=[] missing=[] extra_allowed=1 ci_wired=True |
| STR-05 | S2 | closure:STR-05 | VERIFIED | money.live tier=3 draft tier=1 self-approve refused=True |

## Guards

- Module descriptor: violations none.
- Owning-Unit tag detector (economy.db): flagged ['ff_inbox', 'opportunities', 'runner_runs', 'tasks', 'transactions']; new beyond baseline none (baseline = pre-H55 debt, ratchet only).
- Closed-without-check detector: closure table above (UNVERIFIED rows).
- Module admission (H62): clean — post-baseline modules need descriptor/stamps/units/invariant-or-exemption/job-type/docs.
- Architecture ratchet (H62): clean — baseline SCCs None; new cycles/edges fail.
- Meta-guard (H61): clean — artifacts exist, test artifacts collect, rule_index = active + retired (deletion needs retirement).

## Stateful invariants (H56)

| Machine | Target | Rules | File |
|---|---|---|---|
| OutboxMachine | H56(a) outbox/poller | PR-10, C2-1, C2-2 | `tests/test_h56_outbox_pilot.py` |
| PilotMachine | H56(b) pilot ledger | M-03, M-04 | `tests/test_h56_outbox_pilot.py` |
| OutreachMachine | H56(c) outreach cap/gate | M-03, M-04 | `tests/test_h56_outreach_approvals.py` |
| ApprovalsMachine | H56(d) approvals tiers | M-01, M-02 | `tests/test_h56_outreach_approvals.py` |
| TierMachine | H56(e) provenance tiers | PR-06, C2-3, C3-1, C4-1 | `tests/test_h56_tiers_datause_claims.py` |
| DataUseMachine | H56(f) data-use ledger | PR-16, PR-17 | `tests/test_h56_tiers_datause_claims.py` |
| claim_ladder property | H56(g) claim ladder (frozen, read-only) | PR-09 | `tests/test_h56_tiers_datause_claims.py` |

## Import cycles (AST SCC, package __init__ excluded; report only)

- kernel.compression_engine -> kernel.git_version -> kernel.memory.memory_engine -> kernel.memory.semantic_memory -> kernel.persistence.db -> kernel.simulation_version -> kernel.utils.logger -> kernel.validity
- modules.stock_analyser.backtest.validation -> modules.stock_analyser.ml.strategies -> modules.stock_analyser.research.alpha_screen -> modules.stock_analyser.research.falsify -> modules.stock_analyser.research.scoring
- modules.stock_analyser.connector -> modules.stock_analyser.research.dedup -> modules.stock_analyser.research.job

Known cycle of record: `modules.argu_god.engine.debate` imports `agent_core.tools.question_ops._pending` (F12-13); static SCC sees the one-way edge, the runtime blocker was import-order — reported, not refactored (H55 scope).
Kernel SCCs above include the documented kernel/memory/persistence cluster; no cycle fix is in H55 scope (report-only per handout §3).
<!-- END system_devpt_reports/sim_twn/rules_registry.md -->

### `system_devpt_reports/sim_twn/decisions.json`

- group: Current state for next-batch planning
- bytes: 7941
- lines: 222 of 222
- modified: 2026-12-15T04:35:06+00:00 (stale, 24.58h old)
- sha256: `552709a07bbd2019968cca6fd2cde7a6d2942bf8548d698ff65201c58afcfe50`

<!-- BEGIN system_devpt_reports/sim_twn/decisions.json -->
{
 "schema": "decisions/1",
 "updated_at": "2026-12-13",
 "note": "Source of truth for D1-D10 and HA1-HA8. The state brief renders this file; do not put decisions in free text elsewhere.",
 "decisions": {
  "D1": {
   "title": "Off-machine backup target + key custody",
   "state": "DEFERRED",
   "decided_at": "2026-12-06",
   "owner": "human",
   "note": "Premise 'repo = backup' failed; pick one of the three H45 options; key stored offline, separately. Healthcheck keeps OFF_MACHINE unsatisfied until then. 2026-12-13 (#12): external disk kept elsewhere + encrypted cloud copy; key on paper, stored separately. Target provisioning still pending."
  },
  "D2": {
   "title": "Sender domain/mailbox + counsel review",
   "state": "DECIDED-SINK-ONLY",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Gates any live outreach; stay sink; line up counsel/CA now. (#14) sink-only now, no live outreach; book 1h counsel/CA session (outreach_policy.md). Sign-off itself still pending - item stays NOT_MET by design."
  },
  "D3": {
   "title": "Runner host, schedule, INR cap",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Gates timer enablement; always-on host, one morning IST run, cap = current llm_cost cap. (#15) this machine, 07:30 IST, current llm_cost cap."
  },
  "D4": {
   "title": "CCI weighting",
   "state": "CONFIRMED",
   "decided_at": "2026-12-06",
   "owner": "human",
   "note": "Equal weights over covered pillars."
  },
  "D5": {
   "title": "ICP + three SKUs",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Batch 3; Kanpur-Unnao-Lucknow engineering/export MSMEs. (#16) defaults accepted: Kanpur-Unnao-Lucknow engineering/export MSMEs; supplier discovery, price collection, catalogue cleaning."
  },
  "D6": {
   "title": "integration/CONTRACT.md approve or reject",
   "state": "APPROVED",
   "decided_at": "2026-11-14",
   "owner": "human",
   "note": "§1/§3/§4 approved by user 2026-11-14 (CONTRACT.md header). Applied H61 (amendment B, approved 2026-12-11)."
  },
  "D7": {
   "title": "Test runner",
   "state": "RESOLVED",
   "decided_at": "2026-12-07",
   "owner": "human",
   "note": "jest is the project runner. Node v26.14.0 LTS + npm 11.21.3 installed user-space on 2026-12-07; jest runs 18/25 suites (7 pre-existing schema-race suites). bun remains for backend/tests/ only."
  },
  "D8": {
   "title": "Freeze new research-engine mechanisms",
   "state": "PENDING",
   "decided_at": null,
   "owner": "human",
   "note": "Data/units/gates work allowed meanwhile. D8-prime protocol option (b) approved 2026-12-13 (#11): one mechanism per handout, pre-registered hypothesis, held-out/thresholds unchanged, per-mechanism approval required. H73 supplies first candidate cards."
  },
  "D9": {
   "title": "What '1000x' means and over what horizon",
   "state": "OPEN",
   "decided_at": null,
   "owner": "human",
   "note": "Composite vs pillar; 50/100/200y; H49 refines. (#13) option (C) accepted: orientation + decade milestones (~x1.65 at 5.16%/yr as 10y checkpoint)."
  },
  "D10": {
   "title": "Hosting for the first real pilot",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "None / local+tunnel / small host; manual-delivery pilot needs no hosting. (#16) manual-delivery pilot, no hosting."
  },
  "D11": {
   "title": "Remote-public format",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#5) option (a) keep remote public, no rewrite - approved format recorded."
  },
  "D14": {
   "title": "Operator unit + prospect backfill",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#2) unit:pie_operator created; 20 genuine prospects back-filled (H70, reversible, prior values stored)."
  },
  "QUARANTINE": {
   "title": "72 test approvals",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#1) move 72 test_f03 approvals to quarantine_approvals (never delete); executed in H70 close actions."
  },
  "FF-PATH": {
   "title": "FireFlow default path",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#4) paths.py sibling default .../reddit-clone ratified; env override stays."
  },
  "FF-DEPS": {
   "title": "FireFlow dependency remediation",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#17) remediation approved for Batch 8; FireFlow undeployed, exposure latent until hosting decision."
  },
  "EMBEDDING": {
   "title": "Embedding model provisioning",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#10) provide model once (offline cache) approved; provisioning is an open item outside H70 scope."
  },
  "BACKUP-TIMER": {
   "title": "Backup timer enablement",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#8) enable pie-backup.timer approved 2026-12-13."
  },
  "COMMIT-PLAN": {
   "title": "7-group commit plan",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#18) human runs the 7-group commit plan after Batch 7; snapshots cover the gap meanwhile."
  },
  "DORMANT": {
   "title": "Dormant capabilities",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#6) DEPRECATE core.package_init + schemas.hypothesis_schema (mechanical flip in H72). (#7) ACTIVATE ontology.event_types + utils.paths deferred until a consumer is named."
  },
  "SD-037": {
   "title": "SD-037 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-038": {
   "title": "SD-038 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-039": {
   "title": "SD-039 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-040": {
   "title": "SD-040 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-041": {
   "title": "SD-041 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "ADR-H83": {
   "title": "Technology & Industry Requirements Graph ADR (H83, design only)",
   "state": "PROPOSED",
   "decided_at": null,
   "owner": "human",
   "note": "ADR-H83 at system_devpt_reports/sim_twn/H83_tech_graph_ADR.md; ladder rung 4 stays LOCKED (STR-02). Supersedes: none. Verifying check: scripts/dev/must_be_true_ledger.py --check + tests/test_h83_ledger.py. Approve -> CONFIRMED.",
   "supersedes": null,
   "superseded_by": null,
   "verifying_checks": [
    "scripts/dev/must_be_true_ledger.py --check"
   ]
  }
 },
 "human_actions": {
  "HA1": {
   "state": "answered",
   "at": "2026-12-06",
   "answer": "Remote stays public for now; switch to private later when needed."
  },
  "HA2": {
   "state": "pending",
   "answer": "Choose D1 option"
  },
  "HA3": {
   "state": "pending",
   "answer": "Decide D9"
  },
  "HA4": {
   "state": "pending",
   "answer": "Start D2/D3, accept or edit D5"
  },
  "HA5": {
   "state": "pending",
   "answer": "Exercise approvals on the 20 prospects / 3 drafts (sink mode)"
  },
  "HA6": {
   "state": "pending",
   "answer": "Supply PROJECT_RULES.md, integration/CONTRACT.md, verbatim section-10 blocks of H41-H44"
  },
  "HA7": {
   "state": "pending",
   "answer": "Decide D8"
  },
  "HA8": {
   "state": "pending",
   "answer": "Decide D10"
  }
 }
}
<!-- END system_devpt_reports/sim_twn/decisions.json -->

### `system_devpt_reports/sim_twn/PLAN_STATE.md`

- group: Current state for next-batch planning
- bytes: 18322
- lines: 300 of 1755
- modified: 2026-12-16T03:35:39+00:00 (fresh, 1.57h old)
- sha256: `fc4d598b6f98df40a9cf8538e51110672c1fdd2b8b464f953d8613bc34779d3d`
- note: Excerpt: last 300 lines of the handout ledger. Included an excerpt: 300 of 1755 lines. Earlier content remains in the repository.

<!-- BEGIN system_devpt_reports/sim_twn/PLAN_STATE.md -->
  never raises for one bad drop; `register()` writes the snapshot with
  `manual=True` and `manual_meta` (validation detail, `license_status`).
- `store.register_raw` gained `manual=False` and `metadata={}`; existing calls
  are unchanged.
- `fetchers/xlsx.py` gained `head()`: a 60-row streaming read, because the
  26 MB WPP sheet has 22,000 rows and a validator only needs the header.
- `scripts/vault_ingest_manual.py` → `data/reports/manual_drop.json`; dry run
  classifies without registering, and a real run merges three gap rows.
- `docs/manual_drop.md`: expected files, sidecar format, refusal rules, statuses.

Registered from the inbox:

| File | Source | Rows | Detail |
|---|---|---|---|
| `global-material-flows-database.csv` | `unep_mfa` | 17,094 | 231 countries, 9 flows, 1970-2019, tonnes |
| `WPP2024_GEN_F01_DEMOGRAPHIC_INDICATORS_COMPACT.xlsx` | `wpp_2024` | 21,983 | 65 columns, header row 17, no age structure |

Both carry `manual=true`, a sha256 and `license_status="unconfirmed"`: no
sidecar was supplied. Gaps added: `h27_manual_license` (open),
`h27_wpp_age_structure` (blocked), `h27_mrio` (blocked). Ledger total now 30
rows (18 open, 6 documented, 6 blocked).

## H27 tasks 2–6 — world share, materials curve, coupling (2026-11-25)

One script runs each focal start once and reuses the bundle:

```bash
conda run -n myenv python scripts/sim/earth/h27_world_share.py
```

| Module | Purpose |
|---|---|
| `ext/earth/world_share.py` | world totals, observed growth, anchored/model-city starts, per-city share record, target modes |
| `ext/earth/materials_balance.py` | UNEP world extraction vs use (task 5) |
| `ext/earth/coupling.py` | closed-Earth scenarios and binding level (task 3) |
| `ext/analysis/dematerialization.py` | required circularity / dematerialization vs allowed extraction growth (task 4) |

Reports: `data/reports/h27_{world_share,materials_curve,materials_balance,coupling}.json`.

**World share (task 2/6).** World output 2023 = 161,701,949 M 2017 US$ over 182
countries; world energy 14,603,154,987,102 kgoe over 149. Observed growth
1970–2023 is 3.611%/yr for output, 1990–2023 1.686%/yr for energy. Delhi starts
at 89,903 M USD (0.0556% of world output), Kanpur at 15,640 (0.0097%), the model
city at 0.0033%. Every record carries `total_multiple` (33.752 headline),
`per_capita_multiple` and `world_share_normalised_multiple` (5.728). The
anchored run's own multiple is 0.763 and is reported beside the headline; the
gap `h27_world_anchored_multiple` records it and is not averaged away.

**Materials curve (task 4).** `c = 1 - (1-c0)(1+gX)^H / (M(1+gI)^H)` over
`gX ∈ [0, 2.3417%/yr]`, the observed UNEP extraction growth. The `gX=0` row is
the H23 single point. For 100x at the observed top-decile dematerialization the
required circularity falls 0.9244 → 0.7594 and the required dematerialization
falls −8.80% → −6.66%/yr. The curve supersedes the flat-primary-extraction
single point for any report that has the global series.

**Global materials balance (task 5).** UNEP 2019: DE 288.57 Gt vs DMC 287.23 Gt,
residual 1.34 Gt = 0.46% (net trade and stock change, reported not zeroed);
extraction growth 2.34%/yr, 1970–2019, 227 countries.

**Coupling (task 3).** Closed-Earth nodes at 2011: world energy use vs derived
production leaves only **0.59%** spare. The city's energy-output elasticity is
0.798 (headline run). Consequently Delhi binds at **world** level for 100x and
1000x under all three scenarios; Kanpur and the model city bind at city level
at 100x under static/observed growth and at world level for 100x futuristic and
1000x static; the direction is reported, not tuned. Materials stay `missing`
for a city and are never split from the world total.

Gap rows added (`h27_world_` prefix, owned by this script): anchored multiple
(open), world coverage (documented), world energy spare (documented), materials
residual (documented), city materials (blocked), plus the H19 materials row
flipped from blocked to documented. Ledger now **35 rows (19 open,
10 documented, 6 blocked)**. The `h27_manual_*` rows stay owned by
`scripts/vault_ingest_manual.py`.

Tests: `tests/test_h27_world.py` (6 tests — balance sums primary categories
only, curve zero-growth identity and monotonic fall, world-share record fields,
elasticity and binding level both ways).

## H28: Age-structured demography (2026-11-25)

All outputs are `MECHANISTIC_SCENARIO`. No engine default moved; the legacy
2.5516 and sourced 33.752 pins reproduce. New package
`codebase/modules/simulators/popula_dyn/ext/demography/` (README there):

| Module | Purpose |
|---|---|
| `cohort.py` | 0-14/15-64/65+ bands; births from birth rate × working-age schedule, deaths from life-expectancy mortality, migration; `project`, `identity_residual`, labor supply, dependency ratio, median-age proxy |
| `data.py` | WPP 2024 manual drop (17,538 estimate rows, 237 countries, 1950-2023); h21 fold; blocked WDI age/LFP/education sources |
| `fertility.py` | C transition, A density stress, B role scarcity fitted on train fold; held-out incremental R² and coefficient-sign test; D social withdrawal unavailable |
| `sustainability.py` | v3: NRR proxy given mortality, dependency bound, population trajectory, below-replacement duration; observed WPP thresholds; collapse case |
| `system.py` | selectable engine hook, inert unless `population.demography_mode="cohort"`, `attach(model)` |
| `scenarios.py` | four scenario families for the original decline question |

Engine edits: `engine.update_population` uses the hook in cohort mode and logs
migration; `aggregate.py` uses working-age labour, records dependency and
median-age trajectories plus `sustainability_v3`. `registry.STRUCTURAL_KEYS`
accepts the three cohort config keys. Two frozen derived params
(`transition_income_coef` −0.222, `density_fertility_coef` −0.048) document the
1990-2010 WPP fit slices; no `default` key, so no pack changed.

Gate rerun (once): stamp **3/10 → 4/11**. G4, G7, G9, **G11 pass**; G1, G2,
G3, G5, G6, G8, G10 fail. G3 now scores WPP density on the 2019 held-out fold
and declares output/population units (train elasticity −0.28, test −0.31;
density sign matches; still fails on magnitude). G5's population cohort
backcast is reported beside the scalar score, not substituted. New G11:
held-out median-age MAE 8.51y vs train 7.96y (tolerance 2y), 166 train/71 test
countries; dependency proxy reported, not scored (no age shares in vault).

Fertility: train 2,885 / test 1,305 country-years (1990-2010); held-out
incremental R² C 0.615, A 0.654, B 0.620, but B's job-ratio coefficient is
+0.0158 (wrong sign), so active = **C + A**, B and D inactive/disputed.
Observed thresholds: longest below-replacement run p10/p50/p90 = 0/8/34 years
(237 countries); dependency proxy p90 0.245. Collapse case (60y at CBR 0.004)
falls to 568,685 from 1,000,000 and triggers v3.

Original question: none of high-welfare (180.2x), high-density (33.8x),
high-isolation (5.65x) or combined (5.65x) scenarios declines over 50 years
(population ratio 1.12–1.14); the constructed below-replacement case does.
Rising dependency (≈0.95) is cohort aging, not a fertility collapse.

Blocked: age shares (`h28_age_shares`), female LFP/education (`h28_fertility_sources`),
social withdrawal (`h28_social_withdrawal`, documented), and the inherited
`h27_wpp_age_structure` / `h27_mrio` / licence gaps. Ledger **49 slices
(15 sourcing, 30 gate, 4 calibration), 0 overlaps**. Model gaps: 39 rows
(20 open, 11 documented, 8 blocked). Tests: `tests/test_h28_demography.py`
(7 tests); gate-count assertions bumped to 11 in `test_h23_resources.py` and
`test_h25_shocks.py`; pins re-stamped in `engine_changes.md`.

Artifacts: `data/reports/h28_{demography,fertility,sustainability,scenarios}.json`;
script `scripts/sim/engine/h28_demography.py`.

## H29: City calibration, open flows, backcast (2026-11-25)

No engine default moved; stamp stays **4/11** and the ledger stays **49 slices,
0 overlaps**. New code: `ext/open_city.py`, `ext/calibration/city.py`,
`ext/governance/entry.py` (README `ext/H29_README.md`). `engine.update_population`
adds open-city migration (fed to the cohort hook when both are enabled, so no
double count); `aggregate._update` adds capital inflow to reinvestment and
records all flows. Trade is reported, never added to output.

- **Open flows:** `open_city_mode` defaults to `closed`; `open` sources migration
  from census population change minus H19 natural increase and capital inflow
  from the national investment share. Conservation residuals are ~0.
- **City calibration:** 8 existing params (no registry change, active budget
  stays 30), 96 Sobol draws, Delhi population rolling origins; train cutoffs
  2014/2019, held out 2001/2024. Held-out MAPE 0.02%/0.01% vs H12 baseline
  23.7%/0.46%; all-origin MAPE 0.24% (n=19). Only `birth_rate` and
  `death_rate` correlate with the score. Effective sample size: 2 held-out and
  17 train points; 2012-2025 rows are derived, not independent.
- **Transfer:** Kanpur has one observed population year (2011); the test is
  `unavailable`, with the reason recorded.
- **Calibrated G5:** held-out engine MAPE **0.18% vs H12 trend 12.1%** (n=2);
  fitted origins are reported separately (0.24%) and never used for the
  criteria comparison.
- **Transformation paths:** calibrated Delhi/Kanpur anchored runs give
  multiples **0.422/0.422** (population ×9.62/×2.59), dual 100x/1000x false;
  world shares Delhi 0.0556% → 0.0235%, Kanpur 0.0097% → 0.0041%. Earlier
  city rows marked superseded.
- **Governors** rerun on calibrated medians under recession shocks: all five
  hold-out duals = 0.0, same as `null_with_friction` (0.0); worst dimension
  `continuity`.

**Entry criteria: 1/3 — start_allowed = False.** Gate count 4/11 < 6 (fail);
G5 vs trend passes; governor dual fails (no winner over the friction null).
No agent or governance work was started. Gaps 42 rows (21 open, 12 documented,
9 blocked). Tests: `tests/test_h29_city.py` (6 tests); full fast suite green;
freeze manifest OK.

Artifacts: `data/reports/h29_{city_calibration,transfer,g5_calibrated,
transformation,governors,entry_criteria}.json`; script
`scripts/sim/engine/h29_city.py`.

## H30: Result audit and controls (2026-11-25)

Diagnostic handout; no new mechanism, no core replacement, no new data. Stamp
**4/11 → 3/11**: G11 now scores accuracy against a naive constant-median-age
predictor (8.51y vs 8.81y, required ≤8.37y) and fails; G6's never-pass status
branch was fixed (its energy component still fails). Pins re-stamped; 2.5516
and 33.752 reproduce. New modules: `ext/analysis/audit_h30.py`,
`ext/gates/controls.py`, `ext/governance/metrics.py`; script
`scripts/sim/engine/h30_audit.py`.

- **Leakage:** H29 held-out cutoffs were their own start states/anchors.
  Leak-free rerun (start from 1991/2023): **36.0%/2.25%** vs trend 23.7%/0.46%.
  2012-2025 vault rows are derived projections, not independent tests.
- **Paths:** both cities at 0.4223/0.4224x because pack + calibrated medians are
  city-invariant; mapped twin fields were never applied (no `city_state`).
  Cumulative births 36.2M/6.3M; population ×9.62/×2.59.
- **Pins/knobs:** high-density keeps 33.752, isolation switches to the H23
  legacy resource modes (5.6468). **11 of 30** active params have zero 50-year
  output effect (`automation_rate`, `coordination_growth`, `energy_growth_cap`,
  `engel_income_scale`, `gov_observation_noise`, `gov_tax_base_fraction`,
  `implausible_growth_threshold`, `materials_recycling`, `materials_reserve`,
  `need_labor`, `transition_threshold`).
- **Dependency:** engine stock odds 0.951 vs WPP life-expectancy proxy p90
  0.245; different estimands, `comparable=False`, no tuning.
- **Controls:** all 11 gates have positive/negative scoring-helper controls;
  all pass, so `gate_invalid=[]`. Controlled stamp **3/11**, `n_valid=11`.
- **Governors:** official dual stays 0.0 for all governors and the friction
  null; an informative 8-variant 100x setting gives null dual **0.375** with
  `rule_planner` and `optimizer` above it. Not the entry criterion.

H29 city numbers and the H28 G11 pass are marked superseded in
`audit_h30.md` and the demography/H29 READMEs. Gaps 48 rows; tests
`tests/test_h30_audit.py` (7 tests); full fast suite green; freeze manifest OK.

## H31: Validated core `core_v2` (2026-11-25)

New package `popula_dyn/ext/core_v2/`: nine-parameter production/capital core
(selected by `config["core"]="core_v2"`; no call site changed) with direct
sequential screen + ABC on **87 training countries**, one gate rerun, its own
pin and a feasibility frontier. Old engine stays `extended_v1`; all its pins
and the 3/11 stamp are unchanged. Script `scripts/sim/engine/h31_core_v2.py`;
spec in `ext/core_v2/README.md`; frontier in `docs/feasibility_frontier.md`.

- **Budget:** 9 core parameters ≤12; whole-model active registry budget stays
  30 (five H30 no-effect parameters frozen; four frozen core parameters plus
  sourced `capital_depreciation` activated). `capital_depreciation` range from
  PWT `depreciation_rate` 1970-1989, with manifest hash in the registry.
- **Targets:** nine ledger-free 1970-1989 slices; 55 ledger slices, zero
  overlaps. H26's four-target contract is untouched (`CORE_V2_TARGETS` /
  `CORE_V2_SLICES` are separate).
- **Calibration:** seed 31, screen 384 / ABC 1500, 9 screen survivors and 775
  posterior draws. Identifiability: **1 identified + 7 weakly identified**;
  `catch_up_absorption` unidentified (no observed frontier-gap series).
- **Fit at posterior median:** training worst normalised implausibility 0.808,
  held-out (39 countries) 0.865; held-out never used to tune.
- **Gates (one rerun):** `core_v2` **4/11** (G1, G4, G6, G8; G9 unavailable)
  beside `extended_v1` **3/11** (G4, G7, G9). Controls pass; no iteration.
- **Pin:** `core_v2_h31` = **7.265** at 50y (IND 1970), `## core_v2_h31` in
  `engine_changes.md`; it is not the sourced_h25 headline.
- **Frontier:** 100x needs 5.33%/yr TFP (3.49x observed p90) and 6.50%/yr
  human capital (3.68x); 1000x needs 9.00%/yr (5.89x) and 11.74%/yr (6.65x).
  Savings hits its cap of 1.0 for both; world-share flags set; binder not
  applicable.

Gaps 50 rows; tests `tests/test_h31_core_v2.py` (8 tests); full fast suite
green; freeze manifest OK (63 files). Next handout: H32.

## H32: Admitted extensions (2026-11-26)

New opt-in adapters in `popula_dyn/ext/core_v2/extensions.py` reuse the H14/H22/
H23/H25/H15 modules and leave the H31 core and every `extended_v1` pin intact;
no external dependency and no new data slice. The admission margins, metric and
order were frozen in `system_devpt_reports/sim_twn/h32_protocol.md` before any
candidate was run. One CLI runs the protocol and the analyses:
`scripts/sim/engine/h32_extensions.py` → `data/reports/h32_*.json`.

- Candidates 1–6 run once in fixed order (energy, materials, learning curves,
  satiation, empirical shocks, governance coordination). Each decision records
  held-out delta, parameters added, gate effects and reasons; rejected adapters
  stay behind their flag. The futuristic pack is a separate `MECHANISTIC_SCENARIO`
  layer with `observed_comparator` fields and an adoption-0 no-op guard.
- Registry: `h32_extensions` block records `admitted` / `rejected` / `scenario`
  plus the unsourced parameter ledger; the 30-parameter active budget is
  unchanged. `validation_ledger.md` stays at 55 slices, 0 overlaps.
- Reachability, Saltelli indices and regime clustering rerun on the admitted
  set with `implausible_growth` and world-share flags; the feasibility frontier
  is regenerated in `docs/feasibility_frontier.md`.
- Result: **all six candidates rejected** (held-out deltas 0.0000 / 0.0000 /
  −0.0800 / 0.0371 / 0.0743 / 0.0702; the first two also exceed the already
  full 30-parameter active budget). Satiation and shocks each add one passing
  gate but fail the fit margin, so the stamp stays **4/11 → 4/11**. Adopted set
  is empty; the scenario layer has adoption 0.5 (multiple 8.1731 vs 7.265
  baseline) with an exact adoption-0 no-op. Regime analysis finds one
  `none-bound` regime; frontier ratios are 3.41x/4.01x (100x) and
  5.64x/7.04x (1000x) to observed p90. Gaps 50 → **56 rows** (six new
  `h32_rejected_*` documented rows); tests `tests/test_h32_extensions.py`
  (8 tests), full fast suite 177 passed, freeze manifest OK (63 files).
- Details, numbers, stamp before → after, gaps and commands are in the H32
  completion report appended to `H32_admitted_extensions.md`.

## H33: Cities, world share, final report (2026-11-26)

New package `popula_dyn/ext/h33/` (`city.py`, `attribution.py`, `world.py`,
`stress.py`, `report.py`; README there). One CLI
`scripts/sim/engine/h33_final.py` writes `data/reports/h33_*.json`, stores one
run through `run_store` and calls `scripts/final_report.py` for
`docs/RESEARCH_REPORT.md`. No default, gate or pin moved: stamp `core_v2`
**4/11** (n_valid 11), `extended_v1` **3/11**.

- Leakage-safe Delhi calibration (96 draws, 8 core params, held-out cutoffs
  2001/2024 start 1991/2023): engine MAPE **17.93% / 0.22%** vs trend
  **23.72% / 0.46%**; effective sample 2 held-out + 17 train points. Kanpur
  transfer `unavailable` (one observed year).
- Field swap on mapped `population` changes output (maxdiff 451,810); the
  other core-consumed field (`labor_participation`) is near-normalised away
  (maxdiff 1.2e-10) and is reported only as `beyond_scale`.
- World share on `core_v2`: headline **7.265x**, anchored city runs **6.084x**
  for all three focal units (open city-invariance gap); three target modes and
  H27's three closed-Earth scenarios present; city materials `missing`.
- Stressed governors (3 seeds): friction-null 100x dual **0.0**, all four
  weights **0.0**, `winners=[]`; welfare/worst-off deltas `unavailable`.
- Entry criteria recomputed **1/3** (gate count 5/11 with G9 unavailable < 6,
  G5 passes, governor dual fails); `start_allowed=False`.
- Gaps 56 → **59 rows** (27 open, 22 documented, 10 blocked); tests
  `tests/test_h33_final.py` (7 tests); full fast suite **180 passed**;
  freeze manifest OK (63 files).
- Details and reproduction commands are in the H33 completion report appended
  to `H33_city_world_final.md`.
<!-- END system_devpt_reports/sim_twn/PLAN_STATE.md -->

---

End of `PIE-CTX-B10-C1F41B169B`. Generated read-only by the PIE Operator Console; no canonical document was modified.
