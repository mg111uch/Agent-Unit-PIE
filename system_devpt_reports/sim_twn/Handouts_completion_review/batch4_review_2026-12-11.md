# Batch 4 Review & Decision-Ledger Update

> **Date:** 2026-12-11 · **Input:** `BATCH4_combined_completion_report.md`, `H55_amendment_proposals.md`, `H56_mutation_records.md`, `H59_recon_memo.md`. Not supplied: `state_brief.md`, §10 blocks. Labels: `HIST` agent-reported · `DOC` supplied doc · `INF` my inference.
> *Note:* I did not issue a separate master handout for Batch 4 (the handouts were already in use); the Batch 5 master below is **v4** and absorbs it.

## 1. Verdict
**Continue — Batch 4 delivered the enforcement layer it promised.** Five PASS; PIE tests **481**; local CI **13/13**; 4/4 import contracts kept; **3/3 scratch mutants caught**, including the exact H54 ack-omission class; Pint at boundaries only with perf **382–409 vs 373.2 steps/s**; a thin orchestrator with crash→stale→checkpoint-resume proven exactly-once; zero frozen-file edits; ₹0 LLM spend. Several honest partials are *more informative than the passes*:
1. **32 of 43 closed S1/S2 items are `UNVERIFIED CLOSURE`.** Three quarters of what the registers call “closed” has no executable check. H54 showed that this is where defects hide.
2. **H55 had to *restore a missing integration-contract test*** — the CONTRACT’s only enforcement had silently lapsed. Rules whose enforcing artifact can vanish need a meta-guard.
3. **The intended layering is falsified by the code** (layers/independence contracts not adopted; **4 import cycles**). The architecture you believe in and the one you have differ.
4. **Units coverage is thin where it matters for gates:** parameters **16 / 132 declared** (102 inferred, 14 undeclared), state variables 4/10; 8 VoI-ranked gaps led by the **labour anchor**.
5. **Everything from Batch 4 is uncommitted in the PIE workspace** (no git commands, by design for kernel patches) — a loss/review risk that grows each batch.

## 2. Verification (strict)
| H | Reported | My read | Notes |
|---|---|---|---|
| H55 | PASS (P7 4/11 probes PARTIAL) | **Accept; P7 is a genuine PARTIAL** | 39 rules: 19 ENFORCED / 5 PARTIAL / **15 MANUAL** / 0 BROKEN. Amendments A (FF exception), B (D6 APPROVED), C (closure rule) are **diffs awaiting you** |
| H56 | PASS (Q7 not attempted) | **Accept** | Fast profile derandomized, +25 s CI; deep 35.3 s. Outbox machine **stubs kernel publish** (event_adapter has its own tests). **FireFlow money-plane has no property tests** — PIE-only was your choice; it stays a *pre-live gate* |
| H57 | PASS | **Accept; 60 % stamp completeness is real** | fee/template versions are `_UNKNOWN` until **you** fill `data/economy/provenance.json`; Unit-tag offenders **prospects 20/20, approvals 40/40** (ratchet, not clean); rejection enforced only at `fiscal_runs` |
| H58 | PASS (S1–S10 MET) | **Accept** | perf tolerance **85 %** (I proposed 2 %; host variance) — loose but documented; CI caught a package-shadowing bug (`ext/units` vs `ext/units.py`) |
| H59 | PASS (T1–T10 MET) | **Accept** | thin build over Snakemake (37 wheels)/doit/huey — sound reasoning in the memo. **New persistence store `data/orchestrator.db`** — is it in the backup/integrity set? (see H60) |

## 3. Calibration
| Prediction | Outcome |
|---|---|
| Closure verification will expose unverified “closed” items | ✅ 32/43 |
| Layering will not match intent | ✅ (not predicted this strongly) |
| Property tests would find a real defect | ❌ none found in unmutated code — good news, and mutants prove the machines can fail |
| Units “boundary-only” keeps performance | ✅ |
| 2 % perf tolerance | ❌ unrealistic on this host (85 % used) |

