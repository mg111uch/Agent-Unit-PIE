# PLAN_STATE

Living state of the PIE research engine rebuild. Update this file at the end of
every handout; it survives deletion of the handout text.

## Recon (H01, 2026-11-08)

| Item | Real value |
|---|---|
| Workspace root | `/home/manigupt/Hello/Agentic_Unit_PIE` |
| Codebase | `codebase/` (imports add `codebase/` to `sys.path`) |
| TWN | `codebase/modules/digital_twins/` (11 modules, no `__init__.py`) |
| SIM | `codebase/modules/simulators/popula_dyn/` (namespace package, no root `__init__.py`) |
| Kernel hypotheses | `codebase/kernel/hypothesis/` |
| Scripts / tests | `scripts/`, `tests/` |
| Merge briefing | `system_devpt_reports/MERGE_PROCEDURE.md` (not repo root) |
| Conda env | `myenv` (`conda run -n myenv ...`) |
| Test runner | `conda run -n myenv python scripts/ops/run_tests.py` (pytest; unittest fallback) |
| Data root | `PIE_DATA_ROOT`, default `<repo>/data` (`codebase/paths.py`) |
| Git | repo present; run metadata reads commit/dirty via `git`, no writes |
| Pytest | 9.2.0, installed 2026-11-08; suite is stdlib `unittest` style, runs under both |
| Dev docs | `system_devpt_reports/sim_twn/` (convention: all dev docs stay under `system_devpt_reports/`) |

Baseline before H01: `scripts/sim/twins/twin_coverage.py` → kanpur 3 observed / 5
placeholder / 2 missing (30.0%); delhi 4/5/1 (40.0%). `calibrate_urban.py
--no-stability --agents 200 --city delhi` → firms 7.199 vs 5.128 (2x band),
budget 1.44 by construction, road 1.107 vs 1.123 (on target).

## Handout sequence

