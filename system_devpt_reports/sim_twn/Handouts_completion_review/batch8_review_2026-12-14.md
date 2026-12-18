# Batch 8 Review & Decision-Ledger Update

> **Date:** 2026-12-14 · **Input:** Batch 8 combined report (State Brief by reference only — please attach next time). Labels: `HIST` agent-reported · `INF` my inference · `DER` my arithmetic.

## 1. Verdict
**Continue — Batch 8 is the cleanest batch yet, and it contains the project's first honest model failure.** Five PASS, each closed on its *own* full-tier evidence (the Batch 7 “x-10 formality” is retired); tests **743 → 772** before a trim; local CI green; FireFlow advisories **100 → 49** (all registered, none unaccounted); approvals and pilot decisions are now **hash-chained live** and OPS-04 is genuinely VERIFIED; doc-parity moved off zero. The mechanism result matters most: **K3 was tried once under the hashed pre-registration and rejected by its own falsifier**, with the ablation reproducing the baseline bit-for-bit. That is exactly how the protocol is supposed to feel.

## 2. What the batch proved
1. **My Batch 7 challenge was right.** The oracle test showed that feeding *observed* population into the model **worsened** G5 per-capita error (30.9 % → 33.1 %): K1 (vital-rate schedules) cannot fix G5. The error is in **per-capita output growth**, not population. `HIST`
2. **K3 helped what it targeted and hurt what it shouldn't:** G8 passed (speed β 0.005123, inside the CI) but G5 per-capita rose 30.92 % → **31.98 %**, past the pre-registered 31.4 % limit → FAILURE, no retuning, **strike 1 of 2**. The mechanism-on run showed 5/11 gates; it is correctly *not* what is on disk (baseline 3/11). `HIST`
3. **The gate stamp itself is noisy.** G10 flipped between otherwise identical runs (“shock-draw noise, unattributable”). A scalar like “3/11” is therefore ±1 until gates are evaluated over a fixed seed set and reported as pass-rates. `HIST`/`INF`
4. **The doc-parity gate had a bug.** Anchored references were double-counted; after the fix parity is **2 PASS / 14 VERIFY / 0 FAIL** (the previous “0/16” was partly an artefact). `HIST`
5. **Embeddings did not change recall.** With the real model supplied, contradiction **FN stays 4/7, FP 0/3**. The gate blocks only on *negated* shared content by design, so semantic scoring cannot rescue contradictions without negation words. Recall is a **rule-design** question, not a tooling one. `HIST`/`INF`
6. **Revenue-side readiness is now purely human-gated.** Three offer packs (supplier ₹3,500–5,000; price ₹1,750–2,500; catalogue ₹2,389–3,333; QC SLA 90 %, redo-once, 50/100 % refund ladder) and eight pilot-kit documents exist, all `PROPOSED`. Funnel: still **0 sent, ₹0**. `HIST`

## 3. Verification (strict)
| H | Reported | My read | Notes |
|---|---|---|---|
| H75 | PASS | **Accept** | readiness flips only from a filled `human_inputs.json` (tested). Pricing is a proposal until you edit it |
| H76 | PASS | **Accept; one query** | 29/30 fix-now applied; 49 accepted (backend 26 / frontend 23, expiry **2027-01-14**). Severity mix of the remaining 49 is **not reported** — *how many critical/high are still reachable?* External lockfile commits are a **human-run plan** |
| H77 | PASS | **Accept; one query** | live migration approved after dry-run; MANUAL rules 7→3; PR-03's guard has a precondition “SD-029 amendment” — I understood amendment A (FireFlow exception) as **applied in Batch 5**; please confirm whether the text is actually in `PROJECT_RULES.md` |
| H78 | PASS | **Accept; caveat** | registry **77 capabilities, 68 UNK (88 %)** — the self-map did not improve in share (8 honest additions, all UNK). Twin tier correction (Kanpur power → REPORTED/0.4) lives in the **overlay only**; the frozen layer still shows the legacy 0.8 for direct callers |
| H79 | PASS (process), mechanism FAILURE | **Accept** | hashed pre-registration before code; train-fold-only fitting (leakage-tested); evaluated once; rolled back |

