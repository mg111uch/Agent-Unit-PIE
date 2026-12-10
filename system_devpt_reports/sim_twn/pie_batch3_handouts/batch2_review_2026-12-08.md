# Batch 2 Review & Decision-Ledger Update

> **Date:** 2026-12-08 · **Input:** `H45_H49_batch2_completion_report.md` (condensed; verbatim §10 blocks and `state_brief.md` **not** supplied) · Labels: `HIST` agent-reported · `INF` my inference · `DER` my arithmetic from reported numbers.

## 1. Verdict
**Continue; shift emphasis.** Batch 2 was well executed and the new report format worked (tri-state criteria, honest partials, no history rewrite, ₹0 LLM spend, 65 new PIE tests, FireFlow jest **26 suites / 84 tests green** on a user-space Node). The instruments now exist: a generated State Brief, a deployment gate, an executable pilot rehearsal, a computed readiness checklist, a 7-pillar index. **The system is code-ready for a scratch pilot; it is not ready for a real one, and the gap is now almost entirely human decisions and policy** (readiness: **2 MET / 5 NOT MET / 6 UNKNOWN**, `pilot_ready=false`; funnel still **20 prospects · 0 approvals · 0 sends · ₹0**). Therefore Batch 3 (a) adds **only one** revenue-side build — the one that lets a *human-led* pilot be recorded at all (H52); (b) closes residual engineering risks that Batch 2 exposed (uncommitted FireFlow repo, red CI, stale backups); (c) corrects a methodology flaw in the index before it steers anything; and (d) I hand you a **decision pack** (separate file) so the blocking decisions cost minutes, not days.

## 2. Verification (strict: only MET counts)
| H | Reported | Strict read | Notes |
|---|---|---|---|
| H45 | 7/10 (F1, F7, F10 partial) | **7/10 consistent** | Remote stays **public by human decision**; index-only untracking of 9 DB blobs; secret scans clean (“0/1,273 tree · 0/823,928 history · 0/9 blobs” — units unclear, ask). **Exposure *classification* (F4) — operator personal data / third-party business data in those 9 blobs, still in public history — is not in the report.** Credential-free ≠ data-free |
| H46 | PASS 10/10 | **Accept** | Strongest result of the two batches: single generated source of facts, `unknown` with reasons, drill now runs doctor + ledger audit. Two honest unknowns remain (revenue preflight, stale-doc scanner) |
| H47 | 6/10 MET, 4 PARTIAL | **6/10 consistent** | Next 15.3.3 → **15.5.29** (≥ advisory-patched line), build 26 routes. `npm audit` “backend 50, frontend 50” has **no severity split** → not actionable. Seven jest suites were racing on **schema readiness** (“not product logic”) — see §4.4 |
| H48 | 9/10 (I10 partial) | **Accept** | Rehearsal 16 steps × 2 variants, replay **0** duplicates, **9/9** negatives, 0.35 s. Caveat: platform variant used an **in-process** HTTP client; real PIE+FireFlow loopback proved only `/api/health` → **boundary unknown** (§4.5) |
| H49 | 9/10 (J9 partial) | **Accept** | Coverage 33.3 → **77.8 %**; guardrails **both breach** → `admissible=false` (reported, not hidden); window changed to 2000→2020; a world-aggregate cache defect fixed |

**Batch 2 exit gates:** Y1 containment ✅ (index-only; no rewrite) with open classification · Y2 brief/CI/freeze ✅ **but CI is red on OPS-06** · Y3 suites runnable ✅, Next patched ✅, frontend tests ❌ (0 by design; Playwright browsers absent) · Y4 rehearsal ✅ (platform boundary caveat) · Y5 coverage 7/9 ✅, licences ✅.

## 3. Calibration of my Batch 2 predictions
| Prediction | Outcome |
|---|---|
| Node installable in user space | ✅ (v26 LTS) |
| Rehearsal runtime < 10 min | ✅ 0.35 s (budget was loose) |
| Public-remote blobs may hold live secrets | ❌ none found — risk narrower than feared; data exposure still unclassified |
| CCI coverage ≥ 6/9 | ✅ 7/9 — but I **did not predict both guardrails would breach** |
| Portal is PIE-side (corrected in Batch 1) | ✅ hardened (TTL, revocation, headers, limits) |
| Readiness would remain code-limited | ❌ **human-limited** — report: “binding constraint is human decisions and policy, not code” (I agree) |

## 4. New facts and implications
1. **Backups are stale: 95.3 h** (threshold 26 h), off-machine `UNSATISFIED`, while `kernel.db` has already corrupted once. The backup timer ships **disabled**; nothing schedules backups `INF`. → decision-pack item and **H51**.
2. **FireFlow edits from H41, H42, H47, H48 are uncommitted in an external repo** (`…/reddit-clone`) `HIST`. Weeks of security/money/outreach work sit in a working tree with no review history; whether that repo has a remote, what it tracks (it historically holds `.pie_operator`, `.sender_identity`, a SQLite ledger), and whether it is covered by backups are `UNK`. → **H50**.
3. **Local CI is red solely on OPS-06** (absolute personal paths in two test files). A permanently red CI trains everyone to ignore it → fix (H51), don’t document-around.
4. **Schema-readiness race.** If tests raced on schema readiness, a production process could serve requests before migrations finish `INF`. → recon + readiness gate in H51.
5. **Rehearsal boundary.** The report does not show whether FireFlow’s ledger/outbox/poller participated in the rehearsal or only PIE-side stores did. Component-level loop proof (INT-01) exists; **end-to-end fidelity is unverified** → H54.
6. **Index reality (corrected `DER`):** with the new window/coverage IND composite **2.439 ⇒ 4.56 %/yr** (was 2.75 %/yr in my Batch 1 review); WLD **1.546 ⇒ 2.20 %/yr**. **I retract the earlier WLD figures (1.692 / 1.61 %/yr): they used a world-aggregate cache defect H49 fixed.** The 1.7× change in the “observed pace” from window/coverage alone shows the estimate is fragile.

