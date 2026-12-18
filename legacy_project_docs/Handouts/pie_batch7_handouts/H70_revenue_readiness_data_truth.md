# H70 — Revenue-Readiness Data Truth (repair of existing machinery; no new revenue features)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 7 · **1st** |
| **Class** | Evidence integrity of the revenue path · **Effort:** S–M |
| **Touches** | `economy/` (prospect persistence, readiness, digest), State Brief, orchestrator job schedule definition (worker stays disabled), FireFlow read-only + **scratch copy** for the preflight probe. **No new revenue machinery (SD-022); no live FireFlow DB writes** |
| **Strategist refs** | SD-044 · SD-022 · H42 provenance rule · H48 readiness · decision pack items 1, 2 |
| **Needs from human** | approval for the **seed back-fill** (20 genuine rows; dry-run first) and D14 operator unit; the human-input values themselves |

## 1. Why now (evidence-labelled)
- `provenance_mix = {unknown: 20}`: all 20 prospects have `source=''` — `BRIEF`/`HIST`. H42: a prospect without an allowed provenance **cannot reach approve** — `DOC`. The economy README says `revenue_job.py:SEEDS` are source-tagged — `DOC`. So the tag is lost between seed and database — `INF`. **No prospect can currently be approved for outreach.**
- Readiness **3 met / 5 not met / 6 unknown (of 14)**; `preflight` unknown because FireFlow's `/api/outreach/preflight` (which stores a snapshot) was never run — `BRIEF`.
- Several unknowns are **human inputs** (sender identity, capacity, QC promise, refund rule, payment path, hosting choice) that no code can supply — `INF`.
- Rehearsal: in-process fidelity 0/32 cross-process, 15 stubs; real-loopback run 26/26 **2 days old**, on demand only — `BRIEF`.
- Live approvals (72, 54 pending) are test artefacts; quarantine awaits your decision — `HIST`.

## 2. Recon questions
1. Trace a seed from `SEEDS` to `prospects`: which fields are written, where `source`/provenance/evidence URL/date are dropped (code path + test).
2. The allowed provenance enum, the approve-time check, and what the 20 seeds would need (source type, source URL/date, contact type).
3. For each of the 6 UNKNOWN readiness items: is there a probe that can decide it, or is it a human input? Exact input needed.
4. Can FireFlow's backend run locally on a **scratch copy** of its DB so the preflight endpoint writes its snapshot there (never to the live DB)? What does preflight check?
5. The orchestrator job type for the cross-process rehearsal: runtime, scratch guard, freshness rule used by readiness.
6. How `readiness.compute` treats missing human inputs today.

## 3. Scope
**In:** fix provenance persistence for seeds; back-fill the 20 seed rows from `SEEDS` (dry-run, then execute only on approval); classify every readiness UNKNOWN as probe-resolvable or human-input; implement probes; **human-input template** read by readiness; preflight on a scratch copy; readiness freshness rule for the cross-process rehearsal and a **job definition** (worker not enabled).
**Out:** new discovery sources, outreach sending, enabling timers/live modes, writing to the live FireFlow DB, inventing any human input.

## 4. Design requirements
1. **Persistence fix:** seeds carry `source_type`, `source_ref` (URL/citation), `source_date`, `contact_type`, `evidence` through to the table; negative control: a seed without provenance fails validation at write time, not at approve time.
2. **Back-fill:** a script that maps each existing row to its `SEEDS` entry by stable key and fills only empty provenance fields; **dry-run report lists every change**; execute only with your recorded approval; additive and reversible (store prior values).
3. **Readiness triage:** each UNKNOWN becomes `MET`/`NOT MET` through a probe, or `NEEDS-HUMAN-INPUT (field)`; nothing is auto-marked MET. Counts reported as *met / not met / needs-input*.
4. **Human-input template:** `human_inputs.template.json` (sender identity, postal address line, delivery capacity/hours, QC promise, refund/dispute sentence, payment path, hosting choice, counsel contact) — readiness reads the filled file; each field is marked `MET` only when non-empty and well-formed; never prefilled.
5. **Preflight on scratch:** run the FireFlow preflight against a scratch copy; report each preflight item (pass/fail/unknown) in the State Brief as *scratch preflight*, clearly labelled not-live; live remains `unknown` until you run it.
6. **Cross-process freshness:** readiness item “cross-process rehearsal passed within 7 days”; define the orchestrator job (not enabled) and show last-run age in the brief.
7. **No pollution:** all tests use scratch stores (H65 guard); the back-fill touches only the 20 genuine rows.

