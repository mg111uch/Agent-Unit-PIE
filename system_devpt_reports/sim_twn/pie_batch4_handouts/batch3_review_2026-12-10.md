# Batch 3 Review & Decision-Ledger Update

> **Date:** 2026-12-10 · **Input:** Batch 3 completion report + `PROJECT_RULES.md` + `integration/CONTRACT.md` (the two files I asked for — thank you). Not supplied again: `state_brief.md`, H45 classification/rotation tables, H47 audit severity table, H48 readiness output, H49 horizon table. Labels: `HIST` agent-reported · `DOC` supplied doc · `INF` my inference · `DER` my arithmetic.

## 1. Verdict
**Continue — this is the best batch so far.** Five PASS, 56 new tests, full suite **411 passed**, local CI **12/12**, FireFlow jest **27 suites / 87 tests**, no deployment, no contact, no money movement, ₹0 LLM spend. Two results matter beyond the numbers:
1. **H54 found a real defect behind a “closed” item** — events the poller ignored were never acknowledged, so the FireFlow outbox could starve forever — *and* showed the Batch 2 rehearsal crossed **0 of 32** process boundaries (15 stubs). My Batch 2 concern was justified, and the earlier “INT-01 closed” and “rehearsal passed” claims were stronger than the evidence. **Lesson for the whole programme: “closed” must mean “an executable check exists and passes.”** This drives Batch 4.
2. **H53 confirmed the index flaw**: v1’s 77.8 % coverage was inflated by bounded access/quality shares; under a target-bearing definition only **3 of 9** pillars are measurable (infrastructure’s 39.1 % log-contribution is real but not multiplicative). The honest statement today is: **a civilization-wide 1000× is not measurable; a 3-pillar scale index is.**

## 2. Verification (strict: only MET counts)
| H | Reported | My read | Notes |
|---|---|---|---|
| H50 | PASS K1–K10 | **Accept** | 136 dirty paths → **9 commits** on the *private* FF repo; 7 sensitive paths untracked (history of the private repo still contains them); 0 live credentials; FF source backup 336 files restored OK. **Backup is unencrypted** (no key) — H40 required encryption; this is the D1 dependency |
| H51 | PASS L1–L10 | **Accept; one arithmetic query** | CI 11/11→12/12; “100/100 triaged: 30 fix-now, 68 accepted” = 98 — where are the other 2? **30 fixes await *your* approval.** FF CI never run in any environment (external repo; GitHub variable not set) |
| H52 | PASS M1–M10 | **Accept** | record-only ledger; funnel splits system vs manual |
| H53 | PASS N1–N10 | **Accept with a design query** | v0 WLD marked **retracted**. “Two effective breaches → `admissible=false`”: emissions per-capita (+90.09 %) and absolute (+152.03 %) breach while **intensity passes (−20.38 %)**. If the two breaching variants are counted as *two* breaches, one concern is double-counted; and choosing which variant is “primary” **after** seeing results is a forking-paths risk. Needs a pre-declared primary variant per concern (see §5, SD-030) |
| H54 | PASS O1–O10 | **Accept — strongest** | 26/26 real-loopback checks in 2.2 s with scoped agent keys; replay adds 0 rows; restart applies once; kill switch holds. Cross-process run is **on-demand, not in fast CI** → regressions of that chain are not caught by default |

## 3. Calibration of my Batch 3 predictions
| Prediction | Outcome |
|---|---|
| Rehearsal fidelity may be far below what readiness implied | ✅ **0/32** cross-process |
| Index methodology flaw (bounded shares) | ✅ confirmed numerically |
| FireFlow repo might hold sensitive tracked paths | ✅ 7 untracked (no live secrets) |
| FF edits are compatible with project rules | ❌ **PROJECT_RULES says FF is “never modified by these handouts”** while H41/H42/H43/H47/H48/H50/H51 modified it (with your approval). Reports say “no conflicts” → the rule needs an explicit exception (SD-029) |
| D6 (contract approval) open | ❌ **CONTRACT.md is approved (2026-11-14: §1, §3, §4)** → D6 is **RESOLVED**; the decision registry is stale |