| Horizon | 1000× needs | × IND pace (4.56 %) | × WLD pace (2.20 %) |
|---|---|---|---|
| 25 y | 31.8 %/yr | 7.0× | 14.5× |
| 50 y | 14.8 %/yr | 3.2× | 6.7× |
| 100 y | 7.15 %/yr | 1.6× | 3.3× |
| 200 y | 3.51 %/yr | 0.8× | 1.6× |
At the observed pace: IND 100× ≈ 103 y, 1000× ≈ 155 y; WLD ≈ 211 / 317 y. `DER`, not a forecast, **composite is `admissible=false`**.
7. **Methodology concern (`INF`, to be confirmed in H53 recon):** the index is a *ratio-to-baseline geometric composite*; the report says **infrastructure dominates the level**. Infrastructure/access indicators (electricity access, internet use) are **bounded shares**: a rise from 5 % to 60 % is ×12, yet the ceiling (100 %) is ×20 — such an indicator can inflate early diffusion and **cannot carry a multiplicative target**. Also: per-capita emissions will breach for almost any developing economy; Gini data is sparse. The aggregation needs indicator **classes** (scale vs access vs quality) before more indicators are added.
8. **Public history:** the 9 DB blobs remain in public history; recorded as human-accepted residual risk with a mapped (96 docs / 210 refs) future option. Every *new* commit is also public → the containment guard matters.

## 5. Decision-ledger update
| ID | After review |
|---|---|
| SD-013 (contain remote) | **Implemented non-destructively; human kept remote public (option a); classification open** |
| SD-014 (report v2) | **Confirmed** — adopt v3 (§ master) |
| SD-015 (state brief) | **Implemented (H46 PASS)** → make it the primary input; attach `state_brief.md` to future reports |
| SD-016 (deployment gate) | Implemented partially (frontend tests, monitoring, TLS/hosting open) |
| SD-017 (D9) | Open; table corrected (§4.6); methodology fix first (SD-021) |
| SD-018 (warm, human-led pilot) | **Strengthened** by H48’s manual variant; gap: no way to *record* manual events → H52 |
| SD-007 / D8 | pending |
| **SD-019 NEW** | Contain + baseline the FireFlow repo (H50) |
| **SD-020 NEW** | CI green + operational hygiene incl. scheduled backups (H51) |
| **SD-021 NEW** | Correct index methodology **before** adding indicators (H53); hold H49-type ingestion until then |
| **SD-022 NEW** | **No new revenue machinery until D2/D3/D5/D10 are answered or a pilot signal arrives**; build only what records or de-risks a human-led pilot (H52, H54) |
| **SD-023 NEW** | Strategist authors decision briefs (decision pack) instead of spending coding-agent capacity |
| D11 NEW | Public-remote history option: currently **(a) keep public, no rewrite**; revisit if classification shows third-party data |

## 6. Re-scored candidates (weights unchanged; `PRO`)
| Rank | Candidate | Score | Disposition |
|---|---|---|---|
| 1 | V3 Human-led pilot ledger | 7.36 | **H52** |
| 2 | V4 CCI v1.1 methodology correction | 6.72 | **H53** (parallel) |
| 3 | V1 FireFlow repo containment + commit baseline | 6.57 | **H50 — first** (urgency) |
| 4 | V2 CI-green + operational hygiene | 6.53 | **H51** |
| 5 | V6 Cross-process rehearsal boundary audit | 6.41 | **H54** (recon-first, conditional upgrade) |
| 6 | V7 Offer productization | 6.14 | Batch 4 (blocked on D5; lowered urgency) |
| 7–11 | twin evidence gaps 5.91 · capability-graph alignment 5.88 · research gate recovery 5.56 · CCI data (space/resilience/materials) 5.32 · governance→economy 5.18 | | Batch 4+ |
**Why V6 over V9 (tie-adjacent):** the score says V6; the capability-graph pack waits one batch. **Order of execution:** H50 → H51 → H52 → H54; H53 parallel.

## 7. What would change this plan
A real reply from a warm lead → promote H52 first and offer productization. Classification showing third-party personal data in public history → escalate D11 (history option b/c, separate approval). A failed backup restore or a second corruption → drop everything for durability. Confirmation that the rehearsal already used FireFlow’s ledger/outbox → shrink H54 to a report.

## 8. Information I still need (paste next time)
`generated_reports/state_brief.md` (now the primary evidence) · H45 §10 exposure **classification table** and rotation table · H47 audit severity table · H48 `G1 Readiness` output + the step list showing which components were in-process · H49 horizon table + pillar-contribution table · `PROJECT_RULES.md` · `sim_twn/integration/CONTRACT.md` (D6).