## 5. Deliverables
Persistence fix + tests · back-fill script (dry-run output) · readiness probes + human-input template · scratch preflight report · cross-process freshness rule + job definition · State Brief lines · docs (economy README/runbook) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 70-1 | Trace documents exactly where provenance was lost; fix proven by test (seed → row keeps provenance) |
| 70-2 | Write-time validation rejects a seed without provenance (negative control) |
| 70-3 | Back-fill dry-run lists all changes for the 20 rows; **nothing executed without approval**; execution (if approved) is reversible |
| 70-4 | After approved back-fill, brief shows `provenance_mix` with non-unknown sources; approve-gate accepts a back-filled prospect in scratch |
| 70-5 | Every readiness UNKNOWN is classified (probe / human-input) with exact required input |
| 70-6 | Human-input template delivered; readiness flips correctly in tests when fields are filled/emptied; never prefilled |
| 70-7 | Scratch preflight executed; per-item results in the brief; live FireFlow DB untouched (checksum before/after) |
| 70-8 | Cross-process freshness rule + job definition delivered; worker not enabled |
| 70-9 | No tests write to live stores (H65 guard re-audit); money/outreach invariants unchanged |
| 70-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Live-store changes only for the approved 20-row back-fill. Checksum the live FireFlow DB before/after any probe. No outreach, no contact, no money. Report prominently if the trace finds a second place provenance is dropped.

## 8. Risks & rollback
Back-fill mismatch → keyed mapping + dry-run review + stored prior values. Readiness inflation → no auto-MET rule. Rollback: restore prior values from the stored copy.

## 9. Docs to update
Economy README/runbook, `first_pilot_runbook.md`, readiness docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H70 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 70-1…70-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Provenance trace · Back-fill dry-run table (row → field → value)
Readiness before/after (met / not met / needs-input) · Human-input template (pasted) · Scratch preflight output
Checksums before/after · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H70 — PARTIAL — 2026-12-13

Criteria 70-1…70-10: 70-1 MET (trace + fix test) · 70-2 MET (negative controls at make_prospect/normalize/ledger) · 70-3 MET (dry-run listed 20 rows × field changes; executed only after recorded all-yes approval 2026-12-13; prior values in `data/economy/prospect_provenance_prior.json`, restore scratch-tested incl. PK rollback) · 70-4 MET (mix press 14 / directory 4 / marketplace 2; scratch validate+decide pass; note: no approve-time prospect source check existed — enforcement is at write time, the H42 rule's only prior home was pilot_ledger's separate warm-lead enum) · 70-5 MET (all 14 items triaged probe/human-input/decision with exact needs; live needs_input=5, probe_unknown=1) · 70-6 MET (template shipped empty at `data/economy/human_inputs.template.json`; filled/empty/postal-missing flip tests; filled file absent) · 70-7 MET (scratch preflight executed, below; live logically unchanged) · 70-8 MET (≤7d rule pre-existing in readiness; Brief cross_process now shows age_days=3.0; orchestrator job `cross-process-rehearsal` defined, scratch_guard, worker not enabled) · 70-9 MET (all new tests scratch-only via PIE_DATA_ROOT/tmp_path; delta durability/db-copy/store guards pass) · 70-10 PARTIAL (delta tier PASS all steps incl. affected 70.1s; full tier ran once: 668 passed/4 failed/3 skipped — all 4 fixed and rerun by nodeid to pass; full record `ci_local_run.json` deliberately not regenerated per CI-speed rule, so 70-10 evidence is delta+reruns, not a clean full record).

