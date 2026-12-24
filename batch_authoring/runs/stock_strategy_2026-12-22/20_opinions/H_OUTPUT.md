# H_OUTPUT — Stock analyser strategy-improvement question

- shared_context_pack: `PIE-CTX-STKQ-7907781576`
- member: H_OUTPUT
- generated_at: 2026-12-22T07:59:30+00:00

Member H: append one Turn/Pass section per response.
Append Turn/Pass sections below the sentinel; keep the end marker as the last line.

<!-- TEMPLATE:BLANK -->

<!-- Append below this line. -->
# Council Advisor H: stock_analyser improvements (PIE-CTX-STKQ-7907781576)

Artifacts: `H_stock_advisory_STKQ-7907781576.md`; evidence: `CONTEXT-PIE-CTX-STKQ-7907781576.md`

**Assumptions**
- Blind turn; no peer review seen. Code findings come from reading, not execution.
- All preregistrations are DRAFTS, to be frozen and hashed before any outcome data is read.
- No shadow or PASS/reject number is used as edge evidence.

## 1. Strategy improvements

Common to all: entry = next-session open; net46 primary, net92 stress; long-only; one look at final n; a fail closes that preregistration ID; a pass permits only the forward journal (≥30 closed, net expectancy >0).

### S1: `insider-buy-event-v1`

Basis: DOCUMENTED, `closure_memo.md` "Still standing": "best-evidenced untested source".

| Field | Draft |
|---|---|
| Hypothesis | Open-market insider purchases earn ≥150bps over same-symbol placebo at h40. |
| Change | New event door, no P#. Buy at open after public disclosure; exit at close of session 40; no target or stop. |
| Files | `events.py` (open-price entry; it now enters at close), `event_prep.py` |
| Population | N500 purchases from a verified exchange disclosure route (UNK); one event per symbol per 40 sessions; untradable entries dropped. Today's N500 list means survivorship caveat. |
| Primary / pass | `excess_vs_placebo_bps` ≥150 at h40 and `t_vs_placebo` ≥3; ≥70% of years positive; still passes without top 5% and without Mar–Jun 2020; mean absolute net46 >0 and net92 >0. |
| Minimum n | 300 events |
| Placebo / timing | k=20 random dates, same symbol, seed fixed |
| Selection | Each event against random liquidity-matched names on the same date; difference >0 |
| Stop | n<300 after full extraction: `NOT MET`, no threshold relaxation. h5/20/60 are descriptive only. |
| Falsifier | Any pass condition fails. |

Prerequisite: O5.

### S2: `manual-select-v1` (human selection, ≥8% targets)

| Field | Draft |
|---|---|
| Hypothesis | Human-approved candidates beat human-rejected candidates from the same scans by ≥150bps net46. |
| Change | P1–P5 candidates with target ≥8% above trigger close. Human labels every one APPROVE/REJECT before the next open, with filter verdict and quality score hidden. No fill if open ≥ target or ≤ invalidation, or target <8% above open. Existing target, invalidation and 15-session exits. Portfolio: seeded pick from APPROVE, max 3, equal thirds. |
| Files | `manual_journal.py`, `manual_screen.py` (output only) |
| Population | Forward scans after the freeze date only; every eligible candidate, both arms simulated whether or not a slot is free. |
| Primary / pass | Mean net46(APPROVE − REJECT), stratified by scan date and pattern: ≥150bps with one-sided p<0.05; APPROVE mean net46 >0 and net92 >0. |
| Minimum n | 100 closed per arm |
| Selection | 10,000 permutations of labels within scan date and pattern |
| Placebo / timing | APPROVE entries against 20 random forward-window dates, same symbol, same percentage stop/target; excess >0 |
| Stop | Evaluate once at n; otherwise stop at 12 months as `NOT MET` (underpowered). |
| Falsifier | Difference <150bps, p≥0.05, or APPROVE net ≤0. |

- INF: at an assumed 800bps per-trade SD, the standard error of the difference at n=100 is about 113bps (DER). The test detects only large skill.
- Why needed: `manual_journal.py` `evaluate_journal` only counts rejected rows, so selection cannot currently be measured.

### S3: `bulk-block-forward-v1`