## 4. New facts and implications
1. **CONTRACT stamp gaps (`DOC`):** `model_version` and `data_manifest_version` are **absent from `economy/fiscal_runs`**; `fee_policy_version` **defaults to `_UNKNOWN`**; runtime enforcement of forbidden flows is static-test-only (“arrives with the bridge”); only two vault↔FF ids are mapped (`delhi_ua`, `kanpur_ua`). My earlier INT-06 “closed” is therefore **partially unverified** → H57.
2. **Hardware/offline constraint (`DOC`):** the research tool targets a **4-core i3, offline after download**. The programme’s moonshot is concrete: *what must be true for a city to reach ~1000× GDP in 50 years (100× lower bar)* — **14.82 %/yr** (100× = 9.65 %/yr). H53’s scale pace: IND **5.16 %/yr** (4.50–5.55) → 1000× ≈ **137 y** (128–157), 100× ≈ **92 y**; WLD **2.19 %/yr** → ≈ **319 y**. `DER`, not a forecast; 3 of 9 pillars.
3. **Human-gated items did not move:** D1, D2, D3, D5, D8, D9, D10 unchanged since 12-05; funnel **20 · 0 · 0 · 0 · ₹0**; 30 dependency fixes, credential rotations, backup key, timers and remote-CI variables are all waiting on you. Each batch adds ~60 tests and **0 funnel movement**. See §6.
4. **Rules fragmentation `INF`:** rules live in PROJECT_RULES, CONTRACT, HANDOVER, AGENTS, economy/FF conventions, my standing rules — enforced unevenly (some by tests, some by guards, many by convention). H54 shows what “convention-only” risks.

## 5. Decision-ledger update
| ID | After review |
|---|---|
| SD-019/020/021 | **Implemented (H50/H51/H53 PASS)** |
| SD-022 (no new revenue machinery until D2/D3/D5/D10) | **Reaffirmed** — and now binding on Batch 4 |
| SD-023 (decision briefs) | Delivered; **unanswered** |
| SD-018 / D10 | still the recommended path; ledger recorder exists |
| D6 | **RESOLVED** (contract approved 2026-11-14) |
| **SD-024 NEW** | Closure verification: every closed S1/S2 item needs an executable check (H55) |
| **SD-025 NEW** | Stateful/property-based invariant tests for money, state machines, outbox, claim ladder before any live mode (H56) |
| **SD-026 NEW** | Complete provenance stamps at the economy boundary (H57) |
| **SD-027 NEW** | Units & dimensional consistency at model boundaries only — no units in hot loops (H58) |
| **SD-028 NEW** | Durable experiment orchestrator for long CPU runs on the i3 (H59) |
| **SD-029 NEW** | Amend PROJECT_RULES with an explicit FireFlow exception for economy/FF-track handouts (human edits or approves wording) |
| **SD-030 NEW** | Pre-declare one primary variant per guardrail concern before computing admissibility (Batch 5 index work) |

## 6. A direct word on the human-gated items
Nothing here is a criticism: the owner decides what matters. But the evidence is plain — engineering is now ahead of every decision that would let revenue or a pilot start. **Three answers unlock most of it, ≈ 10 minutes:** accept the **D5** default, accept the **D10** default (manual-delivery pilot), and enable the **backup timer** (+ pick a D1 option). If revenue is *not* a priority this quarter, say so; I will mark SD-018/D10 “deferred”, stop counting the pilot gate against progress, and plan engineering purely toward the moonshot.

## 7. Information requests (shorter list)
`generated_reports/state_brief.md` (please attach every time) · the H53 pillar-contribution table + guardrail definitions + admissibility rule text · the 2 untriaged advisories (H51) · whether CI timing is a problem yet (seconds for the fast tier).
