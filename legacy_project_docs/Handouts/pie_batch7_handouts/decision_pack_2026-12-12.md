# Decision Pack v2 — 18 open decisions, grouped for a 15-minute session

> Strategist-authored, 2026-12-12. Defaults are recommendations (`PRO`), not authorisations; nothing happens until you say so. Legal/tax/finance points are questions for professionals. **How to answer:** reply with the item numbers and “yes / no / change: …”, e.g. “1 yes, 2 yes, 3 no, 7 defer”.

## A. Safe to accept (low risk, reversible, evidence in hand) — recommended: all YES
| # | Decision | Evidence | If yes, then | Reversible? |
|---|---|---|---|---|
| 1 | **Quarantine the 72 test-generated approvals** (move to `quarantine_approvals`; never delete) | H65: 72/72 test_f03 rows; none genuine; dry-run script classifies exactly 72 | funnel/approvals page stop showing test junk; `--execute` after you spot-check the id list | **Yes** (move back) |
| 2 | **D14:** create `unit:pie_operator` and back-fill the **20 genuine prospects** | CONTRACT requires an owning Unit; units table is empty; approvals no longer need back-fill after #1 | unit tags complete for real rows; ratchet baseline shrinks | Yes (additive column values) |
| 3 | **Ratify SD-037…SD-041 as IMPLEMENTED** in the decision ledger | H65–H69 PASS with checks | ledger matches reality | Yes |
| 4 | **Ratify the FireFlow default path** (`paths.py` sibling default `…/reddit-clone`, env override stays) | H66 deviation awaiting ratification | no more silent skips | Yes |
| 5 | **D11 format:** record “(a) keep remote public, no rewrite” as the *approved* option | ledger shows “PROPOSED (a)” — format unclear | clears an open item | Yes |
| 6 | **Dormant capabilities — DEPRECATE 2:** `core.package_init`, `schemas.hypothesis_schema` (stub-sized, no consumers, no test refs) | H69 pack | registry entries marked DEPRECATED via audited mechanism | Yes (re-add entry) |
| 7 | **Dormant — ACTIVATE 2:** `ontology.event_types`, `utils.paths` → **defer** until a consumer is named (activation is wiring work, not a switch) | H69 pack: implemented/tests exist, consumers none | nothing changes now | — |
| 8 | **Enable the backup timer** (backups are currently run manually; per-set freshness will turn red after 26 h) | H66: real backup ok, drill ok | backups + drill unattended | Yes (disable) |
| 9 | **Fill `data/economy/provenance.json`** with *identifiers* (not numbers): e.g. `fee_policy_version: "ff-fee-2026-12-12"`, `offer_template_version: "tmpl-2026-12-12"` | stamps are 60 % known; labels only need to be stable and changed when the policy/template changes | stamps → 100 % known | Yes |
| 10 | **Provide the embedding model once** (offline cache) | embeddings still `degraded→jaccard`; contradiction false-negatives 4/7 | contradiction gate gets semantic scoring | Yes |

## B. Needs your judgement (each has a default)
| # | Decision | Why it matters now | Options | Default (`PRO`) |
|---|---|---|---|---|
| 11 | **D8′ — gate-targeted mechanism work** | **5 structure + 2 mismatch gates are real**; data work is nearly exhausted; the blanket freeze now blocks all Level-B progress | (a) keep freeze · (b) approve the *protocol* (one mechanism per handout, pre-registered hypothesis, held-out unchanged, thresholds unchanged, claims stay MECHANISTIC_SCENARIO) but require your approval per mechanism · (c) open-ended | **(b)** — Batch 7's diagnosis (H73) supplies the first candidate cards |
| 12 | **D1 — off-machine backup target + key custody** | the only red in `healthcheck` | external disk elsewhere · encrypted cloud · second machine · (1)+(2) | external disk kept elsewhere **plus** encrypted cloud copy; key on paper, stored separately |
| 13 | **D9 — what “1000×” means** | observed pace: IND 5.16 %/yr ⇒ ≈137 y, WLD 2.20 % ⇒ ≈317 y; 50-y 1000× needs 14.82 %/yr; index covers 3/9 pillars | (A) scale-composite ≥ 100 y with guardrails · (B) pillar-specific targets · (C) orientation + decade milestones | **(C)** (memo's PRO), with a 10-year milestone ≈ ×1.65 at 5.16 %/yr as an observable checkpoint |
| 14 | **D2 — outreach sender/domain + counsel review** | live outreach blocked; DPDP core duties from **13 May 2027** | sink-only + warm/inbound · warmed domain + counsel · personal mailbox human-sent | sink-only now; book a 1-hour counsel/CA session using `outreach_policy.md` |
| 15 | **D3 — runner host / schedule / ₹ cap** | timer disabled; drafting is template-based (₹0 spent) | this machine · always-on host | this machine, 07:30 IST, current cap |
| 16 | **D5 / D10 — ICP + 3 SKUs; pilot #1 hosting** | revenue path; Batch 7 fixes the *data* blocker (seed provenance) but not these | defaults in the earlier pack | accept defaults: Kanpur–Unnao–Lucknow engineering/export MSMEs; supplier discovery · price collection · catalogue cleaning; **manual-delivery pilot, no hosting** |
| 17 | **FireFlow dependency fixes** (30 “fix-now”; 6 critical advisories; FF not deployed) | must precede any hosting; not urgent today | approve for Batch 8 · defer | approve for Batch 8 (tests are runnable: jest 87 + bun 42) |
| 18 | **Execute the 7-group commit plan** (354+ files since 12-04; workspace snapshots exist) | uncommitted work = loss/review risk | you run it · agent via sanctioned path · defer | you run it after Batch 7 closes; snapshots cover the gap meanwhile |

## C. One thing only you can supply (no default)
The **warm-contact list** (5–10 people who know you and plausibly buy or can introduce) and the **human inputs** H70 will list in a template (sender identity, capacity, QC promise, refund sentence, payment path). These are minutes of typing, and they are what stands between a 3-met/5-not-met/6-unknown readiness and a first real conversation.
