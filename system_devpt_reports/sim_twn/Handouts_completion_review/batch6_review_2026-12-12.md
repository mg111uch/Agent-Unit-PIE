# Batch 6 Review & Decision-Ledger Update

> **Date:** 2026-12-12 · **Input:** Batch 6 combined report + State Brief (full) + contamination report, store-touch audit, gate re-evaluation, pre-registration note, dormant pack. Labels: `BRIEF` measured · `HIST` agent-reported · `INF` my inference · `DER` my arithmetic.

## 1. Verdict
**Continue — Batch 6 is the first batch where every “open concern” was either confirmed with evidence or closed.** Five PASS; **639 tests pass / 3 skip**, local CI 16 steps green, FireFlow jest **87/27 suites + bun 42** now run from PIE, **three backup sets fresh (2.2 h)** including `orchestrator.db` and the FireFlow DB (72 tables), store coverage **100 %**, descriptors **17/17**, decision ledger **26 nodes**. `healthcheck rc=1` is now caused **only** by `OFF_MACHINE` (D1).

What the batch *proved*:
1. **My contamination inference was right:** all **72** live approvals are test artefacts (`test_f03` StoreBatchTest, 18 bursts of 4). After the guard landed the count stayed **72 / 54 pending** — no new contamination. Quarantine is proposed, **not executed** (your report-only choice). The funnel's approvals number and the approvals page are meaningless until you decide.
2. **A safeguard had been a silent no-op for ~6 days:** the restore drill's `ledger_audit` pointed at a path that never existed (`backend/scripts`), so it was skipped since H46; fixed (`7/7 ok`). This is the same failure class as H54 and the missing contract test: *a check that runs nothing reports success.* → Batch 7 adds a **non-vacuity audit**.
3. **Data was not the main reason the engine fails.** Gates stay **3/11**; H68 moved G5 and G11 from *data gap* to *model structure*; classes now **data 1 (G6) · structure 5 · real mismatch 2 · unit 0**. My H68 pre-registered note was wrong in one place (G11 measured ages made MAE slightly *worse*, 8.51→8.63 y) and the agent reported it — good practice. **Data-only work on the engine is nearly exhausted; further progress needs mechanism work (D8′).**
4. **The class-integrity flaw was real and is corrected:** v1.2's infrastructure 7.598 came from `internet_users_total` (share × population); reclassified to access; **v1.3 coverage is 3/9** (same pillars as v1.1), IND **2.410**, WLD **1.491** (balanced). Pace IND **5.16 %/yr** (4.50–5.55), WLD **2.20 %** (1.98–2.32); required for 1000×: 14.82 %/yr @50 y. At the observed IND pace 1000× takes ≈ **137 y**, WLD ≈ **317 y** `DER` (not a forecast). The trademark series is a *within-reporter break* (not composition) and electricity production is archived at source — both `REVIEW`-excluded.

## 2. Verification (strict)
| H | Reported | My read | Notes |
|---|---|---|---|
| H65 | PASS | **Accept** | guard: 0 live rw in 49,207 connects (+4 import-time residual connects disclosed); flaky test = PATH-dependent `lint-imports` console script, 50/50 shuffled reps; **perf gap still unexplained** (5 idle runs 254–297 steps/s, median 285 = 76 % of H09; CI runs 356–392 intermittently); approvals cap 50 / expiry 30 d |
| H66 | PASS | **Accept — high value** | six FireFlow resolvers → one; **per-set freshness** (masking bug confirmed and fixed); real backup 13 stores in ~6 s; drill ok; preflight stays honest-unknown (*no stored snapshot*; FF endpoint not run). Timers still disabled |
| H67 | PASS | **Accept** | guard: bounded-derived cannot be scale (2 negative controls); space series verified/fetched (1052 rows, 101 countries) but pillar uncomputed (sole weak indicator) |
| H68 | PASS | **Accept** | no new source used; WPP CC-BY verified; fossil index fetched but held `REVIEW`; **energy price level remains the only data gap** (paid IEA / basket judgement) |
| H69 | PASS | **Accept with one deviation** | `MISSION_MAP`'s “pillars with no ACTIVE capability: config, extractors, ontology, patterns, sim, utils” are **kernel owner-groups, not the nine CCI pillars** — the map cannot yet say that *space, resilience or scientific capability have no capability behind them*. Many registry rows still carry `inputs=['tbd']` |

