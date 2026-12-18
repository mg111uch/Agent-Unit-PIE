# Batch 5 Review & Decision-Ledger Update

> **Date:** 2026-12-11 · **Input:** Batch 5 combined report **with `state_brief.md`** (thank you — it is now my primary evidence) + commit plan, unit-tag memo, layering memo, gate re-evaluation, Scale Index v1.2 report. Labels: `HIST` agent-reported · `BRIEF` measured in the State Brief · `INF` my inference · `DER` my arithmetic.

## 1. Verdict
**Continue; the instruments now measure honestly — which is why they reveal uncomfortable things.** Five handouts closed (H60 PARTIAL on one criterion, H61–H64 PASS), you decided A/B/C (applied), D12 = C two-part, D13 = C hybrid, and the closure registry moved to **22 verified / 4 partial / 0 failed / 17 unverified** of 43. The State Brief lets me check claims against measurements, and four findings matter more than the pass/fail table:

1. **Unit declarations flipped zero gates.** H63 re-ran 11 gates: **3 pass (G4, G7, G9)**, 8 fail — classified **data gap 3 · model structure 3 · real mismatch 2 · unit-resolved 0**. My Batch 4 hypothesis (“failures might be unit artefacts”) is **refuted**: the engine fails real regularities (urban scaling β 1.000–1.050 vs held-out 1.149; urban adoption; role-status sign; growth volatility). *Progress now needs data (deflator, energy price, WPP ages) and, afterwards, gate-targeted mechanism work — which the D8 “freeze mechanisms” choice currently blocks.*
2. **One missing environment variable silently disables four safeguards.** `FIREFLOW_DIR` is unset in the PIE environment → FireFlow DB not backed up or inventoried (`fireflow: null`), outreach **preflight unknown**, FireFlow jest/bun **skipped in CI** (reason text claims the repo “is not on this host”, yet healthcheck resolves `/home/manigupt/Hello/reddit-clone`), and FireFlow suites were last measured **12-08**. Two path resolvers disagree (`paths.py` vs `FIREFLOW_DIR/DB`). `BRIEF`.
3. **Tests appear to write into the live economy database.** H61 notes the live `economy.db` gained columns “during affected test runs”; `approvals` rose **40 → 60 → 72 rows (54 pending)** across H61–H64 with no human review and the runner timer disabled. Unless explained, the approvals queue you are asked to review contains **test artefacts** and the funnel's approvals metric is polluted. `INF` from `BRIEF`+`HIST`.
4. **The index repeated the flaw I flagged.** v1.2's infrastructure pillar for India is **7.598**, driven by `internet_users_total` = *share × population*. Multiplying a bounded share by population does not make it a scale quantity, and the low-base rule never fired because the *count* baseline is large. Leave-one-out: without infrastructure IND falls **3.007 → 2.385 (−20.7 %)**. WLD's technological pillar is **0.766 (<1)** — a composition artefact until shown otherwise. `HIST`+`INF`.

## 2. Verification (strict)
| H | Reported | My read | Notes |
|---|---|---|---|
| H60 | PARTIAL (U1–U9 MET, U10 PARTIAL) | **Accept, with a masking query** | Store coverage **90.9 %**; workspace snapshot restores **218/218**; commit plan = 7 groups (354 files). **But** `backup.age_hours 2.1, stale:false` is the *workspace* manifest; the last *data* backup is **2026-12-04** and `orchestrator.db` has none. If staleness takes the newest manifest of any kind, a workspace snapshot masks stale DB backups. `healthcheck rc=1`; off-machine `UNSATISFIED` |
| H61 | PASS (V4 via documented-blocker clause) | **Accept** | 15 more closures checked; **0 failed**; partial probes were 3 not 4 (FIN-04 upgraded; REV-06/D2 and OPS-01/D1 blocked). Meta-guard now collects/compiles, not just exists. Unit table **empty**; decision pending |
| H62 | PASS (D13 = C) | **Accept** | 4 SCCs → **3** after one fix; admission/ratchet clean. **No general layering document ever existed** (intended = CONTRACT §2 forbiddens) — my Batch 4 assumption was wrong. Only **1 of 17** module dirs has `module.json`, so admission is mostly vacuous today |
| H63 | PASS (delta gate) | **Accept** | gates run through the orchestrator in 20.1 s; top-4 unit gaps remain **undeclared** (labour series is a participation %, not persons; no energy-price or finance basis in vault) |
| H64 | PASS (delta gate) | **Accept scope, query validity** | Scale coverage **5/9**; guardrails per concern: environment **BREACHED** (verdict flips only if *intensity* is primary — disclosed). Pace IND median **5.68 %/yr (4.99–6.57)** — *inflated by the infrastructure artefact*; baseline sensitivity IND 3.969 / 3.007 / 1.456 (1990/2000/2010) |