| Field | Draft |
|---|---|
| Hypothesis | Net directional bulk/block BUYs earn ≥150bps over placebo at h20. The memo expects null. |
| Change | Start accumulation; buy at open after publication; exit close of session 20. |
| Files | `scripts/dev/fetch_daily_deals.py`, `event_prep.py` (`net_bulk_deals`), `events.py` |
| Population | Forward events only, N500, netted by symbol/date/client; `side=+1` only; one per symbol per 20 sessions |
| Primary / pass | `excess_vs_placebo_bps` ≥150, t ≥3, ≥60% of months positive, absolute net46 >0 and net92 >0 |
| Minimum n | 300 events |
| Placebo / timing | k=20, same symbol |
| Selection | Same-date liquidity-matched names; difference >0 |
| Stop | One evaluation at the 300th matured event; at 18 months with n<300, `NOT MET`. |
| Falsifier | Any pass condition fails. |

First steps:
1. A non-implementer reads the script (UNK: not supplied) and checks source and rule against this table.
2. Amend before first use; nothing is registered yet.
3. Run `python scripts/dev/fetch_daily_deals.py --preregister` once; hash `research/bulk_trial_prereg.json`.
4. Snapshot each session into `data/raw_nse_events/`; log missed days; read no outcomes early.

### S4: `manual-exit-paired-v1` (invalidation exits)

| Field | Draft |
|---|---|
| Hypothesis | Target/invalidation exits beat a plain 15-session hold on identical entries. |
| Change | Paired shadow only; no live exit changes. |
| Files | `manual_journal.py` |
| Population | S2 APPROVE fills, same next-open entry |
| Primary / pass | Mean paired difference in net46 ≥50bps, date-block bootstrap LB95 >0; rule arm net46 >0 and net92 >0 |
| Minimum n | 100 pairs |
| Placebo / timing | Exit on random sessions matching the rule arm’s holding-length distribution; rule must beat p<0.05 |
| Selection | None: pairing uses identical entries. Report by pattern, descriptive only. |
| Stop | One look at n or 12 months (`NOT MET`) |
| Falsifier | Difference <50bps or LB95 ≤0. |

This tests mechanical exits, not discretionary ones.

## 2. Other improvements

| Rank | Finding (label, evidence) | Change and files | Risk if ignored | Effort |
|---|---|---|---|---|
| O1 | DOCUMENTED: `manual_journal.py` `simulate_row` uses raw OHLC. INF: a split in the hold books a false `gap_invalidation`; this is worse than the reported display defect. DER: one −5000bps artifact in 30 trades moves the mean about −167bps. | Flag corporate actions between recording and exit as `REVIEW_CA`; apply a verified adjustment to entry, stop and target. `manual_journal.py`; also check `paper_replay.js`, `paper_manual.js`. | Promotion ledger is wrong | M |
| O2 | DOCUMENTED: `detect_p2` breakout loop is empty when `flag_end = n-1`, so it emits a trigger without breakout. DER: close ≤ flag high, so v2 always adds `N5_MARGINAL` and `A5_CLEARANCE`. Target also moves with as-of close. | Add `breakout_confirmed` and frozen trigger target under a new detector version; preserve old output for locked trials. `manual_screen.py` | “P2” mixes forming and broken-out flags | S |
| O3 | DOCUMENTED: `_screen_frame` never requires a symbol’s last bar to equal as-of; `A2_FRESHNESS` counts the symbol’s own bars. | Drop or flag stale symbols. `manual_screen.py` | Suspended names look fresh | S |
| O4 | DOCUMENTED: cache key uses `FILTER_VERSION`, which “stays "v1"” across gate changes. | Hash detector and filter source, profiles and N500 file into `_screen_cached`. | Stale verdicts after code changes | S |
| O5 | DOCUMENTED: `adj_price_wide` threshold is 35%. DER: a 1:2 bonus is −33% and passes. INF: pre-history events enter at bar 1; same-symbol clusters inflate n. Docstring and inline comment conflict on `PREV_CLOSE`. | Corporate-action table; reject pre-history dates; dedupe; require side; handle stale forward-fills; fix docstring. `event_prep.py`, `events.py` | S1/S3 invalid | M |
| O6 | DOCUMENTED: entry day opening beyond target or stop closes at that open (net −46bps). | Versioned `NO_FILL` status; retain legacy behaviour for locked trials. `manual_journal.py` | Non-trades count toward 30 | S |
| O7 | DOCUMENTED: `MANUAL_STRATEGY.md` §4 lists screen date and reasons; engine header lists neither. | Add screen date, label, reason, seed, engine version; simulate rejects. `manual_journal.py`, `paper_routes.py`, `paper_replay.js` | Hindsight and selection unauditable | M |
| O8 | UNK: current parity of `paper_replace.js` and server scan. Python has profiles and v3; screen uses trigger-close basis. | Golden vectors run through Python and JS: profiles, v2/v3, missing delivery, actual versus trigger entry. Server stays authoritative. `filter_v1.py`, `paper_replace.js`, `paper_routes.py` | Auto-buy differs from screen | M |
| O9 | HIST: no artifact-day exclusion in pattern backtest (DS06, via evidence summary). | For new runs only, exclude windows crossing verified actions. `pattern_backtest.py`, `event_prep.py` | False signals and exits | S/M |
| O10 | UNK: existing test coverage. | Add split/bonus, P2 unbroken, stale symbol, cache invalidation, no-fill, event pre-history cases. `test_manual_journal.py`, `test_manual_screen.py`, `test_filter_v1.py`; new event tests | Defects recur | M |
| O11 | DOCUMENTED drift: §3.1 omits profiles/N7; P3 code uses highest close, §2 says intervening high; engine time-stops all trades, §3 says unmoved ones. `quality_score` duration term is constant. | Correct `MANUAL_STRATEGY.md`; simplify the constant without changing scores. | Humans follow different rules from code | S |

