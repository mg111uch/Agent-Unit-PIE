# Batch 9 Review & Decision-Ledger Update

> **Date:** 2026-12-15 · **Input:** Batch 9 combined report (verbatim §10 blocks extracted by script — thank you; State Brief by reference only). Labels: `HIST` agent-reported · `INF` my inference · `DER` my arithmetic.

## 1. Verdict
**Continue — Batch 9 closed cleanly and settled four open questions with evidence.** Five PASS on full-tier evidence each (full not-slow **749 passed / 3 skipped**; slow tier **71 passed**; doc-parity **8 PASS / 8 VERIFY / 0 FAIL**, 347 anchors resolved; `UNK` mission labels **68 → 14**). The batch also produced the first piece of *moonshot-shaped* output: a traceable list of what the model's maths requires of the world.

## 2. What the batch proved
1. **The demotion concern was right — worse than predicted.** All six demoted test files **failed to collect** from their legacy location (`ModuleNotFoundError`): *complete rot*. Restored as `slow`, they pass; the first slow run also exposed two real breakages caused by an unrelated folder move. Policy TST-03 (“no test leaves CI permanently”) is now enforced; 34 legacy files carry retirement entries. `HIST`
2. **The per-capita growth error is a capital story.** H82's pre-registered decomposition (G5 sample): output per person grows **1.46 %/yr in the model vs 4.23 %/yr observed (India, as comparator)**; the −2.77-point gap is **54 % capital deepening**, TFP and labour are *not* dominant, catch-up refuted. But **no existing parameter can move it** (raising the capital reinvest rate ×1.5–3 changes G5 per-capita from 30.92 % to 31.03 %). The *other* sample (20 urban cases) shows the **opposite sign** (+13.3 points, again capital-led). So capital is mis-specified in a context-dependent way — an initial-condition or accumulation-rule problem. **Strike 2 was deliberately not spent** (recommendation WAIT). `HIST`
3. **The gate stamp is a distribution:** expected **3.2 passes, range 3–4**; G10 passes 4/20 seeds (noisy), G2 fails 20/20 (stable), nine gates are deterministic. The Batch 8 note that G10's flip was “unattributable” was **corrected**: at a fixed seed the flip was a deterministic mechanism effect plus a separate seed-spread effect. A seed-set pass-rate amendment is proposed; under it **the H79 verdict is unchanged (FAILURE)**. `HIST`
4. **Must-Be-True Ledger v0 exists** (12 rows: 8 derived, 1 unsourced, 3 not available; every row cites artefact + hash). Largest 1000× gap factors: **materials recycling 13.3×, circularity 13.2×, productivity 4.5×, materials intensity 3.6×, energy intensity 3.3×**. A re-extraction run found **0 of 512 samples reach both targets** under the current configuration — the older H14 necessary-conditions (recycling ≥ 0.998, σ ≥ 0.941) are **not reproduced** and are recorded as such. Technology/industry-graph ADR recorded as `PROPOSED`. `HIST`
5. **The self-map is now readable but still thin where it matters.** `cross_cutting` (guard-enforced) took 50 kernel-infrastructure capabilities off `UNK`; 14 `UNK` remain with reasons. **Yet 7 of 9 pillars still show no ACTIVE pillar-specific capability** — because the registry still lacks entries for the very things that measure or act on pillars (capability index, vault fetchers, gates, units layer, orchestrator). `HIST`/`INF`

## 3. Verification (strict)
| H | Reported | My read | Notes |
|---|---|---|---|
| H80 | PASS | **Accept — validates my challenge** | slow tier 119 s weekly; timer shipped **disabled** (you enable) |
| H81 | PASS | **Accept; one discrepancy** | **no `outreach_policy.*` file exists in the repository**, although the H42 report listed “outreach_policy.md/.json” as delivered and my earlier docs repeated it. Policy facts live in code constants; the brief was generated from those. **Retention period and data-subject-request (DSAR) handling are honestly absent** (counsel questions C1–C3). Where did the H42 documents go — or were they never created? |
| H82 | PASS | **Accept** | design-only; ext-tree hash identical before/after; one failed job fixed and rerun (disclosed) |
| H83 | PASS | **Accept** | FireFlow supplier-graph schema **not verified** (ADR says so); R-10/11/12 need extraction runs |
| H84 | PASS | **Accept** | 7 narrowed claims logged with original text; resolver fallback extended (disclosed); two earlier pins updated to the new label counts |