## 3. Calibration of my Batch 6 predictions
| Prediction | Outcome |
|---|---|
| Tests write into the live DB | ✅ confirmed (72/72) |
| Backup freshness could be masked | ✅ confirmed and fixed |
| Bounded-derived index inflation | ✅ confirmed; coverage fell 5/9 → 3/9 |
| Data-first gate recovery would move gates | ❌ 0 flips; two reclassifications only |
| Closure burn-down would find defects | ❌ (earlier) 0 failures in 26 — but the *non-vacuity* class did appear (drill ledger audit) |
| Mission map answers pillar coverage | ❌ implemented as owner-groups |

## 4. New facts and implications
1. **The revenue pipeline has a data blocker, not just a decision blocker.** `provenance_mix = {unknown: 20}`: all 20 prospects have `source=''`. H42's rule — *a prospect without an allowed provenance cannot reach `approve`* — means **none of the 20 can be approved even if you wanted to**. The economy README says the seeds are “source-tagged” in `revenue_job.py:SEEDS`, so the tag is **lost at persistence** `INF`. Cheap to fix; it belongs in Batch 7 (existing machinery repair, not new machinery — SD-022 allows it).
2. **Readiness is 3 met / 5 not met / 6 unknown of 14** and `preflight` is unknown only because FireFlow's `/api/outreach/preflight` was never run (writes a snapshot). Several unknowns are *human inputs* (sender identity, capacity, QC SLA, refund rule, payment path, hosting) that no code can supply.
3. **Rehearsal fidelity is unchanged:** in-process 0/32 cross-process, 15 stubs; the real-loopback run (26/26) is **2 days old** and only on demand.
4. **FireFlow dependency exposure is unchanged:** backend critical 3 / high 20; frontend critical 3 / high 18 (audit dated 12-07). The “30 fix-now” from H51 was never approved or applied; `accepted_risks` in the brief lists only two items. FireFlow is not deployed, so exposure is latent — but it must be resolved before any hosting decision.
5. **Doc debt persists:** parity **0/16 PASS** for seven batches; `status.md` files stale since August; 9 doctor warnings (derived topic exports, logs 203 rows); embeddings still `degraded→jaccard`.
6. **Decision backlog is the real queue:** 18 open decisions in your ledger, plus approvals the agent cannot take for you (quarantine, dormant 2+2, FF default path, SD ratification, D14, D8′).

## 5. Decision-ledger update
SD-037 (tests/live-store), SD-038 (durability signals), SD-039 (index class integrity), SD-040 (gate data-first), SD-041 (descriptors/ledger) → **IMPLEMENTED** (ledger still shows PROPOSED — ratify). SD-036/D8′ **pending**; evidence: **5 structure + 2 mismatch gates are not data artefacts**. **NEW:** SD-043 *Safeguard non-vacuity* (every safeguard proves it executed ≥1 real assertion; empty/missing target → red) · SD-044 *Revenue-readiness data truth* (seed provenance persistence, preflight on a scratch copy, human-input template, fresh cross-process pass) · SD-045 *Mission-pillar re-map* (capabilities/modules → the nine CCI pillars + levels; moonshot readiness matrix) · SD-046 *Structural diagnosis before mechanism work* (design-only study producing the D8′ protocol and ranked mechanism candidate cards) · SD-047 *Twin evidence gaps by value of information* · SD-048 *FireFlow dependency remediation* (Batch 8, needs your approval) · SD-049 *Doc-freshness restoration by generation* (Batch 8).

## 6. What I need from you
See **`decision_pack_2026-12-12.md`** — I have grouped the 18 open decisions into *safe-to-accept defaults* (one-line replies) and *needs-your-judgement* items. The three highest-leverage: **(1)** approve the quarantine of the 72 test rows (+ D14 backfill of the 20 seeds), **(2)** decide **D8′** (approve the protocol; mechanism work still needs a per-mechanism approval), **(3)** enable the backup timer and pick **D1**.

## 7. Information requests
`state_brief.md` (as now) · output of `h65_quarantine_proposed.py` dry-run id list (to spot-check) · whether FireFlow's backend can be started locally on a scratch DB copy for the preflight probe · list of `inputs=['tbd']` registry rows count.