**`PlanFixes3.md`:** `NO_CHANGE_REQUIRED` on present evidence. UNK: it is neither annexed nor in the name-only manifest. Need its new path, contents and inbound references before any keep/delete verdict.

## 3. Top-3 files to send next

| Exact name | Decision it would change |
|---|---|
| `scripts/dev/fetch_daily_deals.py` | Whether S3 can start as written or needs source/rule fixes first. |
| `codebase/agent_core/server/paper_routes.py` | How S2 captures blind labels and rejects, and the scope of O7/O8. |
| `codebase/modules/stock_analyser/research/pattern_timeline.py` | Whether O2 and raw-price defects affect shadow events, especially the P2 population. |

## 4. What would prove these conclusions wrong

| Conclusion | Disproof |
|---|---|
| O1 | Evidence that bars or journal levels are adjusted before `simulate_row`. |
| O2 | A fixture with `flag_end = n-1` and no breakout for which `detect_p2` emits nothing. |
| O3 | `load_bhav` or a caller already removes stale symbols. |
| S1 ranking | No verifiable, timestamped bulk insider route exists; S2 then moves first. |
| S2 design | Candidate flow cannot yield 100 closes per arm within 12 months (rate UNK). |

TURN COMPLETE H
---

# Turn 2: design questions Q1–Q4

Artifacts: this file (turn-2 section); evidence: `BUNDLE-H-TURN2-DELTA.md`

Basis: code read, not executed. Nothing below uses outcome data.

## Q1: S3 preregistration

| Item | Decision / exact fields | Reason |
|---|---|---|
| Verdict | **Keep the registered v1. Do not supersede.** Freeze gap-filling choices now. I withdraw my turn-1 S3 draft (h20, k=20, open entry, months rule). | INF: h40 is a legitimate primary; swapping it adds a researcher choice and no evidence. |
| New file | `research/bulk_trial_analysis_v1.json`, hashed and committed. Leave `prereg_doc` and `bulk_trial_prereg.json` untouched. | DOCUMENTED: `write_or_verify_prereg` refuses changed content. |
| `parent_sha256` | Hash of the registered JSON. Confirm it exists on disk first; rerunning when absent stamps a new date. | UNK: file not supplied. |
| `event_unit` | One per (symbol, deal date) with ≥1 directional BUY client after bulk and block are netted; `side=+1` only | DOCUMENTED: `net_bulk_deals` returns one row per client, which would inflate n. |
| `overlap` | No second event for a symbol within 40 sessions | Overlapping windows |
| `entry_price` | Primary: close of the first session after the deal date (existing harness). Next-open: reported sensitivity. | Registered text says “existing events.event_study”. |
| `promotion_guard` | Forward journal admission also needs next-open mean net92 >0 | Execution realism; v1 pass rule unchanged |
| `price_panel` | `adj_price_wide(artifact_thresh=0.20)`; **no** `apply_corp_actions` on top; entries need a real EQ bar; `placebo_k=5`, `seed=0` | See UNK/defect note below. |
| `positive_years` | Calendar-year buckets with ≥30 events; ≥0.7 positive | Forward sample makes “years” ambiguous. |
| `look_rule` | One evaluation when the 300th eligible event matures; if it is not dated by 2028-06-30, `NOT MET` | v1 has no stop rule. |
| `missing_sessions` | Publish gap list; `MET` unavailable if >10% of sessions are missing | DOCUMENTED: feed is current-day only. |

