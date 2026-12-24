# Session resume index — 2026-12-19/20 megasession (read this first)

## Restart pending (do first in fresh session)
1. Backend server (port 8001, started 2026-12-19 21:45) still runs OLD code.
   Restart once manually to load: server-restart endpoint, symbols cap 5000,
   timeline endpoint, journal risk validation + event_note, CMP guard is
   library-side (cli.py, loaded on next import). After that, Operator
   Console "Restart server" button works (<=200 words).
2. `opencode service restart` so plugins load: tool-guard truncation guard,
   session-digest roster line, budget watchdog.

## Persistent subagents (exactly two — do not summon a third without asking)
- D (DeepSeek): ses_d7dbf240affeV9O529szn91C4m — hit free limit once (Dec-19 eve), recovered.
- Savant (opencode/subq-savant-1.4-free): ses_d72904472ffe5PfkuoH9aHKh6n — unlimited.

## What shipped (pointers, not summaries)
- Kernel cognition: system_devpt_reports/kernel/COGNITION_AND_COUNCIL_KERNEL_INTEGRATION.md,
  COUNCIL_CONSULTATION_COG.md, QUERYABLE_MEMORY.md, SAMPLE_QUERIES_VERIFIED.md
- Council: runs/batch11/GEMINI_ARCH_OPT_PROMPT.md + PIE-GEMINI-OPT-2026-12-19.md (Gemini archived),
  G_HELIUM_CHECK.md, PILOT_VERDICTS.md (blind double-verdict pilot, applied)
- Council/MCP/architecture: OPTIMIZATION_B11.md, ARCH_D.md, NOV_D.md, FORM_D.md, MCP_UNDERUSE_ANALYSIS.md
- DCE Alpha 0.1: system_devpt_reports/distributed_compute_engine/ (4 docs) +
  distributed_compute_engine/DCE_ALPHA_0_1_COMPLETION_REPORT.md (hardware NOT tested)
- Stock manual track: system_devpt_reports/stock_analyser/{MANUAL_STRATEGY.md,
  PAPER_TRADING_AND_BACKTEST_PLAN.md (§§6-9 results), FRONTEND_MANUAL_TRADING.md,
  IMPROVEMENT_SUGGESTIONS_2026-12-20.md, C_TRIAL_CRITIQUE.md, council_packet_2mo_strategy.md}
- Stock data: bhav_copy.db complete 2020-01-01..2026-12-18 (1725d, 3,239,577 rows);
  data/pattern_timeline.json (N500, 55,216 events); data/manual_replay.json (2020 session);
  data/manual_candidates.json; kernel sim_stock: 9 strategy_result + 1 portfolio_rule nodes.
- Frontend: Paper League tabs League/Datasets/F&O OI (paper_*.js split, all <500 lines);
  replay with capital/book/auto-replace/outcomes/rationale/pattern boxes in Patterns cards.

## Verdicts that must not be re-litigated without new evidence
- Algo long-book search CLOSED (closure_memo.md). P1 mechanical FALSIFIED (placebo p=1.0).
- P5 mechanical net≈0 after tariff; Trial2 (merged spec) FAILS all gates (net46 -30.9).
- Insider/bulk historical archives unreachable from sandbox (403/404 verified);
  forward accumulation via scripts/dev/fetch_daily_deals.py + evening_loop.py is the only route;
  trial pre-registered in research/bulk_trial_prereg.json, needs >=300 net-buy events.

## Immediate next steps (operator order)
1. Restart server + opencode service (above); verify digest roster line + census line fire.
2. Run evening_loop once (backfill is current to 12-18; step trees; journal MTM).
3. Decide: P2-P4 backtest trials (pre-register each) vs journal-only forward track.
4. DCE hardware acceptance when Pis available (spec §18) — do not fabricate benchmarks.
5. CHOICEIN adj-mix: manual tree entry price is pre-split; display artifact only (−50% phantom).

## Update 2026-12-22 (Filter v1/v2 + Batch 2 + lazy timeline — supersede stale lines above)

- **Backend restarted by operator (2026-12-22)** — all server changes live (restart endpoint, timeline lazy/full, scan-replace, filter-dump batch, dedupe).
- **Filter v1 gates** (kernel `filter_rule` sim_stock): N1_LOCK/N2_STRETCH/N3_CHASE/N4_ECONOMICS + A1-A4. CGPOWER trap. **Filter v2** adds N5_MARGINAL/N6_CHURN/A5_CLEARANCE (AMBUJACEM fake breakout). JS mirror + Python identical (parity tests). Profiles: P4/P5 relaxed vol band + A1 skip (P5 clearance skip); JS ported 2026-12-22.
- **Trial falsification (kernel `strategy_result`):** preregistered actual-entry trial `filter-actual-entry-v1` (sha 0e9efd12…, 40011 events): none +44.4 / v1 −53.5 / v2 +2.3 / v2+profiles −29.8 bps. Shadow report (`FALSE_NEGATIVE_REPORT.md`): PASS −24 vs REJECT +4. Gates retained as trap-avoidance only — do not retune without new preregistration.
- **v3 gap-risk gate** `N7_GAP_RISK` (ATR14% >4% or worst 60-bar gap <−5%; SKFINDIA −11% gap-through-stop case): `gates="v3"` in Python+JS, server scan uses v3. Trial `filter-gaprisk-v3` prereg sha 1ff05c3e…; full run launched 2026-12-22 (check `research/filter_gaprisk_trials.jsonl`).
- **Timeline:** lazy-first (60-session chunks + 65-row tail buffer, `data/pattern_timeline_chunks.db`), full JSON/DB fallback, D4 Full toggle + Generate full (background). `filter_actual` precomputed (schema v2 index). Timeline responses strip filter_* fields.
- **D6:** server-side scan (`POST /manual/scan-replace`, one request; floors 8/5/3/0), verdicts only in `data/filter_verdicts_dump.md` (batched per scan, deduped), funnel line + census kept in UI. Journal deduped 33→8 rows 2026-12-22 (backup `/tmp/opencode/manual_journal_preclean_20261222.csv`).
- **Script placement rule** now in AGENTS.md + HANDOVER.md: reusable scripts go in repo (`scripts/dev/scratch/`), `/tmp` only for true throwaways. This session's rescued scripts: `scripts/dev/scratch/session_2026_12/`.
- Kernel sim_stock: filter_rule ×3 (v1, v2, floor-fallback), strategy_result ×10, infrastructure ×2 (timeline DB, lazy). Ledger parity clean; doctor shows only standing backup ISSUES.

## Extra suggestions (not in either audit doc)
- Resume-index habit: end every megasession with a file like this one (overnight state
  decays across 15+ docs; digest only carries 1400 chars).
- One-command "morning check" chain: doctor + ledger_parity + census + digest tail —
  fresh session orientation in 1 call instead of ~10 (partially exists: env_probe).
- Generated-file registry: pattern_timeline.json (15MB), manual_candidates.json,
  evening_loop_state — list regenerators in DATA_POLICY.md so no one deletes or trusts stale copies.