**Unrequested but sensible:** same-day addenda (graph chronology metadata restored for 134 nodes, a torch hot-reload bug, a contradiction-gate chronology exemption), and a second agent session working in parallel on H77–H79 Steps A–C with the main session auditing artefacts. Parallel work is fine *when audited*; keep doing that.

## 4. One decision I want you to reconsider: the test demotion
Following the agent's analysis you approved “demote recommended”. Result: full run **170 s → 54.8 s**, but **six files (≈ 41 tests, 171 s) moved to `legacy_project_docs/tests/`**, which pytest no longer collects, and 11 other tests were `slow`-marked **with no scheduled run**. Among the moved files are tests of *live* engine code (`h28` demography/cohorts, `h31` core_v2, `h32` extensions, `h26` calibration). Their own caveat says demoted tests “will rot”.

My concern is timing: **mechanism work (D8′) has just resumed and will edit the engine's extension area** — the moment regression protection matters most. A test that never runs is a vacuous safeguard, the exact class we spent Batches 6–7 removing. Saving ≈ 2 minutes per handout does not justify it. **Recommendation:** restore them as `slow`-marked tests run on a cadence (weekly via the orchestrator, red if stale), keep the “demoted-but-live” detector, and require a registry entry for any permanent retirement → **H80**. This is your call; the handout asks for your approval.

## 5. Calibration of my Batch 8 predictions
| Prediction | Outcome |
|---|---|
| K1's G5 effect is over-optimistic | ✅ oracle made it worse |
| Pick the mechanism by an upper-bound test | ✅ eliminated K1, kept K3 |
| K3's attack on the growth path would help G5 | ❌ G8 improved, G5 worsened |
| Parity at 0 because docs are stale | ~ partly a gate bug |
| Embeddings would improve contradiction recall | ❌ unchanged |

## 6. Decision-ledger update
SD-050 (offers) **implemented, awaiting your wording/price review** · SD-051 (audit chain/MANUAL rules) **implemented** · SD-052 (FF dependencies) **implemented** (commit plan human-run) · SD-053 (docs/twin audit) **implemented** · SD-054 (first mechanism) **FAILURE recorded — strike 1/2** (D8′ stop rule: one more failed mechanism pauses all mechanism work). **NEW:** SD-055 *Regression-coverage policy* (H80) · SD-056 *D2 readiness packet* — make counsel and sender set-up actionable (H81) · SD-057 *Diagnosis II + stamp stability* — explain per-capita growth-path error from PWT growth accounting and report gates as seed-set pass-rates **before** spending strike 2 (H82) · SD-058 *Must-Be-True ledger v0 + technology/industry graph ADR* — the first concrete moonshot artifact (H83) · SD-059 *Self-map labelling with a `cross-cutting` value + README anchoring* (H84). Held: K1 redesign (needs WPP age schedules, Batch 10), K5 (small payoff, strike-aware).

## 7. Plain-language delta (since the last summary)
- **Money side:** offer sheets and a pilot kit now exist; **nothing can go out until you supply the sender identity, capacity/QC/refund answers, and counsel's opinion.** Everything else is ready.
- **Research side:** we tried one improvement to the simulator and it failed a test we set in advance — which is useful. Now we're checking *why per-person growth is wrong* before using our last allowed try.
- **Safety side:** approvals and pilot decisions are tamper-evident; FireFlow security items are mostly fixed; docs regenerate themselves.
- **Honest gaps:** the system's self-map is still ~88 % “unknown”; the simulator passes 3 of 11 realism checks (and that number wobbles by one); no customer contact has happened.

## 8. What I need from you
HA26 (`human_inputs.json`) · review H75 wording/prices · D1 · D2 counsel · approve or decline H80 (test policy) · run the FireFlow commit plan · confirm amendment A is in `PROJECT_RULES.md` · say whether you want K1 data (WPP age schedules) in Batch 10 · AR1–AR4 source approvals · attach `state_brief.md` and the severity mix of the 49 accepted advisories.