Defect for O5 wiring (DER): `adj_price_wide` already neutralises moves above 20%. Applying `apply_corp_actions` to its output back-adjusts those actions twice. Apply the table to a raw price pivot, or handle only actions the threshold did not mask.

## Q2: S1 insider source

| Item | Decision / exact fields | Reason |
|---|---|---|
| Design | **Adopt the snapshot design with the changes below.** | DOCUMENTED: `S1_insider_source_check.md`. |
| Raw archive | Save daily JSON and every iXBRL file now, throttled, with SHA-256 and `first_seen_at`, including all 4,415 backfill filings. Parsing can follow. | The window may slide; linked files may change. |
| Parser state | Per `appId`: fetched / parsed / failed. Failed is retried, never “seen”. Failure rate >5% blocks `MET`. | “Only new appIds” can lose failures. |
| Logical fields (tag names UNK) | Regulation 7(2); equity shares; acquisition; mode exactly market purchase; quantity and value >0; net market quantity in filing >0; insider category and transaction dates retained | Excludes off-market, ESOP, preferential, rights, gift, inter-se and pledge rows. Include all categories. |
| Tag freeze | Build the exact value allow-list from sample filings without joining prices | No iXBRL sample was supplied. |
| Revisions | Append-only by `appId`; follow `prevAppId` to a root; one event per root. Date it at the first qualifying version. Later revisions neither redate nor retract it. A revision that first qualifies uses its own time. Missing parent: own root, flagged. | Point-in-time behaviour |
| Symbol dedupe | 40-session cooldown | Matches h40 |
| Entry | First open strictly after `exchdisstime`: before 09:15 on a session means that open; otherwise next session’s open. Adjusted open = adjusted close × raw open/close. | DER: `event_date_from_disclosure` plus one close lag is a different rule. |
| Primary sample | **Forward only**: disseminated after the freeze timestamp | May–Dec prices are observable. |
| Backfill | Secondary, descriptive. Cannot count toward 300, pass, rescue or change the rule. Record whether anyone has already computed outcomes. | UNK |
| Rate gate | Count eligible deduped events per month from backfill, with no prices | Outcome-blind feasibility |
| Universe rule | N500 if rate ≥15/month; else all EQ with median turnover ≥₹500 lac if that rate is ≥15; else declare infeasible and keep archiving | Declared before counts |
| Deadline / years | 300 events dated within 24 months, plus h40 maturity. Year buckets with ≥30 events, ≥70% positive; Mar–Jun-2020 n/a. Record operator approval for this adaptation. | Differs from the closure-memo wording. |

DER: 4,415 filings over about 7.6 months is roughly 580/month. Reaching 300 in 24 months needs 12.5 qualifying events/month (2.2%); 15 gives a 20% margin. This is a count condition, not a power calculation.

## Q3: S2 blind label capture

Verdict: **not yet sufficient for a two-arm read.** References are to `paper_routes.py` unless stated.

