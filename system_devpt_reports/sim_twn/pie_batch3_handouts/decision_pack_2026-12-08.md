# Decision Pack — unblocking the human-gated items

> **Strategist-authored (SD-023), 2026-12-08.** Readiness today: **2 MET / 5 NOT MET / 6 UNKNOWN**; `pilot_ready=false`. Each decision below is small. **Reply in one line per item** (e.g. “D5: accept default”, “D3: host = laptop, run 07:30 IST, cap ₹X”). Defaults are recommendations (`PRO`), not authorisations. I am not a lawyer/CA; legal/tax points are questions for professionals.

## Do these today (≈ 30 minutes total)
1. **Enable the backup timer** (the units already ship disabled). Backups are **95 h stale** and `kernel.db` has corrupted once. Backup ≠ revenue timer: enabling backup carries no outreach/money risk. *(HA9)*
2. **D1 — pick the off-machine option** (from H45’s memo). Default: **encrypted copy to a second physical location (external disk kept elsewhere) *plus* an encrypted cloud copy**, key stored offline and separately. Cost of waiting: one disk failure loses kernel history, ledger and 3 weeks of FireFlow work.
3. **Commit the FireFlow changes** (after H50 prepares them) — until then, back up the FireFlow directory manually (copy to the second location). *(HA10)*
4. **HA5 — open `/approvals` and read the 3 sink drafts** of the 20 prospects. Cost: ~15 min. Value: the only real signal about message quality so far.

## Decisions

| # | Decision | Why it matters now | Options | Default (`PRO`) | Cost of waiting |
|---|---|---|---|---|---|
| **D1** | Off-machine backup target + key custody | A5 `UNSATISFIED`; readiness item | (1) external disk offsite · (2) encrypted cloud bucket · (3) second machine · (1)+(2) | (1)+(2); key on paper in a separate place | data-loss exposure |
| **D2** | Sender domain/mailbox + counsel review of outreach policy | `live` outreach blocked; DPDP core duties apply from **13 May 2027**, consent-manager rule since 13 Nov 2026 | (a) sink-only + warm/inbound only · (b) warmed dedicated domain + counsel sign-off · (c) personal mailbox, human-sent only | **(a) now; start (b) in parallel**: engage a counsel/CA for 1 hour with `outreach_policy.md`’s open questions | blocks *cold* outreach only; **warm path unaffected** |
| **D3** | Runner host, schedule, daily LLM ₹ cap | timer stays disabled; digest needs a daily run | this machine · always-on host | run on the machine that is on each morning; 07:30 IST; cap = current `llm_cost` cap (drafting is template-based, ₹0 so far) | none until outreach is live |
| **D5** | ICP + 3 SKUs | “blocks pilot #1” per agent | (a) default below · (b) your own | **ICP:** engineering/export MSMEs in Kanpur–Unnao–Lucknow. **SKUs:** supplier discovery (100) · price collection (50) · catalogue/data cleaning | offers stay generic |
| **D6** | Approve/reject `sim_twn/integration/CONTRACT.md` | blocks governance→economy writes | approve · amend · reject | decide after you re-read it; paste it to me | none for revenue |
| **D8** | Freeze new research-engine *mechanisms* | focus; mechanisms don’t fix validity | approve freeze · continue | **approve** (data/units/gates work stays allowed) | drift into more theory |
| **D9** | What does “1000×” mean, over what horizon? | steers Level-C design; at observed pace it is 155 y (IND) / 317 y (WLD) on an `admissible=false` composite | (A) **scale-composite**, ≥ 100-year horizon, guardrails as admissibility · (B) pillar-specific targets (e.g., energy per capita, productive capacity) · (C) aspirational orientation + decade milestones derived from required CAGR | **(A)+(C)**: define 1000× on *scale* indicators only (see H53), horizon ≥ 100 y, with 10-year milestones | Level-C work lacks a target |
| **D10** | Hosting for pilot #1 | readiness item | (a) **none — manual-delivery pilot** · (b) local + tunnel · (c) small host | **(a)** for pilot #1 (email + attached CSV + manual invoice); revisit after it | none for pilot #1 |
| **D11** | Public-remote history | 9 DB blobs remain in public history; no live secrets found | (a) keep public, no rewrite · (b) rewrite + remap lineage · (c) new private repo, archive old | **(a) now**; revisit after reading H45’s classification table; **consider a private remote for new work** | each commit adds to public history |
| D4 / D7 | — | resolved | — | — | — |

## Readiness sign-offs (items the checklist marks NOT MET/UNKNOWN that only you can supply)
Write a one-paragraph answer for each; the digest will mark them MET when recorded.
1. **Sender identity** — name, role, business postal address used in the signature.
2. **Delivery capacity** — who executes the first deliverable (you / named helper), hours available this month.
3. **QC SLA** — accuracy promise for the first deliverable (e.g., sampled share verified; what you will redo for free).
4. **Refund/dispute rule** — one sentence the customer can rely on.
5. **Accepted-risk list** — review the list H47 produced (owner + date each).
6. **Payment path for pilot #1** — manual invoice by bank/UPI, escrow **off** (system default); ask your CA about GST/TDS treatment before invoicing.

## A 7-day path to a first real conversation (SD-018, `PRO`; no code needed)
Day 1: enable backups; answer D1/D5/D10; read the 3 drafts. Day 2: list **5–10 warm contacts** (people who know you and plausibly buy or can introduce — engineering/export MSMEs first). Day 3: after H52 lands (or in a notebook until then) write the one-sentence offer per contact (use the SKU wording). Day 4–5: send personally from your own mailbox, **one at a time**, opt-out honoured, record each. Day 6: book calls. Day 7: log outcomes — the first real funnel data. If counsel (D2) advises restraint on any channel, follow it.

## Why these defaults
Warm-first lowers legal exposure and raises response; manual delivery removes the hosting and escrow dependencies that no code can resolve this week; sink-only keeps the system’s own sending honest until a domain, counsel and warm-up exist.