## 4. New facts and implications
1. **Technical decisions get answered, business decisions don’t.** You decided fee-source (file), PIE-only property tests, and thin-build orchestrator within a day; **D1, D2, D3, D5, D8, D9, D10 are unchanged for a third report** and funnel is still **20 · 0 · 0 · 0 · ₹0**. SD-022 stays binding: Batch 5 contains **no revenue machinery**.
2. **Store growth outpaces backup design.** H40’s set was built around 12 stores; since then `orchestrator.db`, pilot-ledger tables, `rules_registry`, run folders and the FF repo were added. Nothing *checks* that every authoritative store is backed up and integrity-checked `INF`. FF source backup is **unencrypted** `HIST`; D1 still deferred.
3. **Gate recovery is now unblocked in principle:** with units declared at boundaries, the gate failures can be classified as *unit-resolved / data gap / model structure / real mismatch* instead of guessed — but only if the top unit gaps are resolved (labour, materials scale, energy-flow price, finance anchor).
4. **Index measurement:** scale coverage is 3/9; space data exists as open, attribution-only UNOOSA counts (OWID, 1957–2025, ~88 % coverage, India included) `EXT` — but **count series from tiny baselines make ratio indices explode** (e.g., a few launches → tens), and counts conflate constellations with capability. Needs a low-base rule.
5. **Guardrail forking paths:** H53’s emissions variants disagree (per-capita +90.09 %, absolute +152.03 %, intensity −20.38 %); because the variants were seen *before* a primary was fixed, any choice is post-hoc. Pre-register with disclosure (SD-030) → **D12**.

## 5. Decision-ledger update
| ID | After review |
|---|---|
| SD-024 (closure verification) | **Implemented (H55); burn-down open (32)** → H61 |
| SD-025 (stateful invariants) | **Implemented (H56)**; FF money-plane leg = pre-live gate (rule R-PRELIVE) |
| SD-026 (stamps) | **Implemented (H57)**; completeness 60 % until human fills provenance file |
| SD-027 (units) | **Implemented (H58)**; gaps → H63 |
| SD-028 (orchestrator) | **Implemented (H59)**; unit disabled; coverage → H60 |
| SD-029 (PROJECT_RULES FF exception) | **Diff delivered; human decision pending** |
| SD-030 (pre-register guardrails) | → H64; **D12** |
| **SD-031 NEW** | Every authoritative store is backed up, integrity-checked and registered, enforced by a guard; PIE workspace snapshot until commits happen (H60) |
| **SD-032 NEW** | Burn down unverified closures by severity; meta-guard so enforcing artifacts cannot silently disappear (H61) |
| **SD-033 NEW** | Make the as-built architecture explicit, ratchet against new cycles, add a module-admission checklist (H62) |
| **SD-034 NEW** | Resolve top unit gaps by *sourced declarations* and re-evaluate gates without touching models (H63) |
| **SD-035 NEW** | Scale Index v1.2: pre-registered guardrails, low-base rule, space/science/industrial scale data (H64) |
| D6 | **RESOLVED** (apply diff B) · **D12 NEW** primary emissions guardrail variant |

## 6. Human actions (short list; each is minutes)
(1) Decide amendments **A/B/C** (apply, edit or reject). (2) Set the fee/template versions in `data/economy/provenance.json` (stamps go from 60 % to 100 % known). (3) **D1**: pick the off-machine target (also unlocks backup encryption). (4) **D12**: choose the primary emissions-guardrail variant (options in H64). (5) Optional: enable `pie-orchestrator.service` when you want unattended runs. (6) When ready for revenue: **D5/D10** defaults, 3 sink drafts, warm-contact list. (7) Send `state_brief.md` with the next report.

## 7. Information requests
`state_brief.md` · the list of the 32 unverified closures (ids + severity) · count of uncommitted PIE files and the oldest change date · whether `orchestrator.db` is in the backup manifest · CI wall-time (fast tier).