| Gap (DOCUMENTED unless marked) | Smallest fix: file / function |
|---|---|
| `paper_manual_candidates` and `paper_manual_screen` return items unmodified, including quality and filter fields. Hiding is in the UI only. | Strip `quality_score`, `filter_v1`, `filter_verdict`, `filter_reasons` server-side until labelled. |
| No eligible-set record, so skipped candidates vanish. | `paper_manual_screen`: write an immutable manifest with screen date, detector version, levels and hash. |
| `recorded_at` proves only POST time. `screen_date` is client text; late or replay labels are accepted. | New `POST /api/paper/manual/label`: levels and versions come from the manifest; screen date must be latest bhav date; reject from 09:15 IST on the next weekday. |
| Journal dedupe omits `screen_date` and `label`, but includes decision and thesis: both arms or edited duplicates are possible; later same-level rows can be dropped. | Label key (`symbol`, `pattern`, `trigger_date`), first appearance only; second label returns 409. |
| `run_id` is client-supplied; omit it and the label is accepted. | `paper_manual_journal` accepts no label. Labels live only in append-only `data/manual_labels.jsonl`. |
| `decision=take/reject` mixes portfolio action with APPROVE/REJECT; label is unvalidated text. | Enum `APPROVE` / `REJECT`; portfolio draw stored separately. |
| `manual_journal.py` `evaluate_journal(simulate_rejects=True)` splits by `decision`, not `label`; guards are opt-in; no stratified difference or permutation. | Add `evaluate_s2`: both guards forced, <8%-at-open no-fill, arms by label, date × pattern strata, permutation, unlabelled count. |
| Also S4: `paired_exits` calls `simulate_row` without guards; `simulate_hold` has none. | Guard both arms; drop the pair on `NO_FILL` or `REVIEW_CA`. |

| S2 freeze clarification | Value |
|---|---|
| Eligibility | Target ≥8%; P2 only if `breakout_confirmed=True` (unconfirmed trigger date moves daily) |
| Missed labels | Drop a whole screen date if any eligible item is unlabelled at cutoff; >10% of dates dropped means `NOT MET` |
| Ordering evidence | Hash-chain labels; commit the head hash before cutoff |

Limit (INF): a single operator with file access can still view filter output. Call this **attested blind**, not proven blind.

## Q4: parity and scope

### (a) Screener versus timeline

Verdict: **document now; stating only “forming P2 differs” is not enough.** Align later under a new timeline version; do not edit history in place.

| Pattern | Screener (`manual_screen.py`) | Timeline (`pattern_timeline.py`) |
|---|---|---|
| P2 confirmed | Breakout after `flag_end`, so bar ≥t0+16 (DER) | Breakout at bar ≤t0+15; no quantity contraction or five-bar minimum |
| P1 | Latest qualifying bar in last three sessions | 15-session trigger suppression |
| P3 | Window minima; neckline break in last three | Running low; break up to 60 sessions |
| P4 | Support and base tested on trigger candle | Support touch first; candle up to nine sessions later |
| P5 | Trigger is gap day | Trigger is gap day +2 |

For the same impulse anchor, confirmed screener P2 and triggered timeline P2 are disjoint (DER). The module header’s “no deviations are intended” is not met. Shadow timeline cohorts therefore do not describe the S2 population.

### (b) Server scan-replace versus screen

Verdict: **material divergence remains; filter golden vectors cannot establish scan parity.**

| Divergence | Caught by filter vectors? | Action |
|---|---|---|
| Server pool comes from timeline detectors | No | Detector fixtures: bars → events through both paths |
| Timeline emits `P1` / `P5`; `quality_score` expects long names, so both use the generic P2–P4 formula and ranking changes | No | Add ranking fixture; pass canonical names and required fields under a new version |
| P2 `level`: screener includes the full 15-bar flag; timeline uses highs before breakout | No | Covered by detector fixtures |
| RS universe, turnover and stale-symbol screening differ | No | State population or share the eligibility function |
| v3 + next-open versus v2 + trigger close | Only if both bases are tested | Intentional; label in UI |
| `paper_manual_timeline` screener fallback omits `level` and `breakout_confirmed`, calls all items triggered, limits to N200 | No | Carry both fields; mark forming. Scan-replace itself does not use this fallback. |

## New UNK and disproof

| UNK | Needed |
|---|---|
| Registered JSON on disk and hash | `research/bulk_trial_prereg.json` |
| iXBRL tags, mode values, revision retention | Sample original + revision filings and endpoint JSON |
| Whether `events.py` now supports open entry | Current `events.py` |
| Whether lazy chunks reuse `scan_symbol` unchanged | `pattern_timeline_lazy.py` |
| Whether the UI/JS masks or re-ranks further | Manual UI source and `paper_replace.js` |

These findings would be disproved by: a same-anchor P2 fixture emitted as confirmed by both paths; a server layer that masks candidate fields or renames patterns before the code shown; or a test showing table adjustment on `adj_price_wide` output remains continuous for a >20% action.

TURN COMPLETE H
