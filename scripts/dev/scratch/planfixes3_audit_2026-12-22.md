# PlanFixes3.md audit (stock_analyser) — 2026-12-22

Scope: audit `system_devpt_reports/stock_analyser/PlanFixes3.md` (69 lines, external-review
memo dated 2026-10-04) against code/tests/data/memos. No files deleted or renamed.

## Inputs (sha256 receipts)

| File | sha256 |
|---|---|
| `system_devpt_reports/stock_analyser/PlanFixes3.md` | `f0467772e1c1b2e1e01845a4e419ac8202a5b8551465edcb55ca99d95d2a9d21` |
| `system_devpt_reports/stock_analyser/closure_memo.md` | `7f0e07709019055f7447f6d3a35524e84e728e8105a1593e18a474cc14b9ae76` |
| `codebase/modules/stock_analyser/research/events.py` | `7d3e3afb49aae25b9d13d7381babc0a6effa70d632830c29d366a77b029d5490` |
| `codebase/modules/stock_analyser/research/event_prep.py` | `6a26b1c086244dcc5c829c526cc52fac4623c1173f4b731e79d52acc52bcc33d` |
| `scripts/dev/fetch_daily_deals.py` | `3e14c286cd2300747c55d3c6536777f53bb04ac57cc642bd8947acc3c2860e9a` |
| `codebase/modules/stock_analyser/tests/test_new_modules2.py` | `975b9cedcc3379c4df8d5a8f84fbccfdc2a409dc668e4e782f8d44e653fe1f35` |

## Affected test (verbatim)

Command:
`conda run -n myenv python -m pytest -q -o addopts= codebase/modules/stock_analyser/tests/test_new_modules2.py -k event_prep`

Result:
```
.                                                                        [100%]
1 passed, 10 deselected in 0.43s
```

## Per-item verdict table

Legend: VERIFIED = concrete artifact found; PARTIAL = some pieces; UNIMPLEMENTED = no
artifact; UNVERIFIED = claimed but not checkable here.

| # | PlanFixes3 item | Verdict | Evidence |
|---|---|---|---|
| 1 | Close the long-book search (L5–10) | VERIFIED | `closure_memo.md:3-11` (phase CLOSED, <5%); `status.md:10` Round-4 verdict |
| 2 | Futures lever ruled out (L14–18) | VERIFIED (memo only) | `closure_memo.md:21,31` (12bps recheck −3/−16 gross, −15/−28 net); `council_packet_2mo_strategy.md:46`. No retained code in module (grep futures/cost_bps=12 = 0 hits) |
| 3 | Insider test: ≥300 events, ≥150bps @h40, t≥3, monthly-cluster, 70% years, ex-top5/ex-Mar–Jun2020 (L21–31) | PARTIAL / UNIMPLEMENTED | Pass rule copied to `closure_memo.md:36,43-44`. No insider source, code, data or prereg file exists (grep insider in module = docstrings only; `kernel/ontology/event_types.py:194` is an unrelated event type). The `~10 events/month` and monthly-clustering requirement are only in PlanFixes3 |
| 4 | Forward point-in-time snapshots (L33) | PARTIAL (code yes, running no) | `scripts/dev/fetch_daily_deals.py` archives raw CSV + ledger + `--preregister`. But `data/raw_nse_events/` absent and `research/bulk_trial_prereg.json` absent (NO_PREREG), so accumulation never started |
| 5 | Write closure memo (L34) | VERIFIED | `closure_memo.md` (58 lines): verdict, ceiling table, falsifications, reopen conditions |
| 6 | Veto overlay (Q1, L42–45) | UNIMPLEMENTED | `closure_memo.md:38` lists it "still standing"; `status.md:12` "veto still blocked" (bhav starts 2020). No code |
| 7 | Small-cap delivery (Q2, L46) | UNVERIFIED / absorbed | No dedicated artifact; breadth falsification recorded `closure_memo.md:29`, `status.md:10`. Reviewer's "structurally unharvestable" conclusion is judgment, not a test |
| 8 | OI × delivery into expiry (Q3, L47) | VERIFIED (as null) | `closure_memo.md:28` OI timing |ρ|≤0.08; `status.md:10` "OI timing null". No separate OI×delivery interaction test exists |
| 9 | Bulk/block deal feed + traps (Q4, L48–53) | PARTIAL | Implemented: CSV downloads (`fetch_daily_deals.py:28-31`), net by client (`event_prep.py:52-59`), next-session entry (`fetch_daily_deals.py:181` prereg entry_lag=1). NOT implemented: deal-flag use, block-window/threshold history, 50-record page guard (CSV already avoids it) |
| 10 | Reopen conditions (Q5, L54–56) | VERIFIED | `closure_memo.md:40-44` (two conditions, verbatim criteria) |
| 11 | Shadow patience / 60d futility (Q6, L57) | VERIFIED | `paper/league.py:77-118` `shadow_eval`, `:121-202` `shadow_ic` ("needs 60+ days"); `closure_memo.md:35,51`; `status.md:19` |
| 12 | Run `artifact_days()` on bhav first (L67) | VERIFIED | `event_prep.py:23-26` comment "VERIFIED 10/04 on bhav_copy.db … 622 |ret|>35% flags"; `closure_memo.md:51` "622 artifact-days". Function `event_prep.py:34-38`; test `test_new_modules2.py:118` |

