# H85 — Deliverable-Existence & Claims Audit (handouts H40–H84 vs the repository)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 10 · **1st** |
| **Class** | Evidence integrity (claim-vs-artefact) · **Effort:** M |
| **Touches** | audit script + report (new files), rules registry (new rule + guard), State Brief section, docs. **Read-only on stores and code; no repair beyond additive stubs flagged for humans** |
| **Strategist refs** | SD-060 · H71/H66/H81 lessons · closure verification (H55/H61/H71) |
| **Needs from human** | decisions on any *missing deliverable* the audit surfaces (recreate, retire, or mark never-intended) |

## 1. Why now (evidence-labelled)
- **H81 found no `outreach_policy.md/.json` in the repository**, although the H42 report listed those documents as delivered (criterion C10) and later docs repeated it — `HIST`.
- Earlier claim-vs-artefact mismatches: OPS-04 “hash-chained audit” did not exist (H71); the restore drill's ledger-audit path never existed (H66); the integration-contract test was missing (H55) — `HIST`.
- Closure verification covers **register items** (43), not *deliverables named in handout completion blocks* (scripts, docs, files, registry entries, jobs) — `INF`.
- Handout completion blocks are extracted verbatim by script (`combine_reports.py`), so file/command references are machine-readable — `HIST`.
- ~45 handouts have been executed; some paths changed (archived to `legacy_project_docs/`, renamed, regenerated) — `HIST`.

## 2. Recon questions
1. Where completion blocks, handout files and PLAN_STATE rows live (including archived locations) and how to enumerate every §10 block H40–H84.
2. How deliverables are referenced in prose: paths, module names, commands, registry ids, job types, rule ids — what patterns are reliably extractable.
3. What counts as “exists”: file present, importable, command runs (`--help`/`--check`), registry entry resolves, job type registered, test collected.
4. The known mismatch: any trace of the H42 policy documents (search history/other repos/FireFlow tree), including `generated_reports/` and the FireFlow repo.
5. Existing evidence counters (H71) that can serve as the audit's non-vacuity proof (items examined).

## 3. Scope
**In:** extract all deliverable references from handouts/§10 blocks; verify each; classify; produce a report and a State Brief summary; add a rule + guard so future handouts cannot close with unresolved deliverable references.
**Out:** recreating missing deliverables, editing historical blocks, changing code behaviour, deployment.

## 4. Design requirements
1. **Extractor:** from each §10 block and handout *Deliverables* section, collect references of types: file/doc path, script/command, module/symbol, registry/rule id, orchestrator job type, test name, generated artefact. Keep source pointer (handout id, line).
2. **Verifier per type:** path exists; module imports; command's `--help`/`--check` runs on scratch; registry/rule id resolves; job type registered; test collected; generated artefact present with a generation stamp. Verification reports **evidence counts** (non-vacuity: 0 references examined ⇒ red).
3. **Outcomes:** `EXISTS / MOVED (new path) / REPLACED (superseded by X) / MISSING / UNVERIFIABLE (reason)`; `MISSING` is a finding with severity (S1 money/outreach/legal, S2 evidence, S3 docs).
4. **H42 investigation:** report explicitly what happened to the outreach-policy documents (never created / created elsewhere / deleted) with evidence; propose the correction (generate from code constants, as H81 did, or recreate) — **do not create without approval**.
5. **Negative controls:** a planted reference to a nonexistent path/command/rule must be reported MISSING; an empty reference set must turn the audit red.
6. **Rule + guard:** register “every deliverable referenced in a completion block resolves (or is marked MOVED/REPLACED/RETIRED with reason)”; the guard runs the verifier over new blocks at close (`close_handout` integration if feasible, else CI step); the meta-guard stays green.
7. **State Brief:** counts by outcome and severity; list of open MISSING items with owners.

## 5. Deliverables
Extractor + verifiers + report · negative controls · H42 findings note · rule + guard · State Brief section · tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 85-1 | Extractor covers all handouts H40–H84 and reports the number of references per type (non-vacuity) |
| 85-2 | Every reference classified EXISTS/MOVED/REPLACED/MISSING/UNVERIFIABLE with evidence |
| 85-3 | MISSING items listed with severity and proposed resolution; none silently ignored |
| 85-4 | H42 outreach-policy documents traced to a conclusion with evidence; correction proposed, not applied |
| 85-5 | Planted-missing reference is caught; empty reference set is red (negative controls) |
| 85-6 | Rule registered ENFORCED with enforcing check; meta-guard green |
| 85-7 | Guard runs on new completion blocks (at close or in CI) and fails on an unresolved reference (test) |
| 85-8 | State Brief shows audit counts, MISSING list and last run |
| 85-9 | No stores modified; read-only except report files; no deployment |
| 85-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Read-only verification; commands run only with safe flags on scratch. Do not edit historical completion blocks; add a separate resolutions file. Report prominently any MISSING item touching money, outreach or legal wording.

## 8. Risks & rollback
False MISSING from path moves → MOVED detection with search roots. Over-strict guard → allow-list with expiry. Rollback: guard/step removable; report additive.