**Process notes:** the agent also shipped a dev-flow/efficiency program (CI tiers, fingerprint cache, 8 new tools, session summaries). I did not request it; it is your call and appears useful. Two consequences: (a) the State Brief `tests.suites` is **empty** and “fast tier” is listed **not run this cycle**, so PIE test counts are no longer machine-recorded; (b) the **perf guard was made advisory** after failing at **256 vs a 317 floor** (H09 baseline 373.2; H58 measured 382–409 only a day earlier) — a ~33 % drop in one day that is explained only as “host drift”. A known **flaky test inside the enforcement layer** (`test_deliberate_scratch_violation_breaks_contract`, fails only in large mixed batches) is unresolved.

## 3. Calibration of my Batch 5 predictions
| Prediction | Outcome |
|---|---|
| Closure burn-down would find defects | ~✅/❌ **0 failures in 26 checks** (H54's defect was the exception) — closures were largely true; good news |
| Layering would drift from intent | ❌ no intended layering existed |
| Units declarations would reclassify failures | ❌ **0 unit-resolved** |
| Guardrail forking paths need pre-registration | ✅ verdict flips only under variant (b) — now disclosed |
| Index class rules would prevent inflation | ❌ derived-from-bounded counts slipped through |
| Backup freshness reporting is reliable | ❓ possible masking (to verify) |

## 4. Moonshot instrument panel (today)
| Instrument | Reading | Honest caveat |
|---|---|---|
| Stylized-fact gates | **3 / 11** | 8 fails: 3 data · 3 structure · 2 real; units cleared 0 |
| Scale Index coverage | **5 / 9** (IND 3.007, WLD 1.306) | infrastructure artefact; WLD tech < 1; space 0 |
| Guardrails | environment **BREACHED** → `admissible=false` | verdict flips only under intensity-primary |
| Required pace for 1000× | 14.82 %/yr @50 y · 7.15 @100 y · 3.51 @200 y | `DER` |
| Observed IND pace (index) | 5.68 %/yr median → 1000× ≈ **125 y** (109–142); without the infrastructure pillar IND CAGR 4.44 % → ≈ 157 y | `DER`, not a forecast; WLD 1.34 %/yr → ≈ 519 y |
| Units declared | parameters **16 / 132** | top-4 gaps undeclared |
| Closures verified | **22 / 43** | 17 left (all S2) |
| Cross-process rehearsal | 26/26 on demand; in-process fidelity 0/32 | unchanged |

## 5. Decision-ledger update
SD-031…SD-035 **implemented** (SD-031 partial). **SD-036 NEW — revise D8:** replace the blanket mechanism freeze with *gate-targeted mechanism work* (one mechanism per handout, pre-registered hypothesis per failing gate classified `model structure`/`real mismatch`, held-out protocol and thresholds unchanged, claims stay MECHANISTIC_SCENARIO) — **D8′, your decision**; not scheduled until data gaps close (H68). **SD-037 NEW** — test integrity: live-store isolation guard, flaky-guard root cause, perf-drop triage, approvals backlog policy (H65). **SD-038 NEW** — durability-signal integrity: one FireFlow path resolver, per-set backup freshness, FireFlow DB backup, preflight and CI restored (H66). **SD-039 NEW** — index class-integrity: bounded-derived indicators inherit the bounded class; balanced-panel world aggregates (H67). **SD-040 NEW** — gate recovery II, data first (H68). **SD-041 NEW** — descriptors for all modules, mission map, kernel decision ledger (H69). **SD-042 NEW** — doc freshness restoration (Batch 7; parity still 0/16 PASS, many `status.md` stale since August). D13 = C **decided**. **D14 NEW:** create `unit:pie_operator` and back-fill (memo: prospects 20 + approvals 60; now 72).

## 6. Human actions (each minutes)
**Now:** (1) **Set `FIREFLOW_DIR`** (and DB path) in the PIE environment — restores FF backup, preflight, CI. (2) **Run a real data backup** (`scripts/ops/backup.py`) and confirm `orchestrator.db` appears; enable the backup timer. (3) Decide **D14** (operator unit + back-fill) and **D8′**. (4) Fill `data/economy/provenance.json` (stamps 60 → 100 %). (5) Decide whether to execute the **7-group commit plan** (354 files touched since 12-04) via the sanctioned path. (6) Provide the embedding model once (offline cache) — embeddings are still `degraded→jaccard` (contradiction gate FN 4/7). **Whenever ready:** D1/D2/D5/D10/D9 unchanged since 12-05; sink drafts to read (but see finding 3 first).

## 7. Information requests
Provenance of the 72 `approvals` rows (created_at/creator/test markers) · the backup manifest list (data set vs workspace set) · result of `FIREFLOW_DIR` fix · fast-tier test count and wall-time · load average during the perf failure.
