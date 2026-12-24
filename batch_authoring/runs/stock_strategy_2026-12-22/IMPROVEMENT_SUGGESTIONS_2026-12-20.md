# Stock project — improvement suggestions (2026-12-20)

Sources: Savant (independent round, STOCKIMP-SAVANT), M (session
operator), DeepSeek (pending at write time — appends as IMP-DS##).
Ranked by benefit/effort for the forward journal track, the only
track allowed to promote anything. Duplicates of shipped work are
marked, not re-proposed.

## Savant suggestions (IMP-S01…S08, verbatim substance)

| ID | Suggestion | Effort | Falsifier / probe |
|---|---|---|---|
| S01 | CMP staleness + adj-mix guard: badge when live CMP >20% off last bhav close or older than bhav max date; exclude flagged marks from size/scale math, show both values | S | Scan CMP cache: if all symbols within 5% of last bhav close and fresh, guard unnecessary — CHOICEIN is the standing counter-example |
| S02 | Point-in-time universe for screener + timeline (today's N500/N200 on history = survivorship; report all-EQ-liquid vs list variants separately, labelled) | M | Re-run one asof on both universes: candidate counts + forward net46 within 5% ⇒ bias immaterial |
| S03 | Sticky y-scale with hysteresis while panning (keep previous hi/lo if window fits; expand only on breach; reset on symbol/preset change) | S | Instrument \|Δy-range\| between pan commits: median <2% ⇒ unnecessary |
| S04 | P3 permissiveness gate (neckline margin ≥0.5% or vol ≥1.2×, prior downtrend; or rank-cap P3 until its backtest) | S | Pre-registered P3 backtest placebo p<0.05 AND net46 ≥0 ⇒ gate unnecessary |
| S05 | Evening stepping automation, idempotent per trading date (backfill → cli next → portfolio snapshot → journal MTM; receipt line) | M | Trees ≤1 day stale on 95% of days already ⇒ adds little |
| S06 | Journal ergonomics: j/k candidate navigation + chart PNG export + sticky table header | S–M | ≤3 clicks per journal row already ⇒ nav adds little |
| S07 | Corporate-action markers on chart + ex-date window guard (flag prev_close discontinuities; skip pattern windows spanning them) | S–M | <0.5% of pattern events span a discontinuity ⇒ deprioritise |
| S08 | Event attestation in journal (`event_note`: earnings/news within 5 sessions) + per-pattern stats strip | S | No journal date coincides with known event days ⇒ dead weight |

Savant ranking rationale: S01 first (corrupt mark poisons every
downstream number), S02 second (decides if the ≥30 verdict is
trustworthy), S03 (remaining chart smoothness), S04/S05 (queue
honesty + loop liveness), S06–S08 conveniences.

## M additions (IMP-M##, deduped against S-list)

| ID | Suggestion | Effort | Falsifier / probe |
|---|---|---|---|
| M01 | **CHOICEIN root-cause hunt** (why CMP cache = ₹389 vs bhav close ₹789.85: Yahoo symbol mapping/exchange suffix? stale-cache guard compares dates only, not price sanity) — extends S01 with a concrete data-source audit | S | Fetch CMP for CHOICEIN live: if it returns ~790, cache was simply old; if ~389 again, mapping bug confirmed |
| M02 | **Replay→journal bridge**: Book button optionally writes the matching journal close row (today replay booking is local-only; auto-replace posts takes but books don't close journal rows) | S | N/A (bookkeeping completeness; probe: book a replay position that has a journal take → row closed) |
| M3 | **Candidate dedup across patterns** in boxes/table (same symbol triggering 2 patterns same day shows once, highest quality, patterns listed) | S | Count multi-pattern symbol-days in timeline: if <2% of events, skip |
| M4 | **Timeline regeneration hook**: after each bhav backfill extension, regenerate pattern_timeline (currently static file to 2026-12-18; forward replay beyond needs it) + record `generated_to` in doctor | S | Timeline already auto-regenerates (it doesn't) ⇒ unnecessary |
| M5 | **Vol-target sizing option for manual tree** using existing `sized_frac` (ATR) instead of equal thirds — config exists (`sizing_vol_target: 0` off), paper trader supports it | M | Replay/journal slice by ATR tercile: no expectancy difference ⇒ equal thirds fine |
| M6 | **P2–P4 pre-registered backtests** (roadmap already; restated as the top research item after S02 universe fix — order matters: fix universe first, then trials) | M | n/a (protocol item) |

## Merged rank order (provisional, D pending)
1. S01+M01 CMP guard + CHOICEIN root cause (data honesty first)
2. S02 point-in-time universe (evidence validity)
3. M6+S04 P3 gate now (S), P2–P4 pre-registered backtests after S02
4. S05 evening automation (liveness)
5. M4 timeline regen hook (cheap, prevents silent staleness)
6. S03 sticky y-scale (polish)
7. M2 replay→journal bridge, S08 attestation+per-pattern stats
8. S07 corporate-action markers, S06 ergonomics, M3 dedup, M5 vol sizing

## DeepSeek suggestions (IMP-DS01…DS08, received 2026-12-20)

| ID | Suggestion | Effort | Falsifier / probe |
|---|---|---|---|
| DS01 | One idempotent evening-loop command: backfill → verify new bhav session → step `next` once → manual MTM marks. Evidence: `next_day` hardcodes market.db ignoring db_path, no freshness/idempotency check; trader only blocks signals after stale ≥5d | M | Run `next` twice on same bars → no duplicate orders; T−3 latest bar → command refuses (today accepts ≤5d stale) |
| DS02 | CMP staleness + corporate-action guard for portfolio/trader marks (load_cmps has no age/price-sanity check) | S | live_prices row older than last bhav date or \|cmp/last−1\|>15% must show stale and not mark P&L |
| DS03 | Replace equal-third sizing with 1%-risk + ATR vol-target via existing `sized_frac`; validate `risk_inr` server-side. Evidence: book sizing ignores stop distance; a journal row risk_inr=3141 = 6.3% of ₹50k violates §3's ≤1% rule | M | After fix all journal risks ≤1% and qty varies with stop/ATR |
| DS04 | Point-in-time universe for timeline/RS/screener (= S02, convergent) | M | Compare today's-list vs as-of-liquid stats; identical ⇒ immaterial |
| DS05 | Trial-ledger hardening: dedupe identical reruns (pattern_trials.jsonl already has 2 identical P1/P5 entries), record pattern subset, scope detector hash, `--repro` flag for reruns | S | `--run --patterns P1` under existing prereg currently succeeds + appends; after fix needs --repro + logs subset |
| DS06 | Corporate-action artifact guard across chart/screener/journal/backtest (= S07, convergent; backtest currently has NO artifact exclusion despite plan §3.7; `event_prep.artifact_days` exists unused there) | M | Count windows spanning \|close/prev_close−1\|>35% artifact days; after fix zero |
| DS07 | Earnings calendar + enforced 5-session exclusion (real calendar source, not attestation — stronger than S08) | M | Once calendar exists: entries with earnings ≤5 sessions = 0 post-fix |
| DS08 | Intraday fill-slippage audit: record 1m/5m bars only for journal/replay symbols; compare simulated next-open/stop fills vs real prints (≥30 trades) | M | Median slippage <2bps and stop gaps match simulation ⇒ audit unnecessary |

Convergence (independent, same round): CMP guard (S01=DS02), PIT
universe (S02=DS04), evening automation (S05≈DS01, D's version more
specific: freshness/idempotency), corp-action guard (S07=DS06).

## Revised merged order (M, after D)
1. **DS02+S01+M01** CMP/adj guard + CHOICEIN root cause (S, data honesty)
2. **DS01+S05** idempotent evening loop (M, liveness; freshness refusal)
3. **DS03** risk-based sizing replaces equal thirds (M; fixes a live
   ≤1% risk-rule violation — do before journal grows)
4. **S02=DS04** point-in-time universe (M; gates all later trials)
5. **DS05** trial-ledger dedupe/subset logging (S, quick win)
6. **DS06=S07+M6** corp-action guard + P2–P4 pre-registered backtests
7. **DS07** earnings calendar enforcement (M; beats attestation S08)
8. **DS08** intraday slippage audit (M, after ≥30 journal trades exist)
9. Polish: S03 sticky y-scale, M2 replay→journal bridge, S08 stats/M3 dedup