## "Code this round" table (L59–67)

| Deliverable | Verdict | Evidence |
|---|---|---|
| `research/events.py`: same-symbol placebo | VERIFIED | `events.py:14-16,56-61` |
| `research/events.py`: `tradable` mask | VERIFIED | `events.py:10,32,49-50` |
| `research/events.py`: month-clustered t on excess-vs-placebo | VERIFIED | `events.py:17-18,69-80` |
| `research/event_prep.py`: split-safe adj prices from close/prev_close | VERIFIED | `event_prep.py:19-31` |
| `research/event_prep.py`: implausible-move flag | VERIFIED | `event_prep.py:27-30,34-38` |
| `research/event_prep.py`: disclosure-time → first tradable date | VERIFIED | `event_prep.py:41-49` |
| `research/event_prep.py`: bulk-deal netting | VERIFIED | `event_prep.py:52-59` |
| Placebo synthetic demo (L66) | VERIFIED | `test_new_modules2.py:89-107` (`test_placebo_removes_selection_drift`) |

## Naming collision (important)

There are two unrelated documents called "PlanFixes3":
- This file: a stock_analyser external-review memo (6 questions, code table).
- A different agent-core document cited across the codebase as "PlanFixes3 #1/#5/#6/#9/#10":
  `agent_core/context_budget.py:53,147,201`, `agent_core/loop/stepper.py:158`,
  `agent_tools/system_prompt_report.py:1`, `stock_analyser/research/stage1.py:1`,
  `stock_analyser/research/job.py:253,387,465`, `paper/league.py:123`, `paper/trader.py:355`.

No `agent_core/PlanFixes3.md` exists on disk (glob `**/PlanFixes3*.md` → one hit, this file),
so those `#n` citations cannot be resolved to a document either.

Dangling references in stock_analyser: `status.md:12` cites "`PlanFixes3.md` Q12" and
`status.md:13` cites "`PlanFixes3.md` review". This memo has only Q1–Q6 (L42–57) and no Q12
(grep `Q12` in `system_devpt_reports/stock_analyser/` → only `status.md:12`). Both references
DANGLE against this file.

## Classification

**ARCHIVE-RENAME** (e.g. `archive/PlanFixes3_review_2026-10-04_superseded.md`).

Reason: superseded as the working record by `closure_memo.md`, but it is the primary source for
the insider pre-registration rationale and the "Code this round" annotation, and `status.md`
still references it. Not KEEP (duplicates the closure memo's verdicts), not DELETE-SAFE
(unique content below).

### Unique-content loss list if deleted

1. Insider candidate evidence: 90-day CAAR 6.67% Indian event study, smaller firms, underreaction (L21–22).
2. `~10 events/month` requirement for the month-clustered test (L29).
3. Reviewer odds estimate 15–25% that insider events survive (L36) — judgment, not measured.
4. Futures STT detail: 0.05% sell-side since 2026-04-01, ~10–15bps all-in vs 46bps (L15–17).
5. Bulk/block trap list: enter next session, net client legs, use CSV not the 50-record page, deal-flag for changing block windows (L48–53).
6. Shadow standard-error math: ≈0.03 at 60d (≈0.1/√12), so only IC ≳0.07 is excluded (L57).
7. `dlv_z60` middle-works/tails-fail reasoning (IC 0.039, p 0.002, monotone negative extremes) (L10).
8. "Code this round" per-file annotation and the placebo demo numbers (+216bps raw t5.7 → +27bps t0.46) (L63–66).
9. The measured +3bps/−19bps gross-per-hold ceiling argument (L7).

## Code implementation mandate

**Nothing implemented.** No small, unambiguous missing piece was found:
- `artifact_days()` (`event_prep.py:34`) is called only by its test (`test_new_modules2.py:118`).
  Its docstring says to drop/review artifact days "before an event study", but no production
  event-study runner exists in `scripts/` or the module to wire it into (grep `event_study`
  outside tests = none). Wiring it would require inventing a caller → ambiguous.
- The 622-artifact-days verification it was meant to support is already recorded
  (`event_prep.py:23-26`, `closure_memo.md:51`).

### Proposals (not implemented)

1. Add an event-study runner that calls `artifact_days()` + `adj_price_wide()` before scoring (needs a study to run).
2. Create `research/bulk_trial_prereg.json` via `fetch_daily_deals.py --preregister` and start snapshots (needs network + user go-ahead per `status.md:24`).
3. Insider pre-registration file once a filing source is verified (source unverified, so blocked).
4. Fix `status.md:12-13` dangling `Q12`/`review` references (or point them at the agent-core memo lineage).