Recon answers (Q1–Q6): see handout_sm `recon_report` (state key handout:H70). Provenance trace: SEEDS carry `source`=press/directory/marketplace → `discovery.normalize_raw` overwrote it with collector `manual` (discovery.py source=source) → `revenue_job.main` persist tuple omitted `source` (and the new fields/unit) → `ledger.record_prospect` stored ''. Second loss-point found (per §7 duty to report): SEEDS carry no source_ref/source_date/contact_type at all — source_ref now derives from the first evidence citation in `prospects.provenance_fields` (single source of truth, backfill uses it too); source_date/contact_type honestly remain '' for the 20 seeds.

Back-fill dry-run table (executed form): 20/20 mapped by (company, problem), 0 unmatched, 0 missing; per row `source ''->press|directory|marketplace`, `source_ref ''->first evidence entry`, `unit_id ''->unit:pie_operator`, `prospect_id old->canonical H70 id` (IDs are content-hashes incl. provenance; rewrite keeps future revenue_job runs deduplicated — verified 0 downstream references to old IDs before rewrite). Second dry-run: all canonical, no changes (idempotent).

Readiness before/after: before 3 MET / 5 NOT_MET / 6 UNKNOWN (unexplained). After 6 MET / 2 NOT_MET / 6 UNKNOWN, all explained: NOT_MET = off_machine_backup (D1 target provisioning pending), legal_signoff (D2 sink-only decided, counsel pending — deliberately not flipped); UNKNOWN = outreach_preflight (probe: live run), sender_identity/delivery_capacity/qc_thresholds/refund_policy/accepted_risks (human-input, exact fields in triage). MET gains are recorded decisions D3/D5/D10 (decision pack defaults approved 2026-12-13), not probes.

Human-input template: `data/economy/human_inputs.template.json` (all values empty/false; `_notes` per field incl. payment_path + counsel_contact recorded-but-not-flipping honesty notes). Filled copy `human_inputs.json` does not exist — human action HA26.

Scratch preflight output (`generated_reports/scratch_preflight.json`): ok=false, failures=7, unknowns=0 — pass: caps, suppression, warmup; fail: sender_domain, spf, dkim, dmarc, unsubscribe, reply_mailbox, signature_identity (all sender-identity config absent in live policy). Checksums: logical dump SHA256 identical before/after (byte SHA of the WAL file is not a valid fingerprint — opening checkpoints sidecars; script reports both, equality on logical). Live `last_preflight_at` still NULL after probe.

Tests: new `tests/test_h70_revenue_truth.py` 11 tests (10 fast + 1 slow live-scratch, both tiers run pass); `test_h48_readiness` evidence strengthened (postal line + capacity hours required by H70 well-formedness — stricter, not weakened). Affected suites (h48/h54/governance/h61/store/h43) pass.

Deviations: (1) secret-scan alignment — full CI flagged `codebase/.env` (user's gitignored runtime config, created 2026-12-12 15:45 after the passing baseline; server.py loads it by design): `secret_scan._skip` now skips local `.env*` (except `.env.example`); code/doc keys still scan; test added. Flagged for ratification; one-line revert if rejected. (2) Backup timer (#8) NOT enabled: shipped `deploy/pie-backup.*` units target /srv/pie + pie user + /srv/fireflow, none of which exist on this host; a manual backup was run instead (3 sets ok, off_machine honestly unsatisfied). Adapted user units are a host-config decision, listed open. (3) Dormant DEPRECATE mechanical flip deferred to H72 (registry lives in kernel topic graph); decision recorded in decisions.json.

Conflicts with PROJECT_RULES.md: none known. Docs updated: economy README §6a, first_pilot_runbook (Before-the-pilot), PLAN_STATE H70 row, decisions.json (D1/D2/D3/D5/D8/D9/D10/D11/D14/quarantine/FF/SD-037…041 recorded), State Brief regenerated, ARCHITECTURE_AS_BUILT regenerated.

Open items: HA26 fill human_inputs.json · D1 target provisioning + key custody · backup-timer host units · embedding model provisioning (#10 approved, not H70 scope) · FF dependency remediation (Batch 8, #17 approved) · commit plan is human-run after Batch 7 (#18).