| ID | Title | Status | Date | Notes / deviations |
|---|---|---|---|---|
| H01 | Base, conventions, guards | complete | 2026-11-08 | Docs initially created in `docs/`, then moved to `system_devpt_reports/sim_twn/` per repo convention; pytest installed 2026-11-08; frozen hash excludes `__pycache__`, `*.pyc` and `popula_dyn/ext/` |
| H02 | Data vault | complete | 2026-11-08 | `data/vault/` layout + `version: v0.1.0`; ingest read-only over series/adapters; registry has 5 new groups; no fetch, no imputation |
| H03 | Bottleneck engine | complete | 2026-11-08 | `popula_dyn/ext/`; scipy 1.17.1 approved/installed for `scipy.stats.qmc`; 5000 scenarios ≈ 0.6 s |
| H04 | Futuristic pack | complete | 2026-11-09 | `MECHANISTIC_SCENARIO` only; adoption=0 equals urban; transformation paths stored |
| H05 | City library seed | complete | 2026-11-10 | 20 UAs, 200 observations, 3 live sources; CPCB/ASI not fetched |
| H06 | Imputation | complete | 2026-11-10 | 5 fields accepted, 10 fills; st_share and thin fields refused; Kanpur backmap refused |
| H07 | SMDE core | complete | 2026-11-11 | graph/hypotheses/registry/promotion/guard/roles/loop + status CLI; 8 tests |
| H08 | Model generator + validation lab | complete | 2026-11-11 | forms/fit/validation/experiments/codegen; first link candidate registered, not promoted |
| H09 | Human core | complete | 2026-11-11 | `popula_dyn/ext/humans/`; typologies, welfare, decisions, social, demography; aggregate cross-check exact |
| H10 | Integration and regimes | complete | 2026-11-11 | `analysis/` sensitivity/regimes/conditions/ablations/agent runs/transformation welfare; 9 tests; 3 stored runs |
| H11 | Data expansion | complete (scoped) | 2026-11-12 | Scope held at 20 cities; Delhi 1976-2026 series (88 obs); LOO-vs-pool curves, tier coverage, disk report; top-100/world deferred by user |
| H12 | Backcast and consolidation | complete | 2026-11-13 | rolling Delhi backcast, LOCO by tier, one promoted discovery cycle, final report, reproducibility check, ARCHITECTURE |
| H13 | Integration contract and audit | complete | 2026-11-13 | rules installed in place, read-only economy/FF audit, proposed contract (INT-04 awaiting approval), `data_vault/ids.py` + `id_map.json`, static guard tests |
| H14 | Model validity | complete | 2026-11-14 | 91-parameter registry (all unsourced), range policy, LHS/local reachability audit, engel demand closure, `sustainable_v2` detector, GDP/per-capita decomposition, welfare and start attribution |
| H15 | Governance engine | complete | 2026-11-15 | governor interface, H13 envelope reuse, fiscal/legitimacy state → coordination, rule/optimizer/hook governors, approval stub, Goodhart harness, fiscal-ready run records |
| H16 | FF/economy bridges | complete (data blocked) | 2026-11-14 | FF sensor + industrial sample ingest, `twin_bridge_ext`, `fiscal_bridge`, `sim_hints`; contracts approved; 0 real FF rows available |
| H17 | Model integrity | complete | 2026-11-15 | shared engine step + diff harness, legacy pins, growth flag, unit dimensions + normalized indices, population decomposition + clamp, fair governor baseline, welfare decoupling, vault start-state map; 5 open `model_gap` rows |
| H18 | Parameter sourcing | complete | 2026-11-16 | PWT 11.0 + WDI + Eurostat CMUR + OWID fetchers; 10/109 parameters sourced (9.2%); hybrid 1000x 0%, 100x dual 19.1%; materials loop outside observed range |
| H19 | Country closed accounts (L1) | complete | 2026-11-16 | 217 country accounts in `data/country_accounts.db`; 99.7% of world population and 99.1% of GDP covered; world balances close except the FOB/CIF trade residual; closed-Earth focal + rest-of-world runs; materials blocked |
| H20 | Stylized-fact gates | complete | 2026-11-17 | 6 offline gates; stamp `1/6`; G1 passes, G2 unavailable, G3–G6 fail with `model_gap` rows; headline restated with the stamp |
| H21 | Unit anchoring, initialization, ledger | complete | 2026-11-18 | real-unit anchors, observed Delhi init, sourced defaults with `legacy_default`, ledger (26 slices, 0 overlaps); stamp `1/6` |
| H22 | Technology and productivity engine | complete | 2026-11-18 | PWT growth accounting, five selectable mechanisms, Wright fit (LR 0.370), required-vs-observed; 8 gates, stamp `1/8`; G4 the only pass |
| H23 | Resource engine (energy and materials) | complete (materials global balance blocked) | 2026-11-19 | demand-driven energy, CMUR-shaped materials, Eurostat DMC fetch, G6 rewritten + G9 added; 9 gates, stamp `3/9` (G4, G7, G9 pass) |
| H24 | Global city layer (L2) | complete (G2 scored and fails; output consistency blocked) | 2026-11-20 | GHSL UCDB 2024A + Eurostat Urban Audit; `data/city_layer.db`, 12,640 rows, `city:<id>`; 19 H05 twins keep their tier; G2 scored 1.149 [1.115, 1.185] vs engine 1.000–1.050; stamp `3/9` |
| H25 | Shock library and stressed attainability | complete (G10 fails; 3 shock classes unsourced) | 2026-11-21 | 993 episodes / 202 countries / 11,184 country-years from WDI `gdp_constant`; seeded shock interface (`none`/`draw`/`fixed`); recession hybrid dual 100x 63.1%, 1000x 10.9% vs calm 70.0/21.6; G10 engine SD 9.57% vs held-out 2.76–9.48%, stamp `3/10` |
| H44 | Civilizational Capability Index v0 | partial (measurement only) | 2026-12-05 | `ext/earth/capability_*.py` + CLI; IND 2.446 / WLD 1.692, coverage 33.3% (3/9 pillars); guardrails PARTIAL (mortality PASS; Gini/CO₂ unavailable); registry 15 rows validated; equal weights confirmed (D4, 2026-12-06); not a forecast |
| H45 | Public-remote exposure containment (DUR-02) | partial (containment + untracking shipped) | 2026-12-06 | commit/CI guard + ignore rules + JWT default removal + options memo; 9 DBs untracked index-only in `504b6e6` (files remain on disk), 0 live secrets, 9 non-example emails, 20 prospects; D1, history option and human rotations pending |
| H46 | Measured state brief + baseline restoration | pass (all G1-G10; pre-existing path-check red documented) | 2026-12-06 | `scripts/dev/state_brief.py` → `generated_reports/state_brief.{json,md}`; `decisions.json`; `ci_local_run.json`; freeze re-baselined with `freeze_audit.json` (2 files + 2 new); drill A4 runs doctor + ledger audit (ledger skipped: no FireFlow); SF-06/07/08/09 loud via `kernel/utils/fallbacks.py`; pre-existing personal-path CI red in `stock_analyser/paper/cli.py` + `development/test_module_registry.py` documented |
| H47 | Deployment-readiness gate | partial (PIE + scratch recipe + Node; FF suites green; FF scratch start + OPS-06 pending) | 2026-12-07 | Portal token expiry/revocation + `POST …/revoke`; role gates; `hardening.py` headers/1 MiB cap/per-IP limits/sanitised token logs; stdlib HS256 verifier replaces incompatible `jwt` package; `scripts/ops/pie_scratch.py`; `deployment_checklist.md`; 17 H47 tests. Node v26.14.0 LTS installed user-space → jest **26/26 suites (84/84 tests)** after a test-only schema-ready fix, `npm audit` backend 50 (3C/20H) / frontend 50 (3C/18H) after Next 15.5.29 patch; `npm run build` passes (26 routes). FF scratch `FF_START_CMD` + OPS-06 path check remain. D10 open |
| H48 | Pilot rehearsal completion & computed G1 readiness | partial (I1-I9 MET; I10 partial — CI red only on pre-existing OPS-06) | 2026-12-08 | `pilot_rehearsal.py` + `rehearsal_support.py`: platform + manual variants on scratch data, replay zero-duplicate, 9/9 negatives, 0.35 s; `readiness.py` computed G1 (2 MET / 5 NOT MET / 6 UNKNOWN) in digest + State Brief; FF `GET /api/metrics/digest` + `/approvals` header (nulls render unknown); `pie_scratch.py --ff` starts PIE+FF; `first_pilot_runbook.md`; 10 H48 tests; FF jest 26/26 (84 tests); build 27 routes |
| H49 | CCI coverage expansion, guardrails & licence capture | partial (J1-J8, J10 MET; J9 partial — CI red only on pre-existing OPS-06) | 2026-12-08 | 10 WDI indicators + OWID CO2 fetched through the vault manifest; coverage **77.8% (7/9 pillars)**; IND 2.439 / WLD 1.546 (2000→2020); Gini + emissions guardrails **BREACHED → admissible=false**; licence block + CI validator; leave-one-out, vintages, 200-y horizon; `capability_vintage.json`; 9 H49 tests; `--check` OK |
| H50 | FireFlow repo containment & commit baseline | complete (K1–K10 MET; rotations/encryption human-pending) | 2026-12-08 | Private FF repo `main`, 136 uncommitted paths → **9 commits** (`a25c758`…`a162b9b`), clean after the run; 7 tracked sensitive untracked index-only, `git ls-files` shows **0** DB/identity/backups; tree/history **0 live credentials**; guarded CI + `commit_guard.js` ok (332 paths); FF source/config backup **336 files / 963,526 B**, restore ok; jest **26/84**, bun **42** before and after; encryption **none configured**; 5 H50 tests |
| H51 | CI-green & operational hygiene pack | **complete** (L1–L10 MET) | 2026-12-09 | OPS-06 removed; local CI **11/11**; parity doc + workflow fixes (CCI, kernel seed, FF deps/token); backup/drill split and disabled, FF covered; logs **200**; Brief probes; dependency triage **100/100** (30 fix-now awaiting approval, 68 accepted, Next-16 memo); readiness gate; smoke **10/10**; PIE full not-slow **378 passed / 3 skipped**, FF jest **27/87**, bun 42; 17 H51 tests |
| H52 | Human-led pilot ledger | **complete** (M1–M10 MET) | 2026-12-09 | `pilot_ledger.py` warm-lead intake + erase, idempotent manual event recorder (7 stages + payment; illegal order/agent money/key reuse/contact-after-opt-out rejected, actor+time audit); `pilot_funnel.py` system+manual origin split and `time_to_first_revenue` from either origin; evidence-only draft (opt-out line); n=1 HYPOTHESIS learning capture; `pilot_manual_rehearsal.py` 8 events, replay +0, 4/4 negatives; CLI + approvals-page section; digest learnings + recording nudge; 14 H52 tests |
| H53 | Capability Index v1.1 methodology correction | **complete** (N1–N10 MET) | 2026-12-10 | Four indicator classes; **Scale Index only scale indicators (3/9 pillars, IND 2.410 / WLD 1.489)** vs v1 all-pillar reference 7/9 (2.439 / 1.546); access floors, quality diagnostics; infrastructure v1 log-contribution **39.1%** confirmed, zero by construction in v1.1; emissions 3 variants (per capita +90.09% BREACHED, intensity −20.38% PASS, absolute +152.03% BREACHED), inequality +3.97% `within noise` (3 obs); 2 effective breaches → `admissible=false`; rolling pace IND 5.16%/yr (4.50–5.55), WLD 2.19% (1.96–2.31); v0/v1/v1.1 registry with v0 WLD retracted; horizon years-to-target; D9 memo (recommend C, `PRO`); 11 H53 tests |
| H54 | Rehearsal boundary audit + cross-process upgrade | **complete** (O1–O10 MET) | 2026-12-10 | Boundary map 16 steps × 2 variants (**0/32 cross-process, 15 stubs** documented); real PIE+FF loopback `rehearsal_boundary.py` **26/26 checks, 2.2 s**: scoped agent auth, outbox→poller→`ff_inbox`→kernel marker+`capital_flow`, replay zero new rows, malformed ignored, read-only 403, kill switch, FF down/restart no loss/no duplicate, teardown; readiness split in-process/cross-process; State Brief `rehearsal` fidelity; fixed ignored-events-never-acked outbox starvation; 9 H54 tests |
| H59 | Durable experiment orchestrator (SD-028) | **complete** (T1–T10 MET; thin-build decision by human 2026-12-10) | 2026-12-10 | Recon memo vs Snakemake(37 deps)/doit(no queue)/huey(storage mismatch) → **thin SQLite queue + subprocess**, `codebase/modules/orchestrator/` + CLI `scripts/ops/orchestrator.py` (submit/list/status/logs/cancel/resume/purge/explain/worker); dedupe on (git,args-hash,manifests,seed), heartbeat→stale, 1-heavy exclusivity, checkpoint/resume protocol + resumable-demo job, run_store provenance on terminal states only, wall+CPU accounting (RUSAGE_CHILDREN); all 5 job types executed real through queue (benchmark/sobol/capability/rehearsal/deep-property); entrypoint guard (research roots only, no outreach/money/provider); `deploy/pie-orchestrator.service` shipped **disabled**; Brief `rules.jobs` probe; crash→stale→resume test proves exactly-once |
| H60 | Store-coverage guard & PIE workspace durability | **complete*** (U1–U9 MET, U10 PARTIAL — pre-existing perf guard red; real-key/off-machine still UNSATISFIED (D1)) | 2026-12-11 | Store registry (17 classified stores: 11 PIE authoritative DBs, derived/scratch, FF + provenance gaps flagged red) + `scripts/ops/store_coverage.py` guard wired into CI (14th step), healthcheck, State Brief (`ops.store_coverage` 90.9%); unclassified/coverage-loss negative-control tests; no-git workspace snapshot tool (hash/mtime baseline, secret/DB/binary exclusions, size cap) — final snapshot 218 files/2.1MB in data/backups, scratch restore 218/218 hashes; backup.py now snapshots workspace into every backup set; commit-plan doc (H55–H59+H60 groups, no commit performed); test-key gpg encryption proof (real key D1); rule DUR-01 ENFORCED (43 rules, 0 BROKEN); HANDOVER new-store rule + runbook lines; gaps honestly flagged: orchestrator.db not yet in any backup (last manifest 2026-12-04), FireFlow DB unconfigured in PIE env, provenance.json missing (HA13); full gate: only failure = pre-existing H58 perf guard host drift (256<317 steps/s), secret-scan fixture hit fixed with targeted rerun |
| H61 | Closure burn-down I & rule-artifact meta-guard | **complete** (V1–V10 MET; V4 via documented-blocker clause: FIN-04 upgraded, REV-06/D2 + OPS-01/D1 blocked) | 2026-12-11 | 15 new closure probes (13 VERIFIED, SIM-01+TWN-01 PARTIAL stated, 0 FAILED) with negative controls -> closures **26/43 checked, 17 unverified**; defect found+fixed (FIN-04 ledger busy_timeout=5000); meta-guard in rules_registry (artifacts exist+collect/compile/parse, rule_index=active+retired, deletion-without-retirement fails); 5 MANUAL->guard/test conversions (PR-14 operator-login scanner, PR-11/C2-5/C4-1 tier-scope, HI-01 generated-header; MANUAL 15->10, ENFORCED 28); Unit-tag memo + additive unit_id tagging (prospects/approvals/proposals inserts, no backfill, ratchet unchanged; units table empty, backfill 80 rows awaits human); amendments A/B/C applied (PROJECT_RULES FF exception, D6 APPROVED, HANDOVER closed-means-checked); cross-process rehearsal via orchestrator job succeeded; Brief burndown verified22/partial4; full gate --tier full PASS |
| H62 | Architecture conformance: as-built map, cycle ratchet, module-admission guard | **complete** (W1–W10 MET; D13=C Hybrid decided by human 2026-12-11) | 2026-12-11 | Generated deterministic as-built architecture doc (593 nodes, SCCs + 36 closing edges classified legitimate-exception/needs-inversion); cycle ratchet in rules --check (baseline seeded, new SCC/edge fails, shrink recorded — hypothesis pair cut via caller-supplied hypotheses param: SCCs 4->3, behavioural blocking test); module-admission guard for post-baseline modules (descriptor/topic, stamps, units, invariant-or-exemption, job_type if long, docs pointer; dummy-module tests both ways; 16 baseline modules exempt); non-import dependency table with covering checks; Brief architecture section (cycles3/intra36/clean); HANDOVER admission rule + ARCHITECTURE pointer; workflow amended with risk-based gates_delta for future non-substrate handouts (H62 ran full tier, PASS) |
| H63 | Units gap resolution I & gate re-evaluation (no model changes) | **complete** (X1–X10 MET; delta gate per amended workflow) | 2026-12-11 | Sourced audit of top-4 gaps: materials basis DECLARED via UNEP MFA Flow-unit (tonnes; scale still UNDECLARED), labor unresolved (WDI series is participation %, no persons-level unit statement in vault), energy-flow price INFERRED-NEEDS-REVIEW (anchors method: no same-basket price; OWID LCOE equating needs judgement), finance unresolved (no stock basis source) — all recorded in gaps.py with citations+missing data; coverage honestly unchanged (anchors 4/4, start 4/6, params 16/132, state 4/10, outputs 5/6); new orchestrator `gates` job ran run_gates.py (20.1s wall/20.4s cpu, provenance run_id): stamp **3/11** (old export 1/6 — expanded gate set, declarations changed no outcomes); every failed gate classified exactly one class (data gap3/structure3/real mismatch2/unit-resolved0) into model_gaps.json via h63_classify_gates.py; conversion tests (tonne->kg roundtrip, forbidden currency/mass mix); VoI list in H63_gate_reevaluation.md; delta gate (smoke 11/11 + affected 40) under amended workflow |
| H64 | Scale Index v1.2: pre-registered guardrails, low-base rule, scale-data batch | **complete** (Y1–Y10 MET; delta gate) | 2026-12-11 | Pre-registration `guardrails_prereg.json` v1 hashed+dated BEFORE v1.2 run (D12=C two-part by human decision, post-hoc disclosure + a/b/c sensitivity); guardrail counting per CONCERN (environment breached both IND/WLD, admissible=False); low-base smoothed exclusion + proxy_quality on every registry row; new scale indicators: trademark_applications (fetched via vault, 6207 rows), electricity_production (held), internet_users_total (derived share×pop) -> **coverage 5/9 both entities (target met)**, IND CCI 3.007 pace 5.68%/yr, WLD 1.306 pace 1.34%/yr; scientific_articles fetch blocked at source (documented); v1.1 side-by-side + snapshots + versions rows; LOO/baseline-sensitivity/reality-check delivered (not a forecast); D9 memo evidence updated (decision unchanged); H44/H53 --check byte OK |
| H65 | Test integrity & live-store isolation | **complete** (65-1–65-10 MET; clean-up report-only per human decision 2026-12-12) | 2026-12-12 | Autouse live-store guard in tests/conftest.py (mutable live connects fail, reference stores forced ro, kernel_db singleton swapped to scratch, justified ro allow-list); store-touch audit (48,564 pre / 49,207 post connects; post-fix LIVE rw in tests = 0, 4 import residual) + contamination report (approvals 72/72 test_f03 bursts, 0 genuine, frozen at 72; quarantine script dry-run only, NOT executed); f03/portal/approval_store/runner/digest db_path threading (reads no longer migrate live); flaky lint-imports PATH root cause fixed hermetic (50/50 shuffled reps, PATH stripped); perf 5 orchestrator runs median 285 steps/s unexplained → trend recording + streak policy, item open; approvals backlog cap (default 50) + expiry (30d, never delete) + digest backlog fields; Brief tests section fixed (prefix match, counts, 7d stale warning; ci_local -o addopts= + _summary head preservation); rules TST-01/TST-02 ENFORCED (45 rules); ci_local --tier full PASS (605 passed/3 skipped) |
| H66 | Durability-signal integrity & FireFlow path unification | **complete** (66-1–66-10 MET; D1 remains deferred) | 2026-12-12 | Single resolver paths.fireflow()/fireflow_db()/fireflow_status() (FIREFLOW_DIR>FIREFLOW_ROOT>sibling default, FIREFLOW_DB override; unresolved=red SIG-01) migrated across durability/backup/store_coverage/brief preflight/closure_checks/pie_scratch/ci_local + grep contract test; per-set backup freshness data/workspace/fireflow (masking bug fixed: legacy keys follow DATA set; negative control fresh-workspace/stale-data stays red); FF DB online-API backup + scratch drill (72 tables quick_check ok), ledger_audit backend/scripts path fixed (was silently skipped since H46; now 7/7 ok in drill); real backup stamp 20261212T051105Z (13 stores incl orchestrator.db, ff source+DB ok) + drill ok=True; preflight honest unknown (snapshot empty, DB resolved ro); ci_local fireflow jest 87/27 + bun 42 in fast/full when resolved, Brief fireflow_ci; store coverage 100%; durability issues = OFF_MACHINE/D1 only; ci_local --tier full PASS (615 passed/3 skipped) |
| H67 | Scale Index v1.3: class-integrity audit | **complete** (67-1–67-10 MET; coverage honestly 3/9) | 2026-12-12 | Class-propagation validator over derived_from (bounded-derived inherits bounded unless documented exempt; negative controls fail CI); internet_users_total reclassified scale->access_adoption (IND ratio was 109.1 from share×population) -> infrastructure pillar drops; trademark_applications REVIEW-excluded (fixed-reporter balanced ratio 0.194, -47% max 1y break ~2015, not composition) -> technological pillar drops; electricity_production REVIEW (stored series implausible/declining, ends 2012, WDI code archived); balanced fixed-reporter WLD aggregates (headline WLD 1.491 balanced vs 1.489 unbalanced, fallback flagged); low-base verdicts on underlying share/count per indicator; UNOOSA space launches fetched via OWID (1052 rows/101 countries, weak proxy, pillar uncomputed <2); v1.3 side-by-side + retractions (v1.2 IND 3.007/infra 7.598/pace 5.68% inflated), IND pace now 5.16%/yr; D9 evidence page updated (PRO=C stands); --check byte-for-byte OK, prereg untouched, no training |
| H68 | Gate recovery II: data-first (no model changes) | **complete** (68-1–68-10 MET; stamp 3/11 unchanged, attributed to data only) | 2026-12-12 | Pre-registration note committed before re-run (G11 direction prediction wrong, disclosed); IND deflator declared+applied in G5 (gdp MAPE 36.3%->35.1% deflated, still fail), PPP PA.NUS.PPP fetched (7043 rows) + labour-persons declared from PWT emp Legend, WPP2024 age5 fetched (29.9MB, CC-BY catalogue-verified) -> measured G11 init (MAE 8.51->8.63y, still fail), fossil-fuel price index fetched REVIEW-held (no $/kg_oe basket level exists open; IEA paid); orchestrator gates job-cef0f70071d54c76 (20.6s) before/after: zero flips, G5/G11 reclassified data gap -> model structure (data gaps closed, remaining error structural), G6 sole data gap; model_gaps + VoI updated; ci_local --tier full PASS (628 passed/3 skipped) |
| H69 | Mission map, descriptor backfill & kernel decision ledger | **complete** (69-1–69-10 MET; Batch 6 complete) | 2026-12-12 | Mission descriptors for all 17 module dirs (backfill script; popula_dyn file freeze-restored byte-identical, mission fields via overlay); capability_registry.yaml mission attributes 69/69 (level/pillars/disposition/strategic_value/evidence_confidence/last_verified, UNK counted) + graph passthrough, hash parity green; generated MISSION_MAP.md + Brief mission section (descriptor coverage, grandfather gaps, pillars-no-ACTIVE named, open decisions); dormant pack for all 21 (ACTIVATE 2/DEPRECATE 2/KEEP 17 — recommendations only, mechanism tested not run); content_planner identified (standalone planner server :8765, SEPARATE-VENTURE); kernel decision ledger importer seeded 26 nodes (D1-D14 + SD-031..042, statuses/blockers/verifying checks) into project_history with --list-open retrieval (18 open); MOD-01/MOD-02 ENFORCED (48 rules); ci_local --tier full PASS (xdist, descriptor/brief/graph changes) |
| H72 | Mission-pillar re-map & Moonshot Readiness Matrix | **complete** (72-1–72-9 MET, 72-10 PARTIAL: delta PASS, full at batch close) | 2026-12-13 | Capability pillars (owner-group values) renamed owner_group; mission_pillars = CCI nine or UNK (60/69 UNK substrate, 9 genuinely mapped: 4 scientific-support, 4 infrastructure-support, sim.capability_index measure economic/human/energy) + serves_as + evidence_pointer on 100%; modules likewise (9 UNK); tbd inputs/outputs 32→0 (19 API-filled, 13 explicit UNK stubs); Moonshot Readiness Matrix (report-backed): MEASURED economic/human/energy = v1.3 set, space BLIND, 7 pillars no ACTIVE capability named; MOD-03 guard (bad pillar fails); approved decisions applied: DEPRECATE core.package_init + schemas.hypothesis_schema (graph hash parity), ledger SD-037..041 IMPLEMENTED/D11 APPROVED/D14 IMPLEMENTED via import_decisions (importer STATE_MAP/dedupe fixed); frozen popula_dyn hash unchanged; ci_local --tier delta PASS |
| H73 | Structural diagnosis of gate failures (design-only) | **complete** (73-1–73-9 MET, 73-10 PARTIAL: delta PASS) | 2026-12-13 | Per-gate decomposition for G1/G2/G3/G5/G8/G10/G11 from artifacts only (gate_diagnosis.json via orchestrator job-400ab2dc6382429e; gates deduped job-cef0f70071d54c76): G1 frontier saturation 2.51× posterior p90 · G2 exponent gap 0.099 + composition (India fold inside) · G3 role_status sign (proxy vs engine objects differ) · G5 growth-path error (percap/GDP 0.88) · G8 catch-up 2.2× too fast · G10 +0.09pp over p90 · G11 dynamics not init shares; shared-cause pre-registered (H73_preregistration.md hashed before analysis) verdict SUPPORT (P1+P2, P3/P4 inconclusive as pre-registered); D8′ protocol + 5 candidate cards (K1 vital-rate schedules > K3 catch-up saturation > K5 role-status > K4 shock recalibration > K2 agglomeration, PRO ranking); engine tree hash identical pre/post, freeze clean, claims MECHANISTIC_SCENARIO; ci_local --tier delta PASS |
| H74 | Twin evidence gaps by value of information | **complete** (74-1–74-9 MET, 74-10 PARTIAL: delta PASS) | 2026-12-13 | Coverage re-measured (Kanpur 3/5/2→4/5/1, Delhi 4/5/1→5/4/1) via twin_coverage.py; VoI proxy ranking (twin_voi.py, 13 gap instances: kanpur road_km top score 8 but no comparable approved source — UP DES district + KMC municipal scopes rejected live); ingested 2 approved series (Delhi water_supply_mld 4540 MLD 2023 ES Statement 13.5 same govt-open source as road_km row; Kanpur power_supply_hours 23.26 Apr-May2025 heatwave TOI/UPPCL press-report, period-flagged) with truth tiers/units/provenance, zero imputation; calibration anchors identical before/after (data-only, no tuning); G2 feasibility GO via GHSL UCDB CC BY 4.0 (already vault+gate pipeline) / NO-GO official city GDP; AR1-AR4 source-approval requests filed, nothing unapproved used; TWN-01 closure flipped VERIFIED (39V/4P burndown); ci_local --tier delta PASS |
| H75 | Offer productization & pilot kit | **complete** (75-1–75-10 MET; full PASS) | 2026-12-14 | Third template catalogue_cleaning_100 (validated, quote margin 0.4); offers.py single-source packs for 3 D5 SKUs (outcome/scope/deadline/cost-plus range ₹3,500–5,000 / ₹1,750–2,500 / ₹2,389–3,333.33 PROPOSED, margin gate ok, agent-first+human-QC basis), per-SKU QC mapped to qc.py primitives (blind twins/gold/spot-check/SLA propose 90%, redo-once + 50/100 refund ladder, readiness flips only from filled human_inputs — tested UNKNOWN), deliverable specs + fail-closed assemble_sku for all SKUs, 3 hypothesis-tier pricing experiments (min-N 30), pilot kit 8 docs generated from packs (opt-out, D2 counsel pending, D10 manual, nothing sent; banned-claim + INR trace tests); prospect fit 17/1/1/1-unmapped; Brief offers_ready=3/qc_defined_proposed; ci delta+full PASS (743/3) |
| H76 | FireFlow dependency remediation | **complete** (76-1–76-10 MET; full PASS) | 2026-12-14 | Fresh audit 2026-12-14 backend 50/frontend 50 reproduced H51 fix-now 30 exactly; non-major audit fix grouped backend (jest87/27+bun42) then frontend (build PASS after jest.config.ts type-only fix for jest-types drift; package.json files unchanged, lockfiles only); 29/30 fix-now gone (backend minimatch deferred major-chain, registered); re-audit backend 26 (prod critical tar major-only via sqlite3@6.0.1, written reason) frontend 23 (0 critical reachable; prod next/postcss Next-16-major deferred, memo updated, next stays 15.5.29, no major bump); 2 unaccounted H51 items resolved; machine register fireflow_accepted_risks.json covers all 49 remaining (owner/date/expiry 2027-01-14) guarded by SEC-01 check_ff_accepted_risks.py ENFORCED + failing-case tests; Brief dependency_audit+ff_accepted_risks lines; scratch two-key rotation proof on jws 3.2.3; external commits via human-run plan (no agent git); ci delta+full PASS (749/3) |
| H77 | Audit-chain completion, remaining MANUAL rules & partial closures | **complete** (77-1–77-10 MET; full PASS) | 2026-12-14 | `modules/economy/integrity.py` (new): additive SHA-256 chain for `approvals` + `pilot_events` (append-only `integrity_chain` with per-store contiguous seq + per-row prev/entry hashes; H71 digest design); verify detects edited/deleted/re-ordered events, tampered/deleted rows, counts pre-migration rows `legacy_unlinked` (never backfills); live migration approved by human 2026-12-14, snapshot `data/backups/economy_pre_h77_*.db`, row counts unchanged (approvals 0, proposals 0, pilot_events absent at migration; unit_id column added for H61 guard); write hooks in approval_store save/decide/expire + pilot_ledger record_event; 4 MANUAL rules converted (C3-1, C2-4, HI-02, HI-03) with in-test negative controls, PR-01/02/03 remain MANUAL with written reasons+owner; OPS-04 closure → VERIFIED (probe now requires a migrated live store, non-vacuous); State Brief `ops.audit_chain` + healthcheck red on broken link (negative-control test); expectation pin updated (40V/3P); stale batch4/5 handout paths in tests/registry repaired; rules 42 ENFORCED/5 PARTIAL/3 MANUAL/0 BROKEN, closures 40V/3P/0F, doc parity/as-built regenerated; ci delta PASS (affected+guards) |
| H78 | Doc-freshness by generation, kernel hygiene & twin-tier audit | **complete** (78-1–78-10 MET; full PASS) | 2026-12-14 | `render_status.py --write` regenerated all 9 status docs and writes a generated-status marker; `_doc_freshness` classifies generated/hybrid/narrative and reports 0 stale (was 8) with 0 unmapped; `H78_doc_classification.md` lists 8 narrative READMEs with exact [VERIFY] sections + owners. Parity gate bug fixed (anchored refs were double-counted as shorthand, so PASS was impossible); codebase_atlas + kernel_graph anchored → PASS 0→2, FAIL 0. Registry +8 non-kernel capabilities (economy approvals/integrity/pilot/outreach, data_vault ingest, twins state/series/calibration), pillars UNK counted (68/77), graph hash parity green. `.env` skip tightened to untracked+gitignored with tracked-file negative control + SEC-02 rule. 8 derived exports regenerated from store, logs 200, doctor warnings 9→1 (OFF_MACHINE/D1; doctor now hydrates before parity). Embeddings provisioned (sentence-transformers 6.3.0, torch 2.15.0+cpu; MiniLM cache) → contradiction eval FN 4/7, FP 0/3, thresholds unchanged. Twin audit all 7 rows: Kanpur power VERIFIED/0.8→REPORTED/0.4 (single-period heatwave press), press budgets→REPORTED/0.5; coverage 9/9/2, no rows deleted; frozen code untouched (overlay in twin_coverage). Tests: new test_h78_docs_hygiene (6); affected suites green |
| H79 | First D8' mechanism by oracle upper bound (K3) | **complete** (79-1..79-10 MET as process; mechanism verdict FAILURE per pre-registered falsifier) | 2026-12-14 | Step A eliminated K1 (pop-oracle G5 percap 30.89->33.08 vs ~18% bar; no age schedules in vault for G11) and cleared K3; hashed pre-reg (ec545669...) before implementation; kappa=0.523025 fitted train-fold only (leakage-tested); held-out gates job once: G8 pass (speed 0.005123 in CI) but G5 percap 31.98% breached the 31.4% falsifier bound (baseline 30.92%) -> FAILURE, mechanism rejected and disabled by default (catch_up_saturation frozen at 1.0), ablation gates run reproduced baseline rows bit-for-bit (G5 0.309159, G8 0.0066761); stop-rule strike 1/2; rule MECH-01 registered; ledger fold-disjointness + registry budget/provenance fixes; delta/full CI PASS (772/3); claims MECHANISTIC_SCENARIO |
| H80 | Regression-coverage policy & test-tier restoration | **complete** (80-1–80-10 MET; full PASS) | 2026-12-14 | Policy registered TST-03 (no test leaves CI permanently): six demoted files restored to tests/ as slow tier (all six were dead from legacy — collection ModuleNotFoundError — now 71 slow tests pass on cadence incl. 2 harness_efficiency path-rot fixes); orchestrator slow-tests job defined (worker not enabled, weekly timer shipped disabled), ci_slow_run.json evidence, Brief slow_tier RED-stale>14d with simulated-age control; demoted-but-live detector + 34 retirement entries (uncovered=0, dummy negative control); fast 139/25.0s full 720/58.4s (restoration adds 0s to CI paths); delta/full PASS |
| H81 | D2 readiness packet | **complete** (81-1–81-10 MET; full PASS) | 2026-12-14 | readiness_packet.py generates counsel brief (630w, 12 grouped questions, no conclusions), sender checklist (all 7 preflight fails + verify rerun), human-input form v2 (labelled examples, NEEDS-INPUT sentinel, validated flips both-ways via real mapping), warm-contact CSV + dry-run importer (rejects missing provenance/permission, records only), live walk-through (8 steps, shrinks on fill) into economy/pilot_packet with inputs-hash stamps; scratch preflight rerun verified live-unchanged; Brief steps_remaining/human_only_steps; delta/full PASS (729/3) |
| H82 | Diagnosis II: per-capita growth path & stamp stability (design-only) | **complete** (82-1–82-10 MET; full PASS; strike 2 NOT spent, recommendation WAIT) | 2026-12-14 | Hashed prereg (d4daf700) before analysis; PWT growth-accounting decomposition vs engine-implied: capital deepening dominant (54% G5-origins / 62% urban20 of |gap|), TFP/labour refuted as dominant, catch-up concentration refuted; K6 capital card oracle-bounded ~0 for param scaling (inert) — not eligible, structural variant data-blocked; 20-seed stability: G10 noisy 4/20, G2 stable-fail 0/20, 9 deterministic, baseline stamp expected 3.2 range [3,4], G10 flip attribution corrected (fixed-seed mechanism effect + seed spread); seed-set pass-rate amendment proposed with H79 counterfactual (verdict unchanged), NOT applied; ext tree hash identical; delta/full PASS (734/3) |
| H83 | Must-Be-True Ledger v0 & Technology/Industry Requirements Graph ADR | **complete** (83-1–83-10 MET; full PASS; ADR node PROPOSED pending human approval) | 2026-12-15 | Generated ledger (12 rows: 8 DERIVED / 1 UNSOURCED / 3 NOT AVAILABLE with runs named) from existing artefacts only (H22/H23/H26, final_report, registry, capability index) + recheck job-b0938e16 (0/512 dual-pass — H14 bounds not reproduced, caveated); framing + pace table (1000x 14.82%/yr@50y vs IND 5.16%/yr, env breached); ADR-H83 (node/edge types, STR-02 unlock, staged plan); Brief probe top gaps 13.31/13.23/4.50; ext hash identical; delta/full PASS (744/3) |
| H84 | Self-Map Labelling (cross-cutting) & README Anchoring | **complete** (84-1–84-10 MET; full PASS; cross_cutting value pending human ratification) | 2026-12-15 | UNK 68->14 (50 cross_cutting infra caps + 4 economy->economic_capacity, all evidence-backed; 14 UNK with mission_role_reason); MOD-03 guard enforces infra-only cross_cutting + UNK-reason (negative controls pass); matrices regenerated (pillars lacking pillar-specific ACTIVE named, 7/9); README anchoring: parity 2/16 -> 8/16 PASS, 0 FAIL, anchors 11->347 resolved, 7 narrowings logged with originals, conflict log C1–C5 with owners; statuses unchanged (18/29/19/11 of 77); graph parity + guard green; delta/full PASS (749/3) |
| H85 | Deliverable-Existence & Claims Audit (H40–H84) | **complete** (85-1–85-10 MET; full PASS; CLM-01 guard in CI) | 2026-12-15 | Extractor+verifiers over 45 handouts: 650 refs examined — EXISTS 197 / MOVED 358 / UNVERIFIABLE 90 / MISSING 5 rows (4 unique, all dispositioned: Age5 CSV REPLACED by vault .csv.gz, downloads.json RETIRED, h57 snapshot ACCEPTED_MISSING, human_inputs.json S1 ACCEPTED_MISSING HA26); H42 policy docs traced to sibling FireFlow repo ../reddit-clone/backend/ (MOVED-external, correction proposed not applied); negative controls (planted missing caught, empty=RED); CLM-01 ENFORCED + CI step (19.1s); Brief probe; delta/full PASS (755/3) |
| H86 | Retention & DSAR Mechanics (configurable) | **complete** (86-1–86-10 MET; full PASS; periods PLACEHOLDER-FOR-COUNSEL) | 2026-12-15 | privacy.py: generated 14-store data map, retention config (7 classes, all placeholders, none decided), dry-run expiry (approval-gated execution, prior copy + audit), DSAR locate/export/erase scratch-proven — chain-safe redaction (dsar_redact events, verify green; raw scrub breaks = negative control), suppression minimised to hashes and still honoured after erasure; non-erasable list with alternatives (kernel/jobs/backups/exports/external FF); PRIV-01 guard + CI step; counsel brief §2 updated; live economy logical hash identical 21ddef50; delta/full PASS (762/3) |
| H87 | Diagnosis III: Capital Dynamics & Delhi Capital-Proxy Memo (design-only) | **complete** (87-1–87-10 MET; full PASS; strike 2 NOT spent, recommendation WAIT) | 2026-12-15 | Hashed prereg d7bb81e7; diagnostics (job-4ab4095a) + oracle (job-a8399a23): H-K0 REFUTED (KY0 exact vs PWT, K0 oracle inert MAPE 30.916% invariant), H-KA SUPPORTED (implied investment 0.01–0.06 vs csh_i 0.16–0.29, KY drifts 0.64×), H-CAL REFUTED (K0 rescale removes 4.3% of urban overshoot); opposite signs = two accumulation regimes -> K6a/K6b cards; proxy memo (A retained/D now PRO; no Delhi stock series exists; DES public GFCF fragment only); 2024-origin init-refusal flagged; ext hash identical; delta/full PASS (774/3) |
| H88 | Must-Be-True Ledger Completion & H14 Reconciliation | **complete** (88-1–88-10 MET; full PASS) | 2026-12-16 | Ledger v0.1 (schema 1.1): sensitivity+source_status on all 12 rows, gate stamp 3/11 (expected 3.2, range [3,4]) beside pace table; R-10/11/12 NOT AVAILABLE with exact reasons+builds (R-11 observed energy-pc median 0.0710/yr measured; widened E samples birth/death yet 0 dual-pass); H14 reconciliation pre-registered (hash 454b04bf): archived H10 config on current engine 0/512 (max 74.1<100; H10 era 5/512) — config axes exonerated (keys inert A=B, seed, widened, hybrid; robust seeds 0-2/n2048 max 79.9), verdict UNATTRIBUTED engine-drift residual, bisection NOT FEASIBLE in scope; jobs job-b9fbba82/job-fa6280e1; model_city+registry sha pinned, ext hash unchanged; delta/full PASS |
| H89 | Self-Map Truth II: Register Pillar-Measuring/Acting Capabilities, Fix Doc Conflicts, Anchor Remaining READMEs | **complete** (89-1–89-10 MET; full PASS) | 2026-12-16 | Registry 77→88 (+11 governance caps: claim_strength, gate_suite, units_layer, must_be_true_ledger, orchestrator, deliverable_audit, state_brief, mission_coverage, rules_registry, closure_verifier, privacy_dsar act/economic_capacity; ACTIVE 28, cross_cutting 60, UNK 14); ACTIVE-requires-consumers guard + negative control; INFRA sim/ops groups synced both copies; F-04 parity re-projected fa2771e11da4; matrices split ACTIVE measure/act (no pillar has ACTIVE measure; CCI index stays PARTIALLY_ACTIVE); C1–C3 resolved doc-side, C4 open with owners; parity 8→10 PASS (355 anchors); no activation/deprecation, frozen untouched |
| D_001 | Close-prep operational verification | **complete (AC-C01 MET ×4; AC-X08 closed on live MCP evidence)** | 2026-12-17 | Batch 11 standby-authored (D); approved 2026-12-17. Live post-restart pie.handout_close_prep: non-empty row, all fields propagated, iteration_spec exact round-trip. Server restarted 2026-12-17 10:06:43 after tool/route edits; catalog declares all fields. |
| D_002 | Truth-sync / RIDS residual close-out | **complete (AC-C02 safe half MET; AC-G03 remains PARTIAL — gated rows to D_005)** | 2026-12-17 | Batch 11 standby-authored (D); approved 2026-12-17. Safe checks all green: pack excerpt H85-H89/no H27-H33, rules 55/47 rc0, parity rc0 PASS=10, ci delta 327 pass + 1 doc-anchor fix nodeid green. Freeze extra reclassified allowed extension, manifest unchanged. |
| D_003 | Decision packets: bisection vs reality loop | **complete (packets authored; PARKED — awaiting human selection)** | 2026-12-18 | Batch 11 standby-authored (D), packets delegated+verified by M; approved 2026-12-18 (packet authoring only). Identical 10-field packets A/B, canonical triple 5/512 seed7 -> 0/512 replay, X dissent verbatim, both settling-evidence statements, selection form awaiting operator. No git run; freeze hashes unchanged. |
| D_004 | Gate integrity + human operations gate | **complete (spec/checklist authored; OPEN/NOT EXECUTED items remain human actions)** | 2026-12-18 | Batch 11 standby-authored (D), delegated execution verified by M; approved 2026-12-18 (authoring only). SF-16 OPEN confirmed in brief; INIT_REFUSED probe spec + named negative control; unfreeze request draft (role-named reviewers, recovery plan); timer/D1 human checklist with 3 post-enable evidence fields. No service enabled, no gate edit. |
| D_005 | Governance decision register packet | **complete (REG-01..26 authored; all dispositions remain human/counsel)** | 2026-12-18 | Batch 11 standby-authored (D), delegated execution verified by M; approved 2026-12-18 (register authoring only). 26 REG rows incl D_002 gated echo, ORG-D01..D07/D16, ADR-H83, cross_cutting, CCI + AC-M04, six C4 owners, counsel-gated retention, ORG-02 bypass, AC-M06, AC-X03 stance. Zero governed files mutated (manifest diff added-only). |
| D_006 | Packet A execution: read-only bisection | **complete (attributed: 787545e demand-mode defaults; envelope loss by default switch)** | 2026-12-18 | Authorized 2026-12-18 (recorded in D_003 Operator records). Prereg hashed pre-replay. Git-sha table: anchor 8ee831f GOOD 5/512 exact, 787545e first BAD 0/512, later commits inert. Ablations: both resources modes forced legacy restores 5/336 exactly; productivity/shocks/previews/advance_common exonerated. Attribution drafted in D_006_evidence.md, NOT applied. |
| D_007 | Packet B execution: reality-loop fixture design | **complete (design authored+verified; implementation NOT authorized)** | 2026-12-18 | Authorized 2026-12-18 (Packet B entry in D_003 Operator records; Packet A complete first per A-first selection). Design names KernelDB.save_semantic_node into semantic_nodes (single SQLite), retrieval_engine.search with load_node_from_disk hydration, simulator-mismatch negative control, R-05 direct scoreable (R-10/11/12 excluded NOT AVAILABLE), explicit falsification target. No implementation, no git, freeze intact. |
| D_008 | Resources mode explicitness fix | **complete (absent resources block defaults legacy; archived parity restored)** | 2026-12-19 | Implemented by D (delegated), verified independently by M. One-line fix: energy.py normalize_mode default demand->legacy (materials.py imports it, unchanged); explicit modes respected. Archived replay parity exact vs anchor masks (dual1000 5/512 mask 18e94dd2...); 2x2 ablation reproduced. Ledger application remains gated follow-up. |
| D_009 | Packet B implementation: sink-only reality-loop fixture | **complete (fixture loop observed synthetic; scratch rows cleaned)** | 2026-12-19 | Design D_007 executed under operator approval 2026-12-18. Canonical add_node write, retrieval rank1 score 0.75 simulator-discriminated vs negative control, decision D007_DECISION.json (fact 0.12 vs R-05 required 0.998: synthetic_fact_below_required), both scratch nodes deleted with SQL proof, ledger/recon hashes unchanged. |
| D_010 | Attribution application to h88_reconciliation.json | **complete (ATTRIBUTED; metrics sha unchanged)** | 2026-12-19 | Applied by M 2026-12-18 under operator approval; D sign-off + IMP-D66 normalization 2026-12-19: attribution_pending replaced by attribution (commit 787545e, iteration 125); metrics subset sha256 8a2596faca033753 identical pre/post asserted programmatically; file sha256 e5467a12ad453df8 supersedes sign-off hash (metrics identical); dispositions NO REG-01..26 row, ledger bookkeeping only. PLAN_STATE row added 2026-12-19 (Gemini ARCH-OPT check G_HELIUM_CHECK.md catch 1). |
| H70 | Revenue-readiness data truth | **complete** (70-1–70-9 MET, 70-10 PARTIAL: delta gate PASS, full record retained-fail with all failures fixed/rerun — see §10) | 2026-12-13 | Provenance trace: seed source kind overwritten by collector in discovery.normalize_raw, then dropped by revenue_job persist field list (source='' ×20); fix carries source/source_ref/source_date/contact_type end-to-end (press stays press), write-time rejection (make_prospect + ledger), skipped-reporting in collect(); approved backfill (dry-run listed all 20, executed on recorded approval) fills source press14/directory4/marketplace2 + source_ref, rewrites canonical IDs, tags unit:pie_operator (D14), prior values stored + restore tested; readiness g1_readiness/2 triage (probe/human-input/decision + exact needs per item, needs_input=5), human_inputs.template.json shipped empty (filled copy absent; flip tests), sender=identity+postal, capacity=executors+hours; scratch FireFlow preflight (own runPreflight on sqlite-backup copy, live logically unchanged, ok=false 7 fail/3 pass honest, live item stays UNKNOWN); cross-process ≤7d freshness + age_days in Brief + orchestrator job definition (worker disabled); decision pack #1/#2/#3/#8/#9 executed/recorded same session (72-row quarantine moved reversible, provenance.json set, D2 sink-only/D3/D5/D10 decided); ci_local --tier delta PASS, --tier full 668 passed with 4 failures all fixed + nodeid-rerun pass (secret-scan .env alignment deviation documented) |
| H71 | Closure burn-down II & safeguard non-vacuity audit | **complete** (71-1–71-9 MET, 71-10 PARTIAL: delta PASS, full at batch close) | 2026-12-13 | 17 unverified S2 closures now named-checks (closure_checks_h71, behavioral+negative controls): 16 VERIFIED, OPS-04 PARTIAL — DEFECT found: claimed hash-chained audit did not exist in audit_log.py; fixed (additive prev/entry SHA-256 chain + verify_chain, tamper/delete detected, 471 legacy rows honestly unlinked), economy approvals-table chaining remains the gap; closures 43/43 checked 0 unverified (38V/5P/0F in Brief burndown); nonvacuity helper + safeguard_audit inventory (18 rows: 16 PASS/1 RED stale-full-record/1 AMBER live-preflight in Brief §safeguards); empty-target RED wired into secret_scan/db-copy/doc-parity; durability surfaces drill ledger leg (H66 residual silent path closed); registry evidence_metric+min_evidence on all 48 rules meta-guard-enforced; MANUAL→guard ×3 (PR-04 schemas single-source, PR-07 vault sha256 61/61, HI-05 episode auto-register) → 36 ENFORCED/0 BROKEN; ci_local --tier delta PASS |
| H58 | Units & dimensional-consistency layer (boundary-only) | **complete** (S1–S10 MET) | 2026-12-10 | Pint **0.25.3 BSD** pinned (0.26.x needs py≥3.12, host 3.11); new `ext/units_layer/` (quantities/conversions/boundaries/gaps/audit — named to avoid shadowing H17 `ext/units.py`, regression-tested); coverage: gate anchors 4/4 declared, start-state 4/6, parameters 16/132 declared (102 inferred, 14 undeclared), state vars 4/10, outputs 5/6; 8-gap ledger VoI-ranked (labour anchor #1, materials #2, energy-flow price #3); fail-closed mismatch tests raise with names+units; perf guard median-of-3 @1e4 382–409 vs H09 373.2 steps/s (85% floor, deviation documented); audit CLI → `data/reports/units_audit.json`; registry rule U-01; Brief `rules.units` probe |
| H57 | Provenance-stamp completion at the economy boundary | **complete** (R1–R10 MET; R2 fee/template values honestly `_UNKNOWN` until human sets file) | 2026-12-10 | `stamp()` now 5 fields (app_commit/fee/template/model/manifest); file-primary fee source (human decision 2026-12-10, env overrides, no value invented); loud UserWarning + Brief `rules.stamps` probe (runtime findings 3/5 fields known); `fiscal_runs` additive migration snapshot-verified (`economy_pre_h57_20261210T143142Z.db`, counts unchanged, 0 legacy rows to mark — scratch-tested `_UNKNOWN_HISTORICAL`); Unit-required fiscal writes (bridge scenario exemption explicit); stamps on proposals (FF tolerates extra key, verified read-only), kernel events/signals, digest, funnel; INT-06 probe → VERIFIED; ID-map procedure documented in CONTRACT §6 (live map still exactly delhi/kanpur) |
| H56 | Stateful & property-based invariant harness | **complete** (Q1–Q6, Q8–Q10 MET; Q7 NOT ATTEMPTED — PIE-only by human choice, FF money-plane leg deferred) | 2026-12-10 | Hypothesis **6.170.40 MPL-2.0** dev-only; 6 stateful machines + claim-ladder property over scratch: outbox drain/replay/restart/FF-down, pilot stage-order/idempotency/opt-out/agent-money, outreach 7d cap+gate, approvals separation-of-duties/tier-3 dual, provenance weakest-tier+anchor bans, data-use disjointness, frozen claim ladder read-only; 3 scratch mutations all caught (ack omission = H54 class, opt-out removed, cap always-ok) with counterexamples in `H56_mutation_records.md`; fast profile derandomized (+25 s fast tier, 90.5 s), deep profile pass 35.3 s recorded in State Brief; no real defect found; machines linked to H55 rule IDs in registry `invariants` |
| H55 | Policy-as-code: rules registry, boundary contracts, closure verification | **complete** (P1–P10 MET except P7 PARTIAL — 4 of top-11 probes PARTIAL by design/open decisions; see handout §10) | 2026-12-10 | `rules_registry.json` 39 rules (19 ENFORCED/5 PARTIAL/15 MANUAL/0 BROKEN); Import Linter **2.17 BSD** pinned (`requirements-dev.txt`), 4 forbidden contracts KEPT (`.importlinter`), scratch-violation test breaks contract; restored missing `tests/test_integration_contract.py`; closures **11/43 checked, 32 UNVERIFIED** most by severity; 3 guards (descriptor, Unit-tag ratchet baseline, closed-without-check); 4 AST cycles reported incl. debate→`question_ops._pending`; amendment diffs only (PROJECT_RULES untouched, D6 proposal pending); State Brief `rules` section; CI step + fast tier wired |

Deferred until H20 passes (not numbered): learning curves and
demand engine, agent-derived governance, real FF data collection,
agent-driven economy/governance trials. (Shock library delivered as H25.)

Handouts `H01_base.md` and `H02_data_vault.md` exist in
`system_devpt_reports/sim_twn/` at this date; later titles are taken from the
H01 sequence list.

## H01 decisions

- Shared provenance lives in `modules/common/provenance.py`; it adapts
  `digital_twins.city_state` (truth tiers, field dicts) instead of duplicating
  or editing it. `modules/economy/provenance.py` is a different concern
  (economic regime stamps) and was left alone.
- Anchor rule: `observed` and `derived` may anchor; `imputed`, `placeholder`
  and `missing` may not, and asking otherwise raises `ValueError`.
- Run folder: `$PIE_DATA_ROOT/runs/<utc-stamp>-<6hex>/` with `config.json`,
  `run.json`, `seed.txt`, then `outputs.json`. `load_run` is read-only.
  `data_manifest_version` is `null` until a vault manifest with `version` exists.
- Frozen guard: `scripts/ops/freeze_manifest.py` writes
  `system_devpt_reports/sim_twn/frozen_manifest.json` (SHA-256 of every file
  under TWN and `popula_dyn/`). Test `tests/test_frozen_files.py` fails on
  changed/missing entries. New files are allowed (extension), so untracked
  additions are reported but do not fail. Manifest regeneration is a manual,
  user-approved step.
- Test harness: `pytest.ini` declares `tests/`; `scripts/ops/run_tests.py` is the
  single command (pytest when installed, unittest otherwise).
  `tests/__init__.py` was added so `-t .` discovery works.
- Dev docs live in `system_devpt_reports/sim_twn/` (`PLAN_STATE.md`,
  `README.md`, `frozen_manifest.json`), not in a repo-root `docs/`; that
  follows the existing `system_devpt_reports/` convention.

## H02 decisions

- Vault root `data/vault/`; `manifest.json` has a top-level `version`
  (`v0.1.0`) plus `schema: observation/v1` and a `sources` list. This is the
  string `run_store.data_manifest_version()` records.
- Observations are JSONL per city, opened only in append mode. Deterministic
  ids make re-ingest idempotent; corrections must use `supersedes`, and a
  second correction of the same row is refused. Missing rows are absent, never
  stored as zero.
- Raw snapshots live under `raw/<source_id>/<retrieval_date>/`. Ingest uses the
  series manifest's `checked` date (2026-11-06) for all four H02 sources so a
  re-run is deterministic; the adapter snapshot is code, not a fetched number.
- Field registry: ten TWN fields plus demographic, welfare, economy, space and
  materials groups. All default to `missing`; only population,
  industrial_units, road_km and municipal_budget_cr are `used_by_model`.
- Scope lives in the vault. `export.anchor_rows()` refuses non-city scope by
  default and never exports imputed/placeholder rows; override is explicit.
- Quality score = truth score × confidence − 0.1 per flag (floor 0). Flags are
  informational and never alter or drop a value.
- Ingest source ids: `twins_series_<city>`, `twins_series_manifest`,
  `adapter_<city>`, `city_adapters`.
- Acceptance: vault coverage equals `twin_coverage.py` — Delhi 4 observed /
  5 placeholder / 1 missing, Kanpur 3/5/2; re-ingest appends zero rows.

## H03 decisions

- New SIM code only in `popula_dyn/ext/`: `forms.py`, `constraints.py`,
  `population.py`, `aggregate.py`, `scenarios.py`, `params/model_city.json`;
  CLI at `scripts/sim/engine/run_bottleneck.py`; tests at `tests/test_bottleneck.py`.
  The module README was moved to
  `system_devpt_reports/populaDyn_simu/ext/README.md` (user direction,
  2026-11-08), with the detailed 5,000-run report beside it.
- `scipy==1.17.1` installed in `myenv` (user-approved) because H03 explicitly
  requires `scipy.stats.qmc`; numpy-only sampling was not needed.
- Constraint catalogue is one record type for all eight entries. Every entry
  enters the same `supply / need` potential and CES; the binder is chosen by
  numerical shadow price among ~fully utilized constraints. Adding a constraint
  is a JSON edit.
- Initial stocks, mechanisms and ranges live in `params/model_city.json`,
  tagged `hypothesis` / `not_data`. No file under `digital_twins/` or
  `popula_dyn/` was edited.
- Sustainability definition: final population >= 0.9 x peak population **and**
  final fertility index >= 0.5. 100x and 1000x reach are separate flags;
  `dual_pass_Tx = reach_Tx AND sustainable`.
- `population.mechanisms` is mandatory (no default); `[]` means baseline only.
  Stress signals are always measured so social-withdrawal can be selected
  alone; only chosen mechanisms change fertility.
- Sobol/LHS sampling is vectorized over scenarios. 5,000 scenarios store one
  record per scenario through `run_store`; measured runtime 0.6 s.
- Shipped ranges were widened so the 1000x target is attainable (near
  Cobb-Douglas substitution, high reinvestment/learning, near-closed-loop
  materials). In 5,000 scenarios: sustainable 83.4%, 100x reach 77.5% /
  dual 65.0%, 1000x reach 1.0% / dual 0.9%. This is a hypothesis envelope, not
  an empirical forecast.
- Simplifications: initial constraint stocks are fixed placeholders (only
  `params` are sampled); demand is endogenous and labor uses aggregate
  participation, so those two rarely bind; finance reuses capital collateral;
  mechanism update equations are keyed to the eight core names, so a new
  constraint joins the CES/binder but stays fixed unless a mechanism is added.

## H04 decisions

- New code only in `popula_dyn/ext/`: `packs.py`, `policy_adapter.py`,
  `claim_adapter.py`, `adoption.py`, `transformation.py`; CLIs at
  `scripts/sim/engine/run_futuristic_sweep.py` and `scripts/sim/engine/run_transformation.py`; tests
  at `tests/test_futuristic.py` (19 tests). No frozen file edited.
- Packs are config overlays, not a second engine. `agrarian`/`urban` are
  `hypothesis`; `futuristic` is `MECHANISTIC_SCENARIO`. Adoption interpolates
  every override as `urban + adoption * (target - urban)`, so
  `futuristic(0) == urban` exactly (test compares multiples, population, binder
  sequence and sustainability).
- Policy registration is adapter-only: `policy_domains()` returns a merged
  copy of `DOMAIN_MECHANISMS`; `compile_policy()` dispatches futuristic
  mechanisms locally and leaves the frozen compiler unchanged.
- `claim_adapter` prepends `MECHANISTIC_SCENARIO` and downgrades any stronger
  claim for `domain/kind` futuristic or transformation. Frozen
  `claim_strength.check()` is wrapped, not edited.
- Adoption sweep at 41 points: final binder stays `materials`; growth jumps are
  logged at 0.03, 0.62-0.65, 0.68-0.73 and 0.80-0.83; final multiple 2.6 →
  83.6; all points sustainable; no 100x point at 50 years. The post-0.60
  non-monotonicity is a materials-recycling oscillation, not an empirical tip.
- Transformation state: legacy/futuristic stocks for five capital types,
  retraining pool, unemployment, stranded assets, transition debt. Upkeep only
  replaces retired units (cannot expand legacy), debt has maturity and a
  1.5x-output cap (excess recorded as restructured), and the H03 production
  layer reports multiple/binders/population. Policies `slow`/`balanced`/`fast`
  control transition speed; fast overshoots and ends lower than balanced.
- Starting state: vault population for Delhi/Kanpur (observed census 2011),
  else model city; only population and capital are scaled, so other stocks
  remain model-city placeholders. Stored: sweep `20261109T090322Z-1703e6`;
  model `20261109T090328Z-a34529` (1533x), Delhi
  `20261109T090329Z-31cc66` (169x), Kanpur `20261109T090331Z-250ff6` (682x).
- Invented parameters: `FUTURISTIC_TARGET` and `AGRARIAN_OVERRIDES` in
  `packs.py`; `DEFAULT_POLICY`/`POLICIES`, capital split, quality and
  weights in `transformation.py`. All are scenario assumptions, not data.
- Known limits: futuristic/transformation results are not calibrated;
  unemployment stays zero because output growth outpaces automation
  displacement in these parameterisations; city paths are population-scaled
  model cities, not calibrated city models.

## H05 decisions

- New code in `modules/data_vault/fetchers/` (`base`, `xlsx`, `names`,
  `census_ua`, `census_district`, `rbi_nsdp`), `modules/data_vault/tiers.py`,
  `scripts/vault/fetch_cities.py`, `scripts/sim/twins/city_coverage_matrix.py`; tests in
  `tests/test_city_library.py`. No frozen file edited.
- City ids are `<ua-slug>_ua` so H02's `city_delhi`/`city_kanpur` rows are
  untouched. H02-vs-UA population differences (Delhi -440,169; Kanpur +150,496)
  are logged in `fetch_log.json` conflicts; both definitions are kept.
- Sources that worked: Census PCA11-UA-00 XLSX (298 UAs; level-0 totals used),
  Census A-01 XLSX (state/district population, area, density), RBI Table 19
  HTML (state per-capita NSDP, latest non-`-` year). CPCB/ASI/MoHUA/NITI were
  not fetched; matrix shows those fields as missing.
- RBI XLSX is blocked by an F5 challenge; the publication page embeds the same
  table as HTML and is parsed instead. A dynamic HTML page can change sha256;
  the registered snapshot is kept and parsing uses it, so observations still
  verify.
- Registry v2 adds `literacy_rate`, `sex_ratio`,
  `workforce_participation_rate`, `sc_share`, `st_share`, `nsdp_per_capita`.
  City shares/ratios are `derived`; density/area are `district` (or `state`
  fallback) scope; NSDP is `state` scope. A district value is never city scope.
- District join order: name match inside the UA's state, then largest
  constituent town with a real district code, then state fallback. Delhi has no
  name match, so it uses the largest constituent's district (South West);
  Mumbai/Chennai/Kolkata use name matches; Kochi uses Ernakulam.
- Tier rule `tier-rule-v1`: standardised `log1p(population)`,
  `log1p(nsdp_per_capita)`, `log1p(density)`, seeded k-means++ (`seed=0`, k=3),
  clusters labelled `tier_1/2/3` by mean population. Chennai is ambiguous
  (nearest/second ratio 0.99). Missing tier features use the column median for
  clustering only and are recorded in `features_imputed`.
- Stored: `cities.json` (20), `tiers.json`, `fetch_log.json`, observations
  `*_ua.jsonl`, raw snapshots `raw/<source_id>/2026-11-10/`. Re-runs append
  zero rows; `--offline` verifies all three sha256 and reproduces the library.
- Known limits: 2011 census is the newest UA total; UA ≠ municipal boundary;
  no UA area (density is coarser); income is state-level current prices;
  Hyderabad's 2011 UA sits in undivided Andhra Pradesh, so its post-2014 NSDP
  may refer to Telangana (noted in `cities.json`); no imputation (H06).

## H06 decisions

- New files: `modules/data_vault/impute.py`, `modules/data_vault/anchor_guard.py`,
  `scripts/vault/impute_report.py`, `tests/test_imputation.py`. No frozen file edited.
- Model: ridge per field on standardised `log1p(population)`,
  `log1p(nsdp_per_capita)`, `log1p(area_km2)` plus tier dummies. Training rows
  are city-scope `observed`/`derived` only; placeholders are never donors.
  `lambda=1.0`, no random component; LOO is deterministic.
- Eligibility: `scales_with` must be `pop`, `income` or `area`. `none`,
  `governance` and thin/undeclared scales are never imputed.
- Gates: ≥5 donors, LOO MAPE ≤50 %, interval coverage ≥70 %. Intervals are
  ridge `mean ± 1.96·se`, clipped to the registry range; they are not empirical
  quantiles.
- Accepted: household_size (MAPE 7 %, coverage 95 %), literacy_rate (4/90),
  sex_ratio (5/95), workforce_participation_rate (8/95), sc_share (50/90).
  Fills: Delhi and Kanpur only (the UA pool already has these fields).
- Rejected: `st_share` (MAPE 818 % from zero inflation); all infrastructure
  fields (`road_km` 1 donor, `industrial_units`/`municipal_budget_cr` 2 donors,
  the rest 0). Ineligible: `air_quality_pm25`, `employment_rate`,
  `energy_reliability`, `power_supply_hours`, `safety` (none/governance).
- Written rows: truth `imputed`, `year=None`, interval, donor pool, method,
  LOO score, `usable_as_anchor=False`, source `impute-pooled-v1`. The method
  config is a checksummed raw source. Re-runs append zero rows while values
  are unchanged.
- Kanpur backmap: single-donor Delhi scaling gives `road_km` 3,067.68, but
  there is no observed Kanpur `road_km` to validate and pooled `road_km` is
  rejected (1 donor); `power_supply_hours` has no observed donor at all.
  Status `refused`; no unvalidated value written.
- `anchor_guard.from_fields()` wraps frozen `calibration.from_fields` and
  rejects imputed/placeholder/missing/unprovenanced rows before delegation.
- Known limits: 20 donors per field is a small pool; sc_share is borderline at
  the 50 % gate and its interval is wide; per-tier MAPE for tier_3 sc_share is
  58 %, above the field's own gate, so treat that tier's fills as weak.

## H07 decisions

- New files: `modules/model_discovery/storage.py`, `graph.py`, `hypotheses.py`,
  `registry.py`, `promotion.py`, `causal_guard.py`, `roles.py`, `loop.py`,
  `scripts/sim/discovery/smde_status.py`, `tests/test_smde_core.py`. No frozen file edited.
- State root: `data/discovery/{graph,hypotheses,models}.json`, overridable by
  `path=` or `root=` on each store and by `PIE_DATA_ROOT`. One JSON document
  per store, atomic writes; no second persistence path.
- Graph: nodes are registry fields plus sim variables. Edge kinds are
  `correlational`, `causal_candidate`, `causal_identified`, `assumed`.
  Retirement sets a flag; nodes and edges are never deleted.
- Hypotheses: statuses `open/supported/refuted/inconclusive`; status changes
  append history. Competing groups support H03 fertility mechanisms A-D via
  `create_competing_group`.
- Registry: `(model_id, version)` is immutable; re-registering raises. Content
  hash covers specification/provenance/sets/parameters/error, not evolving
  status. Status only moves `candidate -> validated -> promoted`; rollback
  re-promotes an earlier version and appends an event.
- Promotion gate: held-out error must be strictly better than the incumbent
  (optional tolerance); all applicable attacks must survive; at least one
  assumption is required. Decisions carry `checks`, `blockers`, `notes` and the
  raw attack result. `promote_if_allowed` is the only convenience that calls
  the registry, and only after a `promote=True` decision.
- Frozen attacks: `falsify_run` (seed shift, birth perturbation, halves) and
  `falsify_policy` (seed, magnitude, half, placebo) are usable through
  `frozen_run_attack`/`frozen_policy_attack`. Data-only candidates have no
  levers and must pass `not_applicable(reason)`; the decision records that as
  N/A, not as empirical evidence.
- Causal guard: only `causal_identified` edges allow policy-effect wording.
  `causal_candidate` is explicitly not enough. Claims with no evidence edge
  and effect language are rejected.
- Roles: eight deterministic stages; `validation` calls the promotion gate
  when a candidate is in context. LLM hooks are injected callables, off by
  default (`use_llm=True` is required).
- Loop: stages build -> simulate -> compare -> locate_failures -> propose ->
  test_independent -> promote. Missing hooks are skipped; promotion is refused
  unless the independent test stage returned `validated`/`passed`. H08/H12
  attach builders and proposers.
- Open items carried forward: graph path queries, automatic hypothesis
  generation, and hashing generated model files at H08 registration.

## H08 decisions

- New files: `model_discovery/mechanisms.py`, `fit.py`, `validation_lab.py`,
  `experiments.py`, `codegen.py`, `scripts/sim/discovery/fit_links.py`,
  `tests/test_model_generator.py`; generated `firms_per_1000_v1.py`. No frozen
  file edited; no new libraries (numpy/scipy only).
- Forms: `linear`, `log_log`, `saturating`, `threshold`, plus declared
  `lagged` that refuses cross-sectional data. H03 form names are recorded in
  `FormSpec.h03_form`; emitted code plugs in via `forms.register`, not by
  editing the engine.
- Fit: ridge with tier intercepts as partial pooling; nonlinear forms use
  bounded `least_squares`; `stlsq()` provides numpy sequential-thresholded
  least squares. Selection uses LOCO MAE when ≥4 cities, else BIC and an
  `exploratory_insufficient_cities` label.
- Families: linear/nonlinear forms, constant system-dynamics reference,
  population-only ABM reference, and random forest only when `sklearn` exists
  (absent here). References are reported but never emitted as mechanisms.
- First link: `firms_per_1000 = industrial_units / population * 1000`. Only
  Delhi and Kanpur have city-scope `industrial_units` (2 rows); the other 20
  cities lack it. Income is state-scope, matched through UA aliases.
- Result: linear wins by BIC on two points (exploratory only), in-sample MAE 0,
  LOCO refused, frozen falsification N/A. Emitted
  `generated/firms_per_1000_v1.py`, registered candidate `firms_per_1000@v1`,
  added correlational graph edges. Not promoted; registry current is null.
- Codegen is deterministic (no timestamps), refuses to overwrite a different
  file at the same version, and identical re-emission is a no-op. Header carries
  source rows, truth tier, confidence, fit error, manifest version, form,
  equation, assumptions and limitations.
- `experiments.synthetic_recovery()` recovers a noisy power law; historical
  backtest and scenario simulation are hooks only (H12/engine injection).
- Open risk: the two-point first-link fit is not evidence. More city-scope
  `industrial_units` rows are required before LOCO/promotion are meaningful.

## H09 decisions

- New package `codebase/modules/simulators/popula_dyn/ext/humans/`: `agents.py`,
  `typology.py`, `brain_map.py`, `welfare.py`, `decisions.py`, `social.py`,
  `demography.py`, `evidence.py`, `fidelity.py`, `data/behaviour/evidence.json`;
  CLI `scripts/sim/humans/benchmark_agents.py`; tests `tests/test_human_core.py` (10).
  No frozen file edited; no new libraries.
- Agent state is struct-of-arrays. Traits, body fields and mixed fields draw from
  three independent `SeedSequence` streams, so swapping a typology changes only
  trait values (plumbing test asserts every other field is identical).
- Default traits are the seven named in the handout; all in `[0, 1]`.
  `AgentState.grow()` appends newborns; expectation mode uses fractional mass,
  person mode uses unit weights.
- Typologies: `Null` (null model), `BigFive` (tagged `unvalidated_proxy`),
  `Zodiac` (tagged `unvalidated`, offsets only in `ZODIAC_TABLE`, imported
  nowhere else), `Cluster` stub. The permutation test measures eta² against a
  shuffled null and logs to the H07 lab or `data/discovery/typology_tests.json`.
  No claim that zodiac affects behaviour.
- `BrainMapPrior` is reserved: `available()` is False and use raises. No neural
  or user data.
- Welfare: nine dimensions, no single score unless explicitly enabled with
  weights; group means are reported instead.
- Decisions: seven vectorized logistic rules with Gumbel noise scaled by
  `1 - rationality`; coefficients are hypotheses, not fitted effects.
- Social: padded sparse ties, candidate-based formation (proximity + similarity
  + trust), decay, diffusion, synchronous label propagation, Dunbar cap 150.
- Demography reuses the H03 `population.fertility_multiplier` mechanisms so
  signals stay identical. Cross-check against `AggregateModel` (20 years,
  `record_every_years=1`, `demographic_transition`): max relative error
  `4.2e-13` against tolerance `1e-6`. Trait fertility modifiers are off by
  default (`trait_weight=0`), keeping the equality exact; enabling them is a
  labelled hypothesis.
- Evidence library: 9 entries (6 strong, 2 mixed, 1 disputed) plus 1 excluded
  (Stanford prison). Effect sizes are stored as `null`; `prior_for()` returns
  the weakest matching grade and an explicit caveat.
- Fidelity keeps one representative per age-band/sex cohort with cohort mass as
  weight; `variance_retained()` reports the between-cohort share per trait.
- Benchmark (`seed=0`, 3 iterations): 373 steps/s at 1e4, 30 steps/s at 1e5;
  stored in `system_devpt_reports/populaDyn_simu/ext/humans_benchmark.json`.
- Docs: `system_devpt_reports/populaDyn_simu/ext/humans/README.md`; the code
  directory stays doc-free per the repository rule.

## H10 decisions

- New package `codebase/modules/simulators/popula_dyn/ext/analysis/`:
  `sensitivity.py`, `regimes.py`, `must_be_true.py`, `ablations.py`,
  `agent_runs.py`, `transformation_report.py`; scripts `run_regimes.py` and
  `run_transformation.py --welfare`; tests `tests/test_analysis_tools.py` (9).
  No new libraries: SALib and scikit-learn are absent, so Sobol is a
  Saltelli/Jansen design over `scipy.stats.qmc.Sobol` and the tree is a small
  deterministic CART.
- Sensitivity objective is `final_multiple`; ranges are the H03 config ranges.
  Parameters below total index 0.01 are proposed for dropping, never silently
  removed. Ishigami indices are recovered in tests.
- Regimes compress binder sequences to ordered token codes, cluster by normalized
  edit distance (seeded), label by medoid endpoints, and fit a small tree to the
  regime label. Rules are predictive; duplicate labels (`#2`, `#3`) mean same
  endpoints with a different middle.
- “What must be true” reports necessary bounds inside the sampled envelope and a
  separate `sufficient` flag. If a target is never reached the result is
  `reachable: false`; no recipe is invented. Conditions are not causal.
- Ablations rerun `density_form`, `transition_form` and `role_form` over
  `linear`, `power_law`, `saturating`, `threshold`. Direction-stable metrics are
  kept; `magnitude_stable` requires a spread of at most 0.10.
- Selected aggregate scenarios are rerun deterministically and fed through H09
  demography. Expectation mode must match the aggregate; stochastic person mode
  is allowed to diverge and is marked unmatched. `equivalence_check` compares
  urban with `futuristic(adoption=0)` at aggregate and agent level with tolerance
  `1e-9`; observed worst difference is `0.0`.
- City reports use the H04 transformation model from the H02 vault start state.
  Vault provenance is carried through; non-`observed` fields are listed as
  priors. Welfare is a documented deterministic mapping of aggregate signals,
  not a measurement. Every claim goes through `claim_adapter.enforce`, so the
  effective strength is always `MECHANISTIC_SCENARIO`.
- Recorded results (n=512, seed 7): top total indices `materials_recycling`
  0.844, `substitution_sigma` 0.436, `materials_extraction` 0.199; 14 parameters
  proposed for dropping. Four binder regimes, dominated by
  energy→materials. 100x dual pass 336/512 (65.6%); 1000x 5/512 (1.0%) with
  `materials_recycling >= 0.998`, `substitution_sigma >= 0.941`,
  `density_stress_weight <= 0.338` sufficient in-sample. Delhi 169.9x and Kanpur
  686.4x after 50 years; both sustainable and dual-pass 100x, neither 1000x.
- Stored runs: regimes `20261111T121706Z-3804fa`, Delhi
  `20261111T121129Z-150b10`, Kanpur `20261111T121129Z-db3c9d`.
- Docs: `system_devpt_reports/populaDyn_simu/ext/analysis/README.md` (tools,
  report format, how to read regime output). The handout’s root `docs/` note was
  satisfied there, keeping development docs under `system_devpt_reports/`.

## H11 decisions (scoped, 2026-11-12)

- Keep the existing 20-city library. Tasks 1 (top 100) and 2 (world cities)
  are deferred by user decision; no `cities.json` change and no world fetchers.
- Delhi series uses published PDFs, parsed with poppler `pdftotext -layout`
  (`fetchers/pdf.py`); no PDF Python library installed. XLSX files on the DES
  pages are metadata-only, not data tables.
- Three sources: `des_stat_abstract_2024` (census population + decennial
  indicators 1981-2011), `des_sdp_delhi_2025_26` (new series 2011-12..2025-26),
  `delhi_econ_survey_2003_04` (old series 1993-94..2002-03).
- All rows are NCT Delhi `state` scope, not the 2011 UA. They are written to
  `delhi_ua` only; `city_delhi` and H02/RBI rows are untouched.
- Population after 2011 is an official NCP projection: truth `derived`,
  `usable_as_anchor=False`, method recorded. Census population stays observed.
- No interpolation. Missing years are absent; `series_notes.json` records the
  window, breaks, gaps and the RBI/DES 2011-2024 overlap.
- Pre-1993 income is logged as `unavailable`: only Economic Surveys from
  1999-2000 onward are digitised, and all of them use the 1993-94 or 2011-12
  base. No value typed from memory.
- Raw PDFs are stored verbatim (10.1 MB raw, 10.4 MB of files); checksum
  fidelity wins over compression. No duplicate snapshots.
- LOO-vs-pool uses deterministic subsampling of the 20-22 city-scope donors.
  Population gains most (0.412 to 0.217 MAPE from n=5 to n=20); `st_share`
  stays rejected. More cities would not materially help the stable fields.
- Tier coverage is 3/3/14 cities; 10 of 12 matrix fields are observed in every
  tier, and `air_quality_pm25`/`municipal_budget_cr` remain missing.
- `impute.py` now chooses the latest city-scope observation for donors and
  targets, so state-scope Delhi series cannot mask the 2011 UA row.

## H12 decisions (2026-11-13)

- Backcast model is the SIM baseline-equivalent constant-growth projection:
  log-linear fit on each training window, with a persistence baseline. It is a
  data-validation model, not a new mechanism.
- Series breaks are hard boundaries. Income/NSDP predicts only inside
  1993-2002 and 2011-2025; 2003-2010 stays missing. Population 2012-2025 is
  scored as `derived` (official projection), separately from census years.
- Rolling cutoffs are deterministic and capped at three per segment. Requested
  window 1976-2026, available 1981-2025; no pre-1981 value is invented.
- Backcast verdict: the 1993-2002 income/NSDP trend is within tolerance
  (6.7%/7.2%), but 1981-2001 population, density, 2011 literacy and the
  2011-2025 income/NSDP trends over-predict by 11-24%. The official population
  projection segment is consistent (0.9%) but is not reality.
- LOCO by tier: aggregate outcomes are validated, but errors are uneven.
  Population 41% MAPE (tier 1 43%, tier 2 51%, tier 3 38%), per-capita income
  25.7%, `sc_share` 44.9%, literacy 3.3%, household size 8.6%, sex ratio 6.7%.
  `firms_per_1000` LOCO stays refused (two cities).
- Discovery cycle: the failed 2001 population cutoff opens `hyp-0001`; forms are
  fitted on 1981-1991, compared on 2001, then the winner is refit on 1981-2001
  and tested once on 2011. A linear trend wins (selection is tie-broken toward
  the simplest form), 2011 MAPE 3.8% versus 44.4% for constant growth. The H07
  gate promoted `population_trend@v1`; re-running never overwrites it.
- Held-out gaps open `hyp-0002`-`hyp-0004` (population 41.0%, income 25.7%,
  `sc_share` 44.9% LOCO MAPE). They remain `open`; no model was promoted from
  them.
- `final_report.py` reads a stored run and re-grades from its stored welfare
  block when present. The H10 Delhi run re-runs to 0 difference and re-grades
  as `MECHANISTIC_SCENARIO`.
- Docs moved from the handout's `docs/` wording to
  `system_devpt_reports/sim_twn/ARCHITECTURE.md`, per repo convention.
- Frozen files unchanged; no manifest regeneration.

## H13 decisions (2026-11-13)

- `PROJECT_RULES.md` stays at `system_devpt_reports/sim_twn/` (repo convention);
  it is the docs index entry and is linked from every owned module README.
  The handout's `docs/` path is not used.
- System of record is **proposed, not enforced**: FF for transactions and
  identities, vault for city statistics, kernel schemas for envelopes, SIM for
  runs. INT-04 stays open until the user approves
  `integration/CONTRACT.md`.
- FF observation tier mapping proposed: independently confirmed → `observed`;
  unconfirmed → `placeholder` (non-anchor); owner-reported enterprise metrics
  keep their own tier and are never upgraded; verified unit profiles cap at
  `derived`; market signals stay `placeholder`.
- `data_vault/ids.py` maps only `delhi_ua` and `kanpur_ua`, both verified from
  `data/vault/cities.json` city ids/aliases. FF `region` is free text, so the map
  fixes the spelling PIE sends, not a claim that FF holds the row. Unknown ids
  and region text return `unmapped`.
- Guards are static, not runtime: `tests/test_integration_contract.py` rejects
  FF endpoints, secret paths and `market.db`/ledger writes inside
  `popula_dyn/ext`, `model_discovery` and `data_vault`. Runtime enforcement
  belongs to the bridge (H16).
- `economy/inbox.py` already consumes `GET /api/pie/events` with an injected
  fetcher; `pie_protocol.py` key lists already match FF `pie/commands.js`. No
  network client was added.
- Audit findings: no `future_industry_engine` module exists in FF (freshness
  flag + manual scan only); `fiscal_runs` and the economy provenance stamp lack
  `model_version`/`data_manifest_version`; FF gateway receipt dedupe is
  in-memory. Recorded in `integration/AUDIT.md`.
- Contract status (2026-11-14): user approved §1 (system of record), §3 (FF
  tier mapping) and §4 (`sample` + coverage rule). INT-04 is resolved and H16
  may implement the bridges under these rules. §1 still lists INT-04 as its
  motivation; the `AUDIT.md` row is unchanged history.

- User decision (2026-11-13): `data/market.db` is `stock_analyser`'s store,
  unrelated to economy/FF. Economy now defaults to `data/economy.db`
  (`ledger.get_db_path`), `ff_inbox` moved there, and
  `scripts/economy/migrate_economy_db.py` copied the existing rows (20 prospects,
  1 `ff_inbox`) read-only from the stock DB. Source rows left untouched; the
  stock module never opens `economy.db`. After a verified row-for-row check
  (`scripts/economy/drop_migrated_economy_tables.py`, `--dry-run` supported), the
  eight migrated tables were dropped from `data/market.db`; a full
  pre-drop backup is at
  `data/backups/market_pre_economy_drop_20261114T065238Z.db`. The stock DB
  now holds only its 16 market tables.

## Sim-twin frontend (2026-11-09)

- Read-only dashboard over `data/runs/` exposed by `agent_core/server/twin_routes.py`:
  `GET /api/twin/runs` (registry list + stats) and `GET /api/twin/runs/{id}`
  (config, summary, max-500 scenario sample). Summaries are cached by
  `outputs.json` mtime; a missing run is rejected, never guessed.
- Static page `codebase/frontend/twin.html` served at `/twin.html`, built on
  existing static mount and no new dependencies. Split into
  `twin_charts.js` (SVG toolkit), `twin_core.js` (state, run rail, routing),
  `twin_views.js` (overview/adoption/bottleneck/evidence) and
  `twin_transform.js` (transformation timeline); `twin.css` is dark, minimal,
  futuristic and responsive.
- Interactions: run filter, view routing via hash, legend/log toggles, hover
  tooltips, year scrubber + play, compare-paths overlay, scenario parameter
  selector. Values are rendered from stored artifacts; missing samples show an
  explicit empty state instead of a zero.
- Evidence view surfaces calibration anchors, lever falsification rows and
  kernel findings; `MECHANISTIC_SCENARIO`/`HYPOTHESIS` badges come from model
  type, never upgraded.
- Smoke-tested with curl (`/twin.html`, assets, both run endpoints, 404 for an
  unknown run) on a temporary port; no frontend test suite added.

## H14 decisions (2026-11-14)

- Registry is the gate: `AggregateModel` calls `registry.validate_names` and
  `run_sweep` calls `registry.validate_config`; an unregistered parameter or
  mechanism raises `KeyError`. No exemption list beyond structural config keys.
- **Zero parameters qualify as sourced** (no fetched document + retrieval), so
  the source-based attainability run is labelled `baseline-pinned`. The 1000x
  result rests entirely on the H03/H10 widened, unsourced ranges. Research list:
  `system_devpt_reports/populaDyn_simu/ext/docs/unsourced_parameters.md`.
- Range policy keeps the widened envelope but never calls it source-backed.
  Sobol total-order share from unsourced parameters is 100% (all 19 sampled
  knobs are unsourced).
- Reachability uses LHS over registry ranges plus coordinate local search. All
  constraints can bind after structural levers; `labor` and `finance` need needs
  outside their registry envelope and are reported as structural gaps (units
  mismatch, not an error). `demand` binds with `engel` at `need_demand = 2`
  while competitor needs are 0.1x.
- Demand closure is a config choice: `identity` remains the default and
  reproduces H03 exactly (`final_multiple` 270.28917866 / 93.97555717, seed 7,
  n=4). `engel` is opt-in; `engel_saturation` and `engel_income_scale` are
  registry entries and unsourced.
- Compatibility: `sustainable` and `final_multiple` are unchanged. New fields:
  `per_capita_multiple`, `population_growth_share` (log decomposition),
  `population_driven` (>0.5), `sustainability`, `sustainable_v2`.
- `sustainable_v2` uses fertility relative to replacement (30 reproductive
  years), a dependency proxy `(1-participation)/participation` and population
  retention. Baseline runs flag it because the model fertility index is ~0.33
  of replacement while population still grows; documented, not "fixed".
- Welfare independence is judged on the worst within-run correlation, not the
  pooled value: `health` (0.99) is `circular`; `material` peaks at 0.92 and the
  other seven dimensions are below 0.95. The mapping stays illustrative.
- Start attribution: Delhi/Kanpur differ only in population/scale; vault fields
  are read but unused by the transformation model. Population-swap and
  field-swap counterfactuals both give `maxdiff 0.0`. Results are about size
  interacting with fixed model stocks, not about observed city structure.
- Docs disambiguation: "~1% lever welfare gain" (old urban pack) and "0.94%/1.0%
  dual-pass 1000x scenarios" are separate facts and are now written separately
  in the ext README and ARCHITECTURE.
- Artifacts: `data/reports/model_validity.json`, `scripts/sim/engine/model_validity.py`,
  `tests/test_h14_validity.py` (9 tests).

## H15 decisions (2026-11-15)

- New package in `popula_dyn/ext/governance/`: `config.py` (defaults, three
  archetype tables, FF rail analogues, registry validation), `state.py`,
  `actions.py`, `governors.py`, `model.py`, `harness.py`, `priors.py`,
  `__init__.py`; CLI `scripts/sim/engine/governance_report.py`; tests
  `tests/test_h15_governance.py` (11). No frozen file edited; no new libraries.
- `PolicyAction` is **not** a new schema: it reuses the H13 PIE proposal keys
  from `economy.pie_protocol.PROPOSAL_KEYS` through `build_proposal`. All
  requested fields exist (`budget` is `budget_paise`). No signature field
  exists; `authorization` is the agent-key label and human approval is an
  external gate (FF authorize policy / the H15 file stub). The gap is reported,
  not patched.
- Governance state drives the `coordination` constraint as
  `stock × (floor + (1-floor)·institutional_capacity·(1-gap))` with a selectable
  form (`linear|power_law|saturating|threshold`). Inequality is the unemployment
  rate — the only distributional signal available; no Gini is invented.
  Legitimacy is the mean of five welfare dimensions minus that penalty.
- `NullGovernor` disables the overlay and reproduces the H14 baseline exactly
  (multiple and population trajectory). Non-null governors rewrite the
  transformation policy; the fixed archetype allocations make `planner`/`market`
  /`mixed` underperform the null baseline on the output multiple (horizon 20:
  385.6/256.2/299.7 vs 609.72; horizon 30: 344.1/227.8/267.2 vs 1009.75, and
  the null passes both targets while governors pass only 100×). Reported as
  model behaviour, not tuned.
- Weak-state rerun of the H14 reachability audit finds coordination reachable
  (best share 1.0) with the same structural gaps (`demand`, `finance`, `labor`).
- Harness scores dual target, per-dimension welfare and a **worst-off proxy**
  (mean of the three lowest welfare dimensions; the aggregate model has no
  group labels). `ExploitGovernor` is flagged `envelope_violation`. Other flags
  are dormant at current parameters; the generalization gap is ~0.
- No governance-indicator fetcher exists in the vault, so all 16
  `kind=governance` registry entries are `unsourced`; `priors.load()` returns
  `fetch_blocked=true` with `null`/`missing` values. The registry grew 91 → 107.
- `evaluation_record` is `fiscal_runs`-shaped and `store_evaluation` writes it
  through `run_store`. No write to `data/economy.db` or FireFlow happens in H15;
  that is deferred to H16.
- Artifacts: `data/reports/governance.json`, `scripts/sim/engine/governance_report.py`,
  `tests/test_h15_governance.py`.

## H16 decisions (2026-11-14)

- Contract §1/§3/§4 approved by the user before implementation; INT-04 is
  resolved. `Scope.SAMPLE` was added to `modules/common/provenance.py` and
  `sample` to the registry scope values. Sample rows can never anchor because
  `Observation.usable_as_anchor` requires `Scope.CITY` and provenance sets
  `usable_as_anchor=False`.
- FireFlow has **no data**: 0 rows in `observations`,
  `observation_confirmations`, `businesses`, `twin_snapshots`; no server on the
  local ports; no export file. Per the handout the shared-login block is
  reported, not worked around. Adapters are verified against synthetic fixtures
  that mirror the FF schemas; live ingest is 0 rows, coverage `{}`.
- Transport is an exported JSON file (human-triggered), never HTTP or FF SQL.
  `scripts/vault/ff_ingest.py` exits cleanly with `blocked=true` when the export is
  absent.
- Sensor tiering: only an independent confirmation (confirmer ≠ reporter)
  promotes to `observed`; a claimed `confirmation_count` is not trusted;
  otherwise `placeholder`. Only registered metrics are written; unknown metrics,
  other regions, missing values and invalid confidence are counted.
- Industrial aggregation writes five `network_*_sample` fields and never
  populates `industrial_units`. Tier is the weakest contributor (`derived` only
  if every profile is verified). No coverage estimate against an independent
  count: `rows_available` is used when present, otherwise coverage is `None`.
- `economy/twin_bridge.py` is untouched. `twin_bridge_ext` uses only
  `record_outcome` + `sync_economy`, filters tiers (imputed = flagged prior,
  placeholder/sample excluded) and stamps `MECHANISTIC_SCENARIO` plus
  `model_version` / `data_manifest_version` / `fee_policy_version`; absent
  stamps are `None` with a `missing` list.
- `economy/fiscal_bridge.py` writes H15 evaluations via
  `fiscal.record_fiscal` with `source=sim.governance.scenario` and adds
  `query_evaluations`; `fiscal_runs` stays the single store.
- `economy/sim_hints.py` exports binder/gap hints as zero-evidence priors, so
  `score_with_evidence` caps at `WATCH`; no opportunity or ledger write.
- No SIM-to-FF write path; `transactions` stays empty in the bridge test. FF
  repo read-only, not edited. `revenue_job.py` untouched.
- Artifacts: `tests/test_h16_bridges.py` (8 tests),
  `tests/fixtures/ff_sensor_export_sample.json`,
  `tests/fixtures/ff_business_export_sample.json`, `scripts/vault/ff_ingest.py`.

## H17 decisions (2026-11-15)

- Output-integrity rules are installed in `PROJECT_RULES.md` and enforced by a
  ledger: `ext/analysis/model_gaps.py` writes
  `data/reports/model_gaps.json`, merging by `id`. A failed check stays `open`;
  nothing is tuned away.
- One shared step (`ext/engine.py: advance_common`) now implements materials,
  coordination, demand and population for both engines. `AggregateModel` and
  `TransformationModel(shared_step=True)` agree exactly (`maxdiff 0`). The
  capital-composition law (policy shares, quality weights vs reinvestment/growth
  cap) stays a documented intentional transformation layer; it is the remaining
  engine gap and is recorded as `engine_gap`, not removed.
- Legacy pins are unchanged: H03 Sobol seed 7 `[270.28917866, 93.97555717]`;
  H15 `NullGovernor` 20y `609.71644254`; legacy transformation 50y
  `1547.17614316`. New behaviour is opt-in, so old reports reproduce.
- Unit dimensions are declared in `ext/units.py`; a test fails on mismatch.
  Normalized `labor`/`finance` indices are opt-in (`config["indices"] =
  "normalized"`); the default stays `legacy` to keep pins. With normalized
  indices both become reachable (best share 1.0) inside the envelope.
- `population_clamp` is `on` for legacy reproduction and defaults to `off` for
  new runs. No mechanism grows population against fertility in the runs
  reported: births/deaths are recorded per run, net migration is `None` (no
  mechanism), and the clamp contribution is 0. `sustainable_v2` is always read
  on the clamp-off population; `sustainable` (H03) is unchanged.
- Growth is measured, never clipped. `implausible_growth_threshold` (15%/yr,
  `unsourced`) flags every H14 envelope run and every H15 governor at this
  horizon; required rates are always reported over 50 years (9.65% for 100x,
  14.82% for 1000x) so a short run is not judged against a different bar.
- `frictionless_ref` is kept; comparisons now use `null_with_friction`
  (`FrictionNullGovernor`, balanced policy under the same delay/gap/fiscal
  limit). No governor beats the fair baseline on the dual target yet; that is
  `governor_no_gain`, not a reason to relabel the baseline.
- Optimizer widened to `search="continuous"` with reported bounds and
  `n_samples`; the default stays `archetypes` for H15 reproducibility.
- Welfare: `material` is consumption per capita and `health` is health-service
  capital per capita, both indexed to the start year. They still correlate with
  GDP above 0.95 at horizon 20 (flagged `circular`, recorded as two
  `model_gap` rows); the remaining dimensions are below the threshold.
- The twin drives the start state through `params/start_state_map.json`:
  population, capital-composition multipliers, credit base and rate parameters.
  Only `observed`/`derived` rows are applied; `imputed`, `placeholder`, `sample`
  and `missing` are listed as rejected. Ratios go through the frozen
  calibration adapter. Field-swap maxdiff is now 46.42 (was 0); population swap
  is 0 and `population_only_scale` is False. Stored-run replay passes
  `mapped=False`, so pre-H17 runs reproduce exactly (the H10 default run replays
  `169.8881698729008`); the only replay difference had been the new start-state
  patch, not the engine.
- Artifacts: `ext/engine.py`, `ext/units.py`, `ext/start_state.py`,
  `ext/analysis/engine_diff.py`, `ext/analysis/growth_plausibility.py`,
  `ext/analysis/welfare_map.py`, `ext/analysis/model_gaps.py`,
  `ext/governance/baseline.py`, registry `h17-v1` (109 entries, all
  unsourced), `scripts/sim/engine/h17_integrity_report.py`,
  `tests/test_h17_integrity.py`.

## H18 decisions (2026-11-16)

- Ten parameters are sourced from fetched public files, each with a vault
  manifest id, sha256, retrieval date, variable, transform, window and
  quantile rule: `capital_reinvest_rate`, `wage_share` (PWT 11.0);
  `savings_rate`, `labor_participation`, `finance_interest_rate`, `death_rate`,
  `transition_urbanization` (WDI); `birth_rate` (OWID/UN WPP); 
  `materials_recycling` (Eurostat CMUR); `energy_learning_rate` (OWID solar
  LCOE/capacity). Registry `h18-v1`; 99 of 109 remain `unsourced` (90.8%).
- Cross-country p10-p90 is the default range rule; pooled country-years for
  PWT/WDI, latest common year for Eurostat, a log-log OLS fit for the learning
  curve. Every sourced range is a proxy, not calibration; definition
  mismatches live in the registry `provenance` block.
- WDI `SP.DYN.CBRT.IN` bulk CSV is blocked (HTTP 502 HTML). `birth_rate` uses
  the OWID crude-birth-rate CSV (same UN WPP series, CC BY 4.0). The blocked
  WDI source is logged; no value is typed from memory.
- Fetchers validate content before registration: an HTML error page is
  `blocked`, never a manifest snapshot. Downloads try curl first.
- Hybrid = sourced where available, widened elsewhere. At n=320: all-widened
  100x reach 75.6%/dual 52.8%, 1000x reach/dual 1.2%; hybrid 100x
  reach 24.1%/dual 19.1%, 1000x 0.0%/0.0%. Sourcing removes the 1000x claim
  rather than rescuing it.
- Tornado: only `materials_recycling` flips 1000x on its own (0.6% → 0.0%).
  `capital_reinvest_rate` cuts dual-pass by 0.3pp without flipping. The OWID
  learning fit [0.579, 0.688] is above the widened [0.15, 0.4], yet does not
  rescue 1000x either.
- Materials verdict: widened 1000x runs need recycling ≥ 0.998. Eurostat CMUR
  is 1.3-32.7% (p10-p90 2.6-20.9%). The near-closed loop is outside the
  observed range; this is the dominant unsupported assumption, not growth
  accounting.
- Artifacts: `data_vault/fetchers/{pwt,world_bank,eurostat,owid}.py`,
  `ext/analysis/sourcing.py`, `ext/params/h18_sources.json`,
  `scripts/sim/sourcing/h18_sourcing_report.py`, `tests/test_h18_sourcing.py`,
  `data/reports/h18_sourcing.json`.

## H19 decisions (2026-11-16)

- Country ids are `country:<ISO3>`. `data/vault/id_map.json` gains a
  `countries` block (217 economies) built from WDI `Metadata_Country`: name,
  region, income, `boundary_type` and `historical_boundaries`. The flag is
  data-derived from `SpecialNotes` boundary keywords; only Serbia and
  Montenegro are flagged. `WLD` and other aggregates stay `unmapped`.
- No MRIO and no direct UN WPP file: size and license were not approved. PWT
  11.0 and WDI cover the accounts. Material extraction/use has no fetched
  global series, so it stays `missing` and is logged blocked rather than
  zero-filled.
- The database is one SQLite file, `data/country_accounts.db`, with aggregated
  `country`, `country_year`, `world_total`, `coverage`, `balances` and `meta`
  tables. No per-observation vault rows and no raw rasters. Rebuild is
  idempotent and takes about 4.5 s offline.
- Energy production is **derived** as use × (1 - net-import share), because the
  fetched WDI electricity series ends in 2011 and is not a primary energy
  balance. It is labelled `derived`, never observed.
- Anchor year 2023 (PWT's last year). Coverage at that year: population 99.7%
  of the WDI world aggregate, GDP 99.1%. GDP coverage is lower because 204 of
  217 economies report current GDP in 2023.
- Balance checks at 2023: trade residual +$775B (2.55%, FOB/CIF and reporting
  gaps) stays `open`; current account +$161B (0.15% of GDP), savings minus
  investment -$52B (0.05% of GDP), derived energy +0.52%, and net migration
  0.0003% of population all close within tolerance and are recorded as
  `documented`. Materials is `blocked`. Residuals are written to
  `data/reports/model_gaps.json`, never forced to zero.
- Closed Earth defaults to `focal=IND` plus `rest_of_world`; every country is
  assigned exactly once and the region list accepts more entries without code
  change. At observed 2023 demand energy does not bind (supply is 0.27% above
  use); a 2%/yr demand scenario with fixed supply binds from 2024. Materials
  cannot be tested and stay `missing`.
- Descriptive growth: observed world real GDP CAGR 3.45% (1960-2023) versus the
  urban engine's 1.89%/yr over 50 years. This is a reported gap, not a tuning
  target.
- Artifacts: `data_vault/ids.py`, `data/vault/id_map.json`,
  `ext/earth/accounts.py`, `ext/earth/closed.py`,
  `scripts/sim/earth/h19_country_accounts.py`, `tests/test_h19_accounts.py`,
  `data/country_accounts.db`, `data/reports/h19_accounts.json`.

## H20 decisions (2026-11-17)

- Gate statuses are `pass`, `fail`, `unavailable`. A gate with a failing
  component is `fail`; a gate with an unavailable required component and no
  failure is `unavailable`; only a gate whose required components all pass is
  `pass`. `unavailable` is never rewritten as a pass.
- The six gates are G1 growth frontier, G2 urban scaling, G3 demographic
  transition, G4 capital-output and savings, G5 engine backcast, G6 world
  materials and energy. Every gate runs offline from `data/vault` and
  `data/country_accounts.db`; each cites manifest ids.
- Splits: G1 by window end year (train ≤ 2000, test > 2000); G3 and G5 by
  country and time respectively (G3 holds out every third sorted ISO3);
  G2, G4 and G6 are descriptive panels with no fitted parameter, recorded as
  such. Test data is never used for tuning.
- Tolerances come from the data: G1 test p10-p90 bands, G3 the held-out 95%
  slope CI, G4/G6 observed country p10-p90, G5 the H12 trend MAPE plus 2
  percentage points.
- G2 is `unavailable`: the 20-city library has population, households, area and
  density but no city output or infrastructure series. G4's capital-output
  component is `unavailable`: PWT K/Y is currency and the engine K/Y is index
  units, with no declared conversion. G6 materials is `unavailable`: no global
  extraction/use series.
- G3 fails on units: mechanism C has the observed sign but an elasticity of
  −1.2e-5 against −0.288 observed, because `income_reference=1.0` while model
  output per capita is ~1e-3; mechanism B has the opposite sign. Recorded as a
  unit-normalisation gap, not tuned.
- G4 fails on the investment share (engine 0.45 vs observed 0.112–0.358);
  savings (0.15) is inside the observed band (0.092–0.350).
- G5 fails: engine growth MAPE is 4.2% vs 2.1% (population), 254.3% vs 17.1%
  (GDP) and 273.2% vs 16.0% (income). The start-up transient is included.
- G6 fails: engine energy stock CAGR is 9.47%/yr against a country band of
  −1.06% to 4.19% (world 1.70%). The closed-Earth binding year is descriptive.
- Stamp `1/6`: only G1 passes. Headline 100x/1000x and dual-pass proportions are
  restated with the stamp; 1000x is 0.0% under sourced ranges.
- Artifacts: `ext/gates/{framework,data,g1_growth,g2_scaling,g3_fertility,
  g4_capital,g5_backcast,g6_world}.py`, `scripts/sim/engine/run_gates.py`,
  `tests/test_h20_gates.py`, `data/reports/gates.json`; `final_report.py`
  renders the stamp.

## H21 unit anchoring, initialization and validation ledger (2026-11-18)

Build order: registry/anchors → initialization → splits/ledger → gate wiring →
defaults → one gate rerun. Real paths (handout said `docs/`, `ext/units/`):

- `ext/anchoring/anchors.py` + `anchors.json` — index→real conversion per state
  variable (population, output, capital, energy, materials), with source id and
  method. `materials` is `unsourced`; `anchors.require()` refuses a comparison.
  The package is `anchoring/`, not `units/`, because `ext/units.py` already
  exists and a package would shadow it.
- `ext/initialize.py` — `init_from_vault(region, year)`, `apply_initial(config,
  report)`, `transient_diagnostic(config)`. `delhi_ua` 2011 is the reference.
- `ext/gates/splits.py` — `country_split` (`sha256("h21:"+ISO3) mod 3`, fold 0
  held out) and `latest_held_out` (years outside a sourcing window).
- `ext/gates/ledger.py` — builds `data/reports/data_use_ledger.json` from
  registry provenance + each gate's declared slices; `check()` fails the run.
- `ext/packs.py` — `build(..., defaults="sourced"|"legacy")`; sourced medians
  from the registry `default` field, pre-H21 values in `legacy_default`.
- `scripts/sim/engine/run_gates.py` — writes the ledger, exits non-zero on an
  overlap, marks the H18 headline `stale`.
- `tests/test_h21_foundation.py` — anchors, ledger, splits, init, defaults.

Ledger: 26 slices (11 sourcing, 15 gate), 0 overlaps, clean. Overlaps removed:
G4's investment share now uses WDI gross capital formation on years ≤2014 plus a
country fold (it previously scored PWT `csh_i`, the series that set
`capital_reinvest_rate`); G4's savings uses the current-US$ series on the same
years; G3 moved to 2019 (outside the 2020–2024 birth-rate window) with a hashed
country fold. Full table in `system_devpt_reports/sim_twn/validation_ledger.md`.

Sourced defaults (H21 task 4): `capital_reinvest_rate` 0.229943,
`wage_share` 0.520339, `savings_rate` 0.216633, `labor_participation` 0.61185,
`finance_interest_rate` 0.089844, `birth_rate` 0.01411, `death_rate` 0.007539,
`transition_urbanization` 0.634767, `materials_recycling` 0.094,
`energy_learning_rate` 0.6332375 (two observed points, midpoint), and
`income_reference` 0.0159992087 (newly sourced: PWT real GDP per capita median,
2015–2023). `income_reference` is now stated in million 2017 US$ per person per
year; `population.fertility_multiplier` converts output per capita through the
anchor. Legacy mode keeps `income_reference=1.0` and index income.

Transient (first year, anchored variables): capital +82.4% → −4.7%, energy
+112.5% → −4.0%, population +0.8% → +0.3%; `transient_diagnostic` passes its 25%
bound. Materials is unanchored and its pack stock goes 60 → 0 in year 1.

Gate rerun (one pass, no iteration). Stamp stays `1/6`:

| Gate | H20 | H21 | Numbers |
|---|---|---|---|
| G1 growth frontier | pass | **fail** | 20/30/50y multiple 1.73 flat vs held-out p10 1.22/1.44/2.36; 50y now outside |
| G2 urban scaling | unavailable | unavailable | still no city output or infrastructure series |
| G3 demographic transition | fail | **fail** | held-out slope −0.311 (2019, n=65); mechanism C −7.2e-4, B +2.9e-6 (opposite sign) |
| G4 capital-output and savings | fail | **pass** | investment 0.2299 inside [0.1541, 0.3368]; savings 0.2166 inside [0.1157, 0.3463]; K/Y 3.519 vs median 3.858, not scored |
| G5 engine backcast | fail | **fail** | population 6.3% vs 2.1%, GDP 93.0% vs 17.1%, income 92.6% vs 16.0% |
| G6 world materials and energy | fail | **fail** | energy CAGR −4.0%/yr vs observed [−1.06%, 4.19%]; materials unavailable |

Findings recorded as model gaps, not tuned:

1. Materials has no unit anchor; its unanchored stock collapses in year 1 and
   binds engine output at the observed start state, so income per capita is
   0.00022 million against a 0.016 reference and G3's transition signal stays
   near zero. H23 owns this.
2. The energy capex flow is `energy_capex_share x output` (currency) while the
   energy stock is in kg oil equivalent; no energy price converts the flow, so
   the initialized stock decays at the depreciation rate (G6).
3. Sourced defaults halve the reinvestment share (0.45 → 0.2299), so engine
   growth slows and G1's 50-year multiple falls below the observed p10. This is
   the missing productivity mechanism, not a tuning error. H22 owns this.
4. G5 improves from 254% to 93% GDP MAPE after observed initialization but still
   loses to the trend baseline; the remaining error is the capital composition
   and the binding materials constraint.

Decisions: the ledger rule is accepted and appended to `PROJECT_RULES.md`; the
H18 headline proportions are marked `stale` because they predate the sourced
defaults; the sourced defaults are sourcing, not gate tuning, and the gate that
scores them uses a different source and disjoint years.

Artifacts: `data/reports/gates.json` (with `units`/`slices` per gate and a
`ledger` block), `data/reports/data_use_ledger.json`,
`system_devpt_reports/sim_twn/validation_ledger.md`,
`tests/test_h21_foundation.py`. Fast suite, `h17` legacy pins (now run with
`defaults="legacy"`), `h18` report consistency and the frozen-manifest check
pass; no frontend or Playwright tests were run.

Test cleanup before H22 (2026-11-18): removed six one-time artifact checks that
only re-read a committed report (`h18` report shape and materials verdict,
`h20` gates.json stamp, `h14` registry counts, `h15` static priors file, the
vacuous `>=0` smoke assertion) and trimmed the `h19` report-shape tail while
keeping its coverage/balance/closed-Earth behaviour. Behaviour, ledger, anchor
and split guards stay. Fast suite and `freeze_manifest --check` green.

## H22 technology and productivity engine (2026-11-18)

Scope: `popula_dyn/ext/` only. Frozen code untouched. No package installed;
the PWT Data sheet is read with the existing stdlib XLSX reader.

Built:

- `analysis/growth_accounting.py` — `dlnY = a dlnK + (1-a)(dlnL + dlnh) + dlnA`
  on the PWT panel and on engine trajectories. `a = 1 - labsh` averaged over
  the window, TFP as the residual, PWT `rtfpna` kept as a cross-check
  (median |residual - reported| = 0.2%). `sustained_tfp()` gives each country's
  best 50-year TFP CAGR, used by the percentile and required-vs-observed code.
- `productivity.py` — five mechanisms on one state: `learning_by_doing`,
  `catch_up`, `human_capital`, `agglomeration`, `automation`. A strength of 0 is
  an exact no-op, so no form is privileged by construction. Learning-by-doing is
  the reduced form `dlnA = rate * max(gY, 0)` (rate capped at 0.9): the
  cumulative-output form `dCum/(Cum + scale)` diverged numerically once output
  grew quickly, so it was replaced rather than tuned. Catch-up closes a log gap
  to a declared frontier at `absorption`/yr; human capital is labour-augmenting
  toward `human_capital_max`; agglomeration multiplies output by
  `(pop/pop0) ** exponent`; automation multiplies labour supply by
  `1 + substitution * level`, with the level approaching 1 at `automation_rate`.
- `technology.py` — Wright fit of OWID solar LCOE on OWID installed capacity
  (a proxy for cumulative production), 2010-2024. LR = 0.370 per doubling,
  n = 15, r2 = 0.986. Batteries, robots and compute return `unavailable` with
  the reason; no cost number is invented.
- `analysis/required_vs_observed.py` — scenario arithmetic for 100x/1000x in 50
  years against observed top-decile 50-year outcomes: 100x needs TFP 4.23%/yr
  (2.76x the observed 1.532%), investment share 0.53 (1.70x), learning rate
  0.44 (1.18x); 1000x needs 6.89% (4.50x), 0.72 (2.33x), 0.46 (1.26x).
  Automation substitution has no comparator and is reported `unavailable`.
- `aggregate.py` — productivity hooks on supply (labour multiplier), output
  (TFP x agglomeration) and one step per year; new trajectories
  `output_trajectory`, `state_trajectory`, `labor_trajectory`,
  `human_trajectory`, `tfp_trajectory` and `productivity`.
- `params/registry.json` — 9 `kind: technology` entries (118 total), all
  `unsourced` except the comparator note; `packs.py` sets the urban pack to
  learning + catch-up + human capital, the futuristic target interpolates
  agglomeration and automation with adoption, and `defaults="legacy"` sets the
  mechanism list to `[]`.
- Gates `g7_growth_accounting.py` and `g8_convergence.py`; the gate set is now
  eight and `framework.VERSION` is `h22-v1`.

Gate result (one pass, never tuned):

| Gate | H21 | H22 | Evidence |
|---|---|---|---|
| G1 growth frontier | fail | fail | productivity add is still below the held-out band at the scored horizons |
| G2 urban scaling | unavailable | unavailable | still no city output or infrastructure series |
| G3 demographic transition | fail | fail | density series missing; role gap unchanged |
| G4 capital-output and savings | pass | **pass** | investment 0.2299 in [0.1541, 0.3368], savings 0.2166 in [0.1157, 0.3463] |
| G5 engine backcast | fail | fail | population 6.3% vs 2.1%, GDP 92.7% vs 17.1% |
| G6 world materials and energy | fail | fail | energy CAGR still negative; materials unavailable |
| G7 growth accounting | — | fail | capital share 1.204 vs held-out [0.311, 0.828]; TFP share -0.252 passes |
| G8 convergence | — | fail | engine beta -0.0140 vs observed -0.0030 (95% CI [-0.0066, 0.0006]) |

Stamp `1/8`. Findings recorded as gaps, not tuned:

1. G7's capital share above 1 means the engine's capital grows faster than
   output at the scored horizon: capital accumulation is still exogenous to
   the productivity path, and the TFP share only just clears the band from the
   negative side.
2. G8's engine converges ~4.6x faster than the held-out countries. The gap is
   the catch-up strength (`catch_up_absorption = 0.01`/yr against an observed
   0.30%/yr per log point). Left as an unsourced prior; H22 reports it.
3. G1 stays failing after the mechanisms: baseline urban is 5.6468x over 50
   years (~3.55%/yr), inside the observed world growth rate, but the gate scores
   a specific set of windows and the urban pack still misses them. Recorded, not
   re-aimed.
4. The automation form has no observed comparator (no robots/battery/compute
   series in the vault), so its strength is an unsourced prior and the registry
   marks it as such.

Baseline numbers (stamp `1/8`): urban 50-year output multiple 5.6468
(3.55%/yr) with mechanisms, legacy pin exactly 2.5516 with `mechanisms = []`.

Artifacts: `data/reports/gates.json` (eight rows, stamp `1/8`),
`data/reports/data_use_ledger.json` (11 sourcing + 17 gate slices, 0 overlaps),
`data/reports/model_gaps.json` (19 rows), `data/reports/
h22_required_vs_observed.json`, `data/reports/growth_accounting.csv`
(vault source `h22_growth_accounting`, sha256 in the manifest),
`tests/test_h22_technology.py` (12 tests). Fast suite and
`freeze_manifest --check` green.

## H23 resource engine (2026-11-19)

Scope: `popula_dyn/ext/resources/`, `analysis/dematerialization.py`,
`data_vault/fetchers/materials_flows.py`, the G6 rewrite and the new G9. Frozen
code untouched, no package installed, `scripts/` stays at the workspace root.

Sources (user approved all four; one fetched):

| Source | Outcome |
|---|---|
| Eurostat `env_ac_mfa` | **fetched**, DMC by material class, thousand tonnes, 35 countries, 1990–2025; `data/vault/raw/eurostat_mfa/2026-11-19/`, sha256 `5877529b…`; also added the `GEO_TO_ISO3` map so a country fold can join PWT |
| UNEP IRP global material flows | not fetched: the download page returns 403 from this host |
| OECD material flows | deferred (no fetcher written) |
| USGS Mineral Commodity Summaries | deferred (per-commodity files, no tidy panel) |

Built:

- `resources/energy.py` — `demand = output * intensity / service_rate`, with
  `intensity = need0 * (1 - energy_intensity_decline) ** t`. Capacity is built
  only against the unmet gap, with a spare margin, capped by the share of demand
  the capex budget covers and by a physical build rate
  (`build_rate * stock + 1`), so a cheap technology cannot conjure capacity in
  one year. Unit cost is a fossil learning curve blended with a renewable
  premium that itself learns; the renewable share approaches its ceiling at
  `energy_renewable_rate`. `mode = "legacy"` is the pre-H23
  `capex_share * output` rule.
- `resources/materials.py` — in-use stock, extraction with a cost curve rising
  in `cumulative_extraction / reserve`, and recycling exactly on the Eurostat
  CMUR definition (`recycled / demand`), so the observed CMUR is a like-for-like
  comparator. Intensity follows `materials_intensity_decline`; an extraction
  budget cannot be exceeded and a shortfall stays a shortfall.
- Observed start states re-express the energy intensity on the first step
  (`resources.energy_calibrate`, set by `initialize.apply_initial`): the pack
  `need_energy` is on the index scale and read the observed stock as unbounded
  supply. `AggregateModel` prefers the constraint `need` (0.2 / 0.03) over a
  registry entry without a default.
- `packs.build(..., defaults="legacy")` sets both resource modes to `legacy`
  alongside `productivity.mechanisms = []`; the legacy pin stays exact at
  2.5516.
- `analysis/dematerialization.py` — required circularity
  `1 - (1 - c0) / (M * (1 + gI) ** 50)` on the material balance, plus the
  intensity decline that keeps primary extraction flat (`gI = -gY`).
- `params/registry.json` — 11 new `kind: resource` entries (129 total, 13
  sourced). Sourced defaults come from
  `scripts/sim/earth/h23_resource_sourcing.py`, not from memory.

Sourcing (window 1990–2012, deliberately disjoint from the gate windows):

| Parameter | Median | p10–p90 | n |
|---|---|---|---|
| `energy_intensity_decline` (WDI energy use pc / PWT real GDP pc) | 1.463%/yr | −1.33% … 4.44% | 163 |
| `materials_intensity_decline` (Eurostat DMC / PWT real GDP) | 1.575%/yr | −0.12% … 3.34% | 32 |

Gate result (one pass, never tuned):

| Gate | H22 | H23 | Evidence |
|---|---|---|---|
| G1 growth frontier | fail | fail | 20/30/50-year multiples 36.13/44.26/33.75; far above the held-out band (fails high) |
| G2 urban scaling | unavailable | unavailable | still no city output or infrastructure series |
| G3 demographic transition | fail | fail | density series missing; role gap unchanged |
| G4 capital-output and savings | pass | **pass** | unchanged |
| G5 engine backcast | fail | fail | population 6.3% vs 2.1%, GDP 36.3% vs 17.1% |
| G6 world materials and energy | fail | fail | window rewritten to 2013–2024; engine −2.30%/yr vs observed country band [−1.60%, 4.19%], world 1.42%/yr |
| G7 growth accounting | fail | **pass** | capital share 0.490 inside the held-out band; flipped only because the H23 baseline moved |
| G8 convergence | fail | fail | engine β still ~4.6x the observed |
| G9 material intensity | — | **pass** | engine 3.25%/yr inside the held-out [0.24%, 3.34%] (n=11) |

Stamp `3/9`. G6 before/after, honestly:

- Before: the energy stock was `energy_capex_share * output`, compounding with
  output (the handout's 9.47%/yr against 1.70% observed), and the window was
  50 years from the 2023 pack start.
- After: the gate starts from the observed 2013 state, so its energy stock is
  observed kg oil equivalent. Over 2013–2024 the run's output falls ~7% and the
  energy stock falls with it, −2.30%/yr, below the country p10 of −1.60%. With
  pack calibration instead of the observed start, the same rule grows output
  33.8x over the window. Both are reported; neither is tuned to clear the band.
  The observed-init result is the one the gate scores.

Materials answer (task 4): materials is still the binding constraint in 57% of
the years of the 50-year urban run. The 0.998 recycling requirement is
structural, not an artifact of the old fixed flows:

| Target (50y) | Circularity, no dematerialization | Circularity at observed top decile | Dematerialization for flat primary extraction |
|---|---|---|---|
| 100x | 0.9908 | 0.9244 | 9.65%/yr = 2.34x observed |
| 1000x | 0.9991 | 0.9924 | 14.82%/yr = 3.60x observed |

Observed: top-decile dematerialization 4.12%/yr, median 1.20% (n=35), CMUR
median 7.50%. Even at the observed top decile, 1000x still needs 0.9924
circularity, so the requirement is not a tuning problem.

Blocked (task 6): the world materials balance. Eurostat `env_ac_mfa` is EU
domestic material *consumption*, not global extraction, so it cannot close a
world extraction-vs-use check; with UNEP returning 403 and OECD/USGS deferred,
the balance stays `blocked` with `MATERIALS_BALANCE_NOTE` as the recorded
reason instead of an approximation. G6's `materials` row stays `unavailable`
for the same reason.

Artifacts: `data/reports/gates.json` (nine rows, stamp `3/9`),
`data/reports/data_use_ledger.json` (13 sourcing + 19 gate slices = 32, 0
overlaps), `data/reports/h23_sourcing.json`,
`data/reports/h23_required_dematerialization.json`,
`tests/test_h23_resources.py` (18 tests). Fast suite and
`freeze_manifest --check` green.

## H24 global city layer (2026-11-20)

Scope: `data_vault/fetchers/{ghsl,urban_audit}.py`,
`popula_dyn/ext/cities/`, the G2 rewrite and `scripts/vault/fetch_city_layer.py`.
One persistence path: `data/city_layer.db` (SQLite). No raw raster is stored —
the four GHSL theme CSVs are read straight out of the checked-in zips. No
package installed.

Sources (user approved four on 2026-11-19):

| Source | Size | Licence | Outcome |
|---|---|---|---|
| GHSL UCDB 2024A (4 themes) | 127 MB zipped, 36 MB is the largest CSV | EU, CC BY 4.0 | **fetched**; 11,422 urban centres, largest theme 551 columns, sha256 `bc879d82…` (general), `df884496…` (built), `c4424aff…` (infra), `09fafad4…` (socioeconomic) |
| Eurostat Urban Audit `urb_cpop1` + `urb_lpop1` | 1.1 MB | Eurostat, CC BY 4.0 | **fetched**; 653 cities + 545 FUAs, population 2021, sha256 `c3d60c9c…` / `236d42f5…` |
| Census of India extension | in vault | Government of India | **reused** `cities.json` (20 UAs) and `census_a01`; no fetch |
| UN WUP 2018 | — | UN terms | **blocked**: every city-table URL returns 404 from this host; GHSL already supplies population, so nothing is typed from memory |
| OECD metro areas | — | OECD | **blocked**: oecd.org 403 and no metropolitan dataflow in the OECD SDMX API |

Built:

- `fetchers/ghsl.py` — four theme specs, fetch/parse out of the zip, a country
  name→ISO3 map with aliases, and `city_rows()` merging the themes on
  `ID_UC_G0`. Every GHSL value is truth tier `derived`: population and area are
  zonal statistics and GDP is a downscaled PPP raster sum, not a city account.
- `fetchers/urban_audit.py` — JSON-stat flatten/unflatten for
  `urb_cpop1`/`urb_lpop1`, indicator `DE1001V`, 2021. Boundary suffix `C` is an
  administrative city, `F`/`T` a functional urban area (`T` is cross-border).
- `ext/cities/table.py` — `data/city_layer.db` with `city`, `city_source` and
  `meta`; the `city:<id>` resolver (bare ids also accepted), `boundary_type` on
  every row, `country:<ISO3>` links, and one provenance row per value. A value
  with no manifest source is NULL, never zero.
- `ext/cities/consistency.py` — city sums against the H19 country accounts.
- `ext/cities/imputation.py` — H06 ridge/LOO design re-run on the larger pool.
- `tiers.assign` takes the feature names, so the global rule clusters on
  population, GHSL income and density instead of borrowing the NSDP column.

City table: **12,640 rows** — 11,422 urban centres, 673 administrative cities,
545 FUAs, 20 H05 urban agglomerations. 12,608 rows link to a country (183
countries); 32 stay `country` NULL because the territory is not in the WDI 217
(Taiwan 21, Réunion 6, Martinique 2, French Guiana, Mayotte, Western Sahara 2,
Jersey, Northern Cyprus). Output: 11,422 rows carry a `derived` proxy, 0 rows
observed, 1,218 rows (Eurostat/H05 boundaries) have no output at all.

Tiers (global k-means, `tier-rule-v1`, features population/income/density):
1,718 tier_1, 4,778 tier_2, 4,926 tier_3 over the urban centres. India:
242 / 1,372 / 311. Region counts are dominated by Eastern & South-Eastern Asia
(3,117) and Central & Southern Asia (2,895). 19 of the 20 H05 cities match a
GHSL urban centre and **keep their H05 tier** (Delhi↔New Delhi, Mumbai,
Bengaluru, …); Ghaziabad has no separate urban centre (it is inside the Delhi
UC) and stays unmatched. The 1,218 Eurostat/H05 rows are not in the clustering
pool, so their tier is NULL rather than borrowed.

Country consistency (urban centres only; Eurostat rows would double count):

- population: median city share 0.41, p90 0.65, **one residual** — Curaçao at
  1.037 of the national population (GHSL 2025 against a WDI 2024 count) logged
  as `city_consistency_pop_CUW`.
- output: the city figure is PPP and the national account is MER, so the strict
  test is not available; the ratio (median 0.67, 40 countries above 1) is
  reported and the mismatch logged as `city_output_ppp_mer` (`documented`).

G2 rerun (held-out city fold, `sha256(h24:city_id) mod 3 == 0`):

| Estimate | beta | 95% CI | n |
|---|---|---|---|
| Output, global | **1.149** | [1.115, 1.185] | 3,877 |
| Output, India | 1.049 | [0.991, 1.099] | 663 |
| Road length, global | 1.065 | [1.034, 1.094] | 3,877 |
| Engine agglomeration (`urban` → `futuristic`) | 1.000 → 1.050 | — | simulated 1M/2M |

G2 is now **scored and fails**: the observed output elasticity is above the
engine's whole pack range. India alone would be inside. Road length has no
engine counterpart, so it is reported and not scored. The gate detail says the
output proxy is `derived`. This is recorded as `gate_g2`, not tuned.

Imputation (H06 design, ridge λ=1, tiers as dummies, LOO on observed values):

| Field | Pool | MAPE at n=20 | n=100 | n=500 | n=2,000 | n=5,000 | Coverage |
|---|---|---|---|---|---|---|---|
| `road_km` | 10,000 | 1.556 | 0.967 | 1.168 | 1.236 | 1.246 | 0.955 |
| `gdp_total_ppp` | 10,000 | 1.525 | 1.046 | 1.211 | 1.204 | 1.213 | 0.954 |

Error falls sharply to ~100 donors and then rises as the pool includes more
small, dispersed cities: the H06 rule does not improve with scale, it saturates.
Per-tier tables are in `data/reports/city_imputation.json`.

Disk and runtime (task 7): 129.8 MB of raw zips, no extracted copy, 0 duplicate
files, build+reports in ~10 s. The four GHSL themes repeat name/country columns;
the parser keys on `ID_UC_G0` and stores one merged row per urban centre.

Blocked: UN WUP 2018 (404) and OECD metro areas (403 / no dataflow) are
`blocked` rows in the fetch log; the output consistency test stays documented
until a national PPP series enters the vault.

Artifacts: `data/city_layer.db`, `data/reports/{gates,city_layer,
city_consistency,city_imputation,model_gaps,data_use_ledger}.json`,
`tests/test_h24_cities.py` (9 tests), G2 in `tests/test_h20_gates.py`. Stamp is
still `3/9` (G4, G7, G9 pass; G2 moved from `unavailable` to `fail`).

## H25 shock library and stressed attainability (2026-11-21)

Task 1 — episodes. Source is WDI `gdp_constant` already in
`data/country_accounts.db`; no new fetch was needed or approved. Rule, stated
once in `shocks/library.py`: recession = a maximal run of ≥1 year with annual
log growth ≤ −1%; crisis = a recession whose cumulative loss reaches 5%;
global-sync = a year in which ≥50% of ≥40 reporting countries contract; a
global-sync episode whose trough is 2020–21 is labelled pandemic. Found **993
episodes** across 202 countries and 11,184 country-years (rate 0.089, median
depth 4.9%, median duration 1 year, 49% crises, 15% global). The only
global-sync year is **2020**; 148 episodes carry the pandemic label. Episode
rate/depth by income: High 0.080/0.047, Low 0.112/0.054, Lower middle
0.082/0.047, Upper middle 0.097/0.052. Calibration keeps the train country fold
only: all-recession rate 0.0874, crisis 0.0429, global 0.0134.

Classes that stayed `unsourced`: **commodity/energy price** (no price series in
the vault), **conflict** and **disaster** (no fetched series). The pandemic label
is set by output co-movement and is now **confirmed** by the crude death rate
added to the accounts on 2026-11-22 (WDI `SP.DYN.CDRT.IN`, already in the vault):
weighted 7.52/1,000 in 2015–19, 8.01 in 2020 (+6.5%) and 8.72 in 2021 (+15.9%),
with 76 and 117 countries more than 10% above their own baseline. The gap
`shock_pandemic_mortality_missing` is closed.

Task 2 — interface. `shocks/schedule.py` hits five targets (`capital`,
`productivity`, `demand`, `population`, `supply`) with modes `none` (default,
strict no-op), `draw` (seeded, from the train-fold distributions) and `fixed`
(explicit event list for tests/replay). Stock targets apply once, flow targets
every year of the episode; both pins still reproduce (legacy 2.5516, sourced
33.752). Transmission ratios (capital 1.0, productivity 0.5, demand 1.0,
population 0.10, supply 0.50) are **hypotheses**; frequency, depth and duration
are observed. `aggregate.py` calls `self.shocks.apply` before supply each year
and reports `results["shocks"]`.

Task 3 — stress. Base is `packs.build("urban")` with H21 sourced defaults and
annual recording; the H18 rows stay marked stale. Seed 23, n=320:

| Set | Regime | dual 100x | dual 1000x | recovery (median/p90) | final scar |
|---|---|---|---|---|---|
| all-widened | none | 67.8% | 32.8% | — | — |
| all-widened | recession | 64.4% | 20.3% | 1 / 3 y | 40.6% |
| all-widened | global | 67.2% | 30.3% | 1 / 4 y | 11.6% |
| hybrid | none | 70.0% | 21.6% | — | — |
| hybrid | recession | 63.1% | 10.9% | 1 / 3 y | 40.8% |
| hybrid | global | 69.7% | 19.7% | 1 / 4.8 y | 11.5% |

Recovery is measured against a **same-draw no-shock counterfactual**, so 1 year
means the path regains the calm level one year after its first shock; the scar
is the end-of-horizon gap to that counterfactual, and repeated recession draws
accumulate it (1-4% of shocked paths are still below the counterfactual at the
horizon). Per-governor on the H15 urban harness,
calm vs shocked, 50 years: all governors have dual 0.00 when shocked and worst
dimension `continuity`; `agent_hook_disabled` is the only one with a calm dual
(0.50) and shock removes it. `null_with_friction` dual is 0 in both.

Task 4 — G10. Held-out country band (pooled p10/median/p90) is
2.76/4.73/9.48%/yr (n=63 test, 139 train); the engine under train-fold shocks
scores **9.57%** → **fail**, logged as `gate_g10`, not tuned. Inside by income
only Low income and Upper middle. Cause noted: one city, no cross-country income
heterogeneity, so a single SD cannot match every group; the pooled band is
scored and groups are reported.

Stamp: **`3/10`** (G4, G7, G9 pass; G1, G2, G3, G5, G6, G8, G10 fail).
Artifacts: `data/reports/{h25_episodes,h25_shocks,gates,model_gaps,
data_use_ledger}.json`, `tests/test_h25_shocks.py` (9 tests). Ledger: 37 slices
(13 sourcing, 24 gate, 4 calibration), 0 overlaps. Model gaps: 27 rows
(17 open, 6 documented, 4 blocked).

### H25 follow-up (2026-11-22): growth attribution for H26

`ext/analysis/growth_sources.py` (report `data/reports/growth_sources.json`,
`scripts/sim/engine/growth_sources.py`) attributes the G1 gap. Headlines: the
pack reaches **10.28x at 20 years with every TFP mechanism off** (band
1.22–3.28x); the capital elasticity is **−0.15**, so capital never binds; energy
and materials are the binder in 43%/57% of years; and `substitution_sigma` 0.01
vs 0.05 moves the 50-year multiple from 0.25x to 31.4x. Cause: energy and
materials demand are defined as a fraction of output, so those factors follow
output and cannot constrain it — the engine has no diminishing returns to the
reproducible factor. Open gap `growth_structure_ak`; no default changed. This is
H26's `structural_misfit` input, and the production-structure choice is out of
H26 scope ("no new mechanisms").

## H26: Calibration, identifiability, parsimony (2026-11-23)

Decision taken by the user before the handout started: **active-parameter budget
≤30** (the handout's proposal), configurable in `identifiability.BUDGET`.

### Task 1 — baseline stability
`ext/pins/baseline_pins.json` records four baselines with their defaults mode,
horizon and gate stamp: `legacy_h21` 2.5516 (pinned), `sourced_h22` 1.73
(historical), `sourced_h23` 5.6468 (historical), `sourced_h25` **33.752**
(pinned). `tests/test_baseline_stability.py` recomputes both pinned rows and
fails when one moves without a new value plus a `## <id>` entry in
`engine_changes.md`. H26 writes no default, so both pins reproduce unchanged.

### Task 2 — targets on free slices
`ext/calibration/targets.py`: 12 country instances (three per income group),
each with its own anchored start state (`initialize.init_from_vault`, 1970).
Targets: PWT `rgdpna` 1970–1990 (growth multiple), `csh_i` 1970–1989
(investment share), `rnna` 1970–1989 (capital-output), WDI population 1970–1990
(population growth). Blocked rather than substituted: energy intensity (WDI
starts in 1990, inside the sourcing window), material intensity (DMC is sourcing
1990–2012 then G9 2013–2023), factor shares (`labsh` 2015–2023 already set
`wage_share`). Ledger is now **41 slices** and checks sourcing vs gate,
calibration vs gate and sourcing vs calibration.

### Task 3 — method
Sobol screen of 384 draws over the 121 sampled parameters; projections per
instance; discrepancy = median absolute log ratio across instances; ridge
emulator on standardised draws (degree 2 only while d ≤ 40, so degree 1 here),
5-fold held-out R² 0.40 (growth), 0.15 (investment share), 0.53 (capital-output),
−0.97 (population growth); implausibility with observation MAD and a 0.02 model
floor; ABC inside the non-implausible bounding box.

**Result: no draw in the widened prior matches the targets jointly.**
`investment_share` (min implausibility 3.34) and `population_growth` (11.70) are
structural misfits; growth and capital-output cannot be satisfied together. The
ensemble is the least-implausible decile, `mode = "least_implausible"`: 39 of
384 draws, ABC accepted 0 of 3000. `posterior.json` stores the band as
`derived`; no default changed.

### Task 4 — identifiability and budget
Shrinkage (posterior/prior sd) and emulator linear-term sensitivity: **0
identified, 64 weakly identified, 57 unidentified**. Active set = the 13 sourced
parameters plus the 17 best-ranked weakly identified ones = **30 active, 99
frozen**; `params/registry.json` carries `status` and `frozen_at`, code
unchanged.

### Task 5 — gates once on the ensemble
Median draw scores **1/10** (G10 only; G6 unavailable on that draw) against the
3/10 baseline. Pass share across draws: G10 0.67, G9 0.33, all others 0.00.

### Task 6 — regenerated headline (50 years)
| Configuration | median multiple | 100x | 1000x | dual-1000 |
|---|---|---|---|---|
| baseline `sourced_h25` | 33.75 | 0% | 0% | 0% |
| widened prior | 829 | 100% | 45.3% | 40.6% |
| hybrid sourced | 556 | 100% | 27.3% | 21.1% |
| calibrated ensemble | 52.3 | 26.6% | 0% | 0% |

Older H18/H22/H23/H25 headline tables are marked superseded.

### Task 7 — required-versus-observed
Re-run with the ensemble's labor share and learning rate; required learning rate
0.438/0.465 at 100x/1000x. Report:
`data/reports/h26_required_vs_observed.json`.

### Artifacts
`ext/pins/`, `ext/calibration/`, `scripts/sim/engine/h26_calibration.py`,
`data/reports/h26_{targets,calibration,headline,required_vs_observed}.json`,
`tests/test_baseline_stability.py`, `tests/test_h26_calibration.py`,
`system_devpt_reports/sim_twn/engine_changes.md`.

### Gaps added
`h26_structural_misfit` (open), `h26_unidentified` (open),
`h26_ensemble_gates` (open), `h26_no_free_slice` (blocked). Ledger 27 rows
(17 open, 6 documented, 4 blocked).

### Out of scope, respected
No new mechanism, no city calibration, no demography. The production-structure
change indicated by `growth_structure_ak` was not made; it remains H26's
reported finding for a later design decision.

## H27 data path: OECD FUA fetcher (2026-11-24)

The user approved a fetcher instead of a manual drop for the OECD metropolitan
data, after confirming that `sdmx.oecd.org` answers from this host.

- `codebase/modules/data_vault/fetchers/oecd_fua.py`:
  `OECD.CFE.EDS:DSD_FUA_ECO@DF_ECONOMY(1.1)` as SDMX CSV
  (`format=csvfilewithlabels`), 2000-2024 request; validator refuses HTML/XML,
  a wrong header and exports under 1,000 rows; `parse()` keeps `OBS_VALUE` and
  adds `level = value * 10**UNIT_MULT`, so the millions convention is explicit.
- `scripts/vault/fetch_oecd_fua.py` → `data/reports/oecd_fua.json`. Result:
  **57,331 rows, 553 FUAs, 2000-2023**, measures GDP (35,487), employment
  (`EMPW`, 10,879) and labour productivity (`LAB_PROD`, 10,965); 12,494
  PPP-GDP rows over **545 FUAs**. Snapshot sha256 `8a459af2…`, 12.05 MB.
- `tests/test_h27_oecd.py` (3 tests): HTML rejected, short export rejected,
  multiplier applied.
- The city layer is untouched (H27 out of scope for it); `city_layer.json`
  keeps the stale `oecd_metro_areas` blocked row, and the H24 gap row is marked
  superseded. Next H27 work: the inbox ingest (`data/vault/inbox/` holds the
  UNEP material flows CSV and the WPP 2024 XLSX) plus
  `scripts/vault_ingest_manual.py`, validators and `docs/manual_drop.md`.

## H27 task 1 — manual data path (2026-11-24)

- `codebase/modules/data_vault/manual.py`: `Drop` registry for `unep_mfa`,
  `wpp_2024` and `oecd_fua_economy`, content-based `classify()` (never by
  filename), validators that refuse HTML/XML, PDF, non-XLSX zips, files under
  1 KB, a missing required column and exports under the minimum row count.
  `scan()` returns a row per file (`valid` / `invalid` / `unclassified`) and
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