## 4. Calibration of my Batch 9 predictions
| Prediction | Outcome |
|---|---|
| Demoted tests would rot | ✅ 6/6 uncollectable |
| Diagnosis would point beyond K1/K3/K5 | ✅ capital deepening (K6 — not on the list) |
| Embeddings/other tools wouldn't change recall (Batch 8) | ✅ (consistent) |
| `outreach_policy` files exist (my H81 premise) | ❌ none in repo |
| The seed-set amendment would change the H79 verdict | ❌ unchanged — good for the protocol |
| `cross_cutting` would fix the 7-of-9 pillar gap | ❌ only the `UNK` share improved |

## 5. New facts and implications
1. **Another “delivered” claim doesn't match the repo** (H42 policy documents). Combined with OPS-04 (H71) and the drill's ledger audit (H66), this is the third *claim-vs-artefact* mismatch. A systematic **deliverable-existence audit** of every handout's listed deliverables is now justified → H85.
2. **Compliance mechanics are missing, not just undecided.** No defined retention period, no export/erase path across stores (only `erase_lead` for warm leads). Counsel will ask; DPDP core duties apply from **13 May 2027** (public sources; to be confirmed by counsel). Build *configurable* mechanics now → H86.
3. **Capital is the engine's weak joint.** Next grounded step is a *design-only* diagnosis of capital dynamics for both samples and a data decision for Delhi's capital stock proxy (not in the vault) → H87. A parameter-only fix is ruled out by oracle-style bounds.
4. **Ledger completion is cheap and credible:** three rows need existing analyses run; and the H14 non-reproduction needs an explanation (config drift attributable?) → H88.
5. **Revenue side is unchanged by design:** counsel brief, sender checklist, human-input form (v2), warm-contact importer and a live walk-through now exist; **8 steps remain, 5 human-only** (sender identity, capacity, QC promise, refund sentence, accepted risks) plus counsel and sender DNS/mailbox. Funnel still 0 sent / ₹0.

## 6. Decision-ledger update
SD-055…SD-059 **implemented**. **Pending your decisions:** (a) **protocol amendment** — seed-set pass-rate (proposed, not applied; recommend *approve*: it costs little and the H79 counterfactual shows it does not change honest verdicts); (b) **strike 2** — recommendation WAIT (agree?); (c) **ADR-H83** approval; (d) ratify `cross_cutting`; (e) digital_twins pillar mapping (3 capabilities, needs your judgement); (f) H84 conflict owners C1–C4; (g) the narrowed-claim review. **NEW:** SD-060 *deliverable-existence audit* (H85) · SD-061 *retention & DSAR mechanics* (H86) · SD-062 *capital-dynamics diagnosis III + Delhi capital-proxy memo* (H87) · SD-063 *ledger completion + H14 reconciliation* (H88) · SD-064 *self-map truth II* — register the capabilities that measure/act on pillars; fix conflicts C1–C4 (H89). Deferred: K1 age-schedule sourcing (G11 only; WAIT), twin AR1–AR4 (needs your approvals), hosting memos (needs decisions).

## 7. Plain-language delta
- **Safety:** the “demote tests” experiment is undone and the real reason is on record; every legacy test is either running weekly or formally retired.
- **Simulator:** we now know *where* per-person growth goes wrong (capital), that a quick tweak can't fix it, and that the pass/fail count itself wobbles; we did **not** spend the second try.
- **Moonshot:** for the first time there is a ranked list of what the maths *requires* — dominated by getting materials loops from ~1–33 % closed toward ~99 %.
- **Money side:** the paperwork to start talking to a lawyer and set up a sender is ready; it is your time that is needed.
- **Gaps we found:** retention/erasure rules don't exist yet; a few earlier “delivered” documents can't be found.

## 8. What I need from you
Decide (a)–(g) above · HA26 form · counsel session · sender set-up · D1 · enable the two timers (backup, slow-tier) · FireFlow commit plan · tell me where the H42 policy documents are (if you know) · attach `state_brief.md`.