## 9. Docs to update
HANDOVER (closure + deliverable rule), rules registry, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H85 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 85-1…85-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Reference counts by type and outcome · MISSING list (id → severity → resolution)
H42 findings (pasted) · Negative-control outputs · Rule/guard evidence · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (missing deliverables)
```

### H85 — PASS — 2026-12-15

Criteria 85-1…85-10: 85-1 MET (extractor over all 45 handouts H40–H84 from sim_twn + legacy archive, §10 blocks (last verdict) + §5 Deliverables; 650 references examined — by type FILE/ARTEFACT/COMMAND/MODULE/RULE/JOB/TEST counts in deliverable_audit.json) · 85-2 MET (every ref classified: EXISTS 197 / MOVED 358 / UNVERIFIABLE 90 / MISSING 5 rows (4 unique); verifiers: path+suffix/glob search, --help runs for commands (parallel, cached), find_spec prefix-walk for modules, rules+decisions+register scan for ids, orchestrator templates for job types, test-file+node check) · 85-3 MET (MISSING listed with severity: human_inputs.json S1 (×2 refs, HA26 human-owned), Age5GroupSex_Medium.csv S2, economy_pre_h57 snapshot S2, downloads.json S3; resolutions file dispositions all four) · 85-4 MET (H42 traced: outreach_policy.md/.json + lib/outreach_policy.js EXIST in sibling FireFlow repo ../reddit-clone/backend/; no copy in this repo (find + backup manifests searched); classified MOVED-external; correction proposed in report (cite external path / generate copies only on approval) — NOT applied) · 85-5 MET (negative controls pass: planted nonexistent path + planted rule id ZZZ-99 both MISSING; empty reference set -> guard RED '0 references examined') · 85-6 MET (CLM-01 registered ENFORCED in rules_registry.json (rule_index updated); rules --check green: 54 rules, closures 43/43) · 85-7 MET (CI step 'deliverable existence audit (H85)' added to ci_local common steps, runs check_deliverables.py --check in delta+full (19.1s); fails on unlisted MISSING (guard_check unit-proven); close_handout integration not feasible without harness change — CI placement chosen per handout fallback) · 85-8 MET (State Brief docs.deliverable_audit probe: examined/by_outcome/by_type, open MISSING list with allow-list flags, last_run from summary mtime) · 85-9 MET (no stores modified: verifier read-only (find_spec subprocess, --help runs only); reports written are deliverable_audit.md/json + resolutions (additive)) · 85-10 MET (delta+full PASS 2026-12-15, full 755 passed/3 skipped, 18 steps incl. new guard; doc-parity unaffected; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 handouts H40–H84 = 45 files across system_devpt_reports/sim_twn/pie_batch* + legacy_project_docs/Handouts/pie_batch* (prefer verdict-bearing pie_batch file over duplicates/combined reports). Q2 reliably extractable: backticked paths/commands, bare path tokens, rule-id pattern, dotted modules, :: test nodes, single-word job tokens. Q3 exists = exact path, else suffix/glob MOVED, command --help rc, find_spec, registry/register resolution, test node present. Q4 H42: files exist ONLY in sibling FireFlow repo (../reddit-clone/backend/) — conclusion MOVED-external (see Criteria). Q5 non-vacuity counter = examined count (0 => RED) + planted-ref controls.

Reference counts: examined 650 — EXISTS 197, MOVED 358, UNVERIFIABLE 90 (job-word tokens + help failures/timeouts + wildcard test nodes), MISSING 5 (4 unique refs).
MISSING list: Age5GroupSex_Medium.csv -> REPLACED (WPP2024_..._Medium.csv.gz in vault, fetch_log evidence) · downloads.json -> RETIRED (transient UN catalogue; fetch_log retained) · economy_pre_h57_20261210T143142Z.db -> ACCEPTED_MISSING (only -shm/-wal sidecars remain; migration done) · human_inputs.json (S1) -> ACCEPTED_MISSING (human-owned HA26 input, deliberately absent).
H42 findings: outreach_policy.md/.json exist at ../reddit-clone/backend/ (+ lib/outreach_policy.js); absent from this repo and its backups; H42 claim true in FireFlow repo only. Correction proposed, not applied.
Negative controls: planted path/rule -> MISSING; empty set -> RED (test_h85_audit).
Tests: new test_h85_audit (6 tests incl. live guard pass); delta+full PASS (755/3). Deviations: (1) guard wired into CI rather than close_handout (handout-sanctioned fallback); (2) extractor hygiene fixes during audit (globs, CC-BY-4.0 fragment, dual-extension shorthand, register scan for SD/SF ids) — disclosed in audit iterations. Conflicts with PROJECT_RULES.md: none. Open items (human decisions): H42 correction approval (cite external path vs generate copies); economy_pre_h57 snapshot loss acknowledgement; human_inputs remains HA26. Docs updated: deliverable_audit.md/json (new), deliverable_resolutions.json (new), rules_registry CLM-01, HANDOVER pointers via PLAN_STATE, Brief docs probe.
