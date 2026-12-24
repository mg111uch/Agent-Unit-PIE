# Stock Analyser — domain engine (V1-generated using MuseSpark.1.3)

> Agent rule: this file's features table lists SHIPPED features only.
> Put every unimplemented idea in `roadmap.md` (Next up / Deferred), never here.
> No phase/stage labels in feature rows — capabilities are named directly (DOC-02).

| Feature | Notes |
|---|---|
| Universe (NIFTY_200/OPTIONS_ELIGIBLE/ALL/MY) | seed 15 symbols; 200 = data size, no code cap |
| Equity bars store (market.db) | raw only, no indicators persisted |
| Option bars schema + recorder | NSE chain + Yahoo fallback → normalize→validate→upsert, restart-safe |
| CSV + synthetic + live providers | offline-first; live = NSE session (no key) + Yahoo fallback; Upstox = stub |
| Feature algebra (16 ops) | LLM emits exprs, kernel evaluates |
| Strategy object + genome mutate | no arbitrary Python |
| Backtest 1D/15m, fill open t+1 | ATR stops, costs, long-only |
| Validation (stress/perturb/WF/sealed-OOS/falsify) | hard OOS seal (MUTATED_AFTER_SEAL); passers-only attacks |
| Validation fast path | early-kill on IS-dead (1 backtest, not ~10); stratified LOW_N-only pilot; shared feature-panel cache + job warm-up; val-slice from cached rows; shared stress/locked signals (27m→~12s/iter, verdicts unchanged) |
| ML train/serve split | trains on labeled past, scores label-free frame (`need_label=False`) so live bars are scorable; was blind to latest 5 sessions |
| ResearchScore (multi-objective + complexity) | eco/stab/rob − DD/cx/gap/drag; elites rank by score |
| Cheap alpha gate | hierarchical L0 (IC/rank-spread/interaction/tiny-ML); any-level pass |
| Adaptive allocator (bandit + priors + novelty) | explore/exploit/validate; ML-aware dedup hash |
| ML family (hgb/rf/ridge) + 23-feature pool | rank fwd_ret, top-N policy; per-validation attribution; 4 sector-relative (stock−NIFTY/sector, `ml/sectors.py:bench_map()`) |
| ML family +extra (ExtraTrees, no new deps) | randomized-split bias vs hgb/rf; selectable via genome `model` mutation; ledger rollup: only ridge ever PAPER_READY |
| Staggered paper cohorts | `launch_cohort` new ACTIVE without demoting; `retire_expired` 21d clock auto-run in `next`; `launch`/`retire` CLI; `trees` Age col; clash-guard (no shared strategies) |
| Honest fills + scoring (P1) | rank-ordered fills via `scores`; gap-aware stop/take; hold-scaled Sharpe; 10d label purge; E-probe time split; paper lookback 750; `shadow_picks` forward-OOS ledger; delivery STT default |
| Excess-return gate (P2) | `research/stats.py:excess_gate()` block-bootstrap CI + trial deflation; binding `WEAK_EXCESS` in both verdicts; `rank_validation` wired in (binding symbolic, recorded ML); `dataset_id` threaded via `job.py:data_fingerprint()` |
| Rolling-origin OOS (P3) | monthly expanding refit (≤30 origins), stitched signals → 2-3yr OOS; final 20% lock stays one-shot; gate runs on rolling trades |
| Hard falsification (P4) | 19-perm p≤0.05, both-halves-positive, shift ≤|base|, seeded-random LOO×6; ML IS minimum 5 (was structural 10) |
| Cross-sectional targets (L2) | per-date demeaned `fwd_ret` + z-scored features, identical train/serve framing |
| Target framing modes (R2-1) | `_xs_normalize` `target_mode` raw/demean/demean+winsor/rank-gauss (default demean); ML trains rank-gauss (4-arm A/B N=483: rank-gauss IC +0.0175 t3.11 best, diffs n.s.) |
| OOS-isolated search (L1) | elites rank on IS-only `score_is`; resume seeds on `avg_net`; alpha gate frames pre-lock 80% |
| Independent WF + bound verdict (L3) | disjoint WF folds, ≥2/3 required; locked Sharpe ≥0.5; perturbation 3/4 symbolic, 2/2 ML; alpha needs B AND (C/D/E) |
| Shadow forward-OOS (L4) | `shadow_picks` per daily pick + `shadow_eval` matured excess read (`cli.py:main() shadow`); full 200-name score vector in `shadow_scores` + `shadow_ic` forward rank-IC (PlanFixes3 #5, needs 60+d) |
| GRU experiment (P5) | `ml/seq.py:train()` tiny GRU (20×F window, h16, 3 epochs), `ranker` dispatch, out of mutation pool; probe verdict NEG_IS — not superior, as predicted |
| Data-quality gate | trims live forming bar; adj-mix flag; INSUFFICIENT_DATA |
| Validation reject reasons | LOW_N_OOS/NEG_OOS/DEEP_DD/LOW_N_IS/NEG_IS/UNSTABLE + `meta.reject_reason` in ledger |
| Realistic costs + vol sizing | tariff-verified delivery drag via `book_cost` (engine+paper parity); 2× cost stress; gross-vs-cost bps per backtest; shared ATR sizing |
| Determinism + ledger provenance | run seed→bars (sha-stable); data_hash + code_version + eval_regime per candidate; score_is/n_is persisted; regime-keyed dedup |
| Paper parity guards | max_positions cap; bar-count hold; stale/action guards |
| Research firewall (provenance + seal binding) | 7 hashes/candidate incl. signal_hash; sealed lineage frozen to data+code |
| Candidate dedup (canonical + behavioral) | normalized-AST hash; identical signal stream → DUPLICATE; cross-run exact-hash dedup-before-screen (`research/dedup.py:seen_global()`) |
| Capital ladder probe | cost-killed near-miss (gross>0, NEG_IS/NEG_OOS) gets breakeven estimate on realistic drag (gross scales, DP dilutes) + 1 confirmation backtest on 25k→100k rungs; suggestion in `meta.suggested_min_capital`, verdict stays REJECT (`research/capital_ladder.py:ladder()`) |
| Tradability filter + index guard | sub-min-ADV names pre-dropped (`tradable_filter`); canonical `INDEX_SYMBOLS` excluded from connector/run_job/ML panel/paper buys; exits never blocked |
| Test tiers | 5 real-data tests marked `slow`; gate = `pytest -m "not slow"` (~19s); slow lane background pre-sweep; affected-tests-only |
| Liquidity/capacity gate | ADV/participation/spread/price; ILLIQUID blocks PAPER_READY |
| Dataset registry + marketdb source | `research_datasets` pins; full-history marketdb reads |
| Research episodes | one bounded job + one kernel finding; 1000s evals stay in-engine |
| Paper reality check | backtest-vs-paper deviation → REVALIDATED/DEGRADED/REJECTED |
| Policy trees (1 policy = top-3 subtrees) | `paper/trees.py:sweep_dead()` registry ACTIVE→DEMOTING→DEAD; run-gated `promote` (top-3 PAPER_READY by oos_net); `sweep_dead` hides flat trees; trader exit-only via registry |
| Paper-trading live loop (shipped) | winner approved → daily `next` + CMP fills + `report`; T1/batch3 live with 11 OPEN lots |
| Paper league (full notional per subtree) | `paper/league.py:step_all():step_all/league_report`; manual live fills (`log_live_fill`, mode PAPER/LIVE); twin divergence (`live_vs_paper`) |
| League CLI | `paper/cli.py:portfolio() trees` (list) / `portfolio [--tree ID] [--live]` (one tree, ASCII tables, cached CMP; --live backfills holdings bars + fresh CMP) / `backfill [--universe/--symbols]` (daily bars top-up, default MY_UNIVERSE_200) / `next` (non-DEAD step + DEAD sweep) / `promote --run --policy` / `migrate --from --to` |
| Settlement-honest paper (T1_EPI) | NSE T+1 + Oct-24 EPI 100% same-day; `_settled_cash` caps fills (`SKIP funds in settlement`, PENDING retries); `settled cash` per tree in portfolio |
| Avg hold metric | `avg_hold_days` in engine metrics → backtest/locked runs (sym + ML) |
| PIT universe + snapshots | `resolve_asof`; registry pins members + snapshot hash |
| Kernel bridge (sim_stock) | signals + findings + run shards; every `run_job` auto-registers one episode finding (unique session node id) |
| develop_experiment dispatch | no popula import for stock |
| Overnight job | 1–100 exps, CPU-first |
| Paper gate | human_approved required; live = NotImplemented |
| Paradigm search | `ARCHITECTURE` hypothesis + `develop_propose_architecture` gate for family jumps rules→factors→ML→deep |
| Regime datasets + baseline ladder | `ensure_regime_datasets` 4 windows; `baseline_ladder` L0-L2; ML +4 features (mom_vol_20/dd_high_60/rev_5_20/range_vol) |
| Ladder gating + info scoring | `gate_families` (ML needs L2 evidence); `score_with_info` (edge + info/compute) |
| Rank validation + stall retirement | `rank_validation` cross-sectional gate; `family_stalls` retires SCREENED-streak families |
| Pre-simulation signal screen | stage-1 signal IC + spread (no exits/costs, NW-t kill) before any sim; epoch cap 30/dataset (+ one-run override); structural-only exploit; shrunk-median elites; dup retries/refunds + SPACE_EXHAUSTED; symbolic retired (`retired_families`), 6 hand-factor controls |

## File map (all code under `codebase/modules/stock_analyser/` unless noted)

| File | Responsibility |
|---|---|
| `manifest.yaml` | topic, git patterns, kind |
| `ontology.yaml` | concepts for lineage invalidation |
| `data/store.py:ensure_schema()` | public API (package re-exports; schema bootstrap) |
| `constants.py:is_tradable()` | SIM_NAME, timeframes, costs (module constants) |
| `data/models.py:Instrument()` | Instrument, EquityBar, OptionBar |
| `data/store.py:get_db_path()` | market.db tables + queries |
| `data/universe.py:list_universes()` | named universes, not a 200 hard limit |
| `data/providers.py:synthetic_bars()` | Historical/Live/CSV/synthetic; Upstox stub |
| `data/nse_session.py:NseSession()` | NSE cookie-handshake session, rate limiter (no key, stdlib) |
| `data/recorder.py:Recorder()` | chain/quote fetch → normalize → upsert; market-hours guard; Yahoo fallback (1d backfill, 1h top-ups, refreshes forming bar) |
| `data/quality.py:gate()` | gate: trim live forming bar, flag adj-mix, exclude short/gappy; INSUFFICIENT_DATA |
| `data/datasets.py:register_dataset()` | named dataset registry (universe/timeframe/window pins) over `research_datasets` |
| `tests/test_recorder.py:test_record_dup_safe_and_hours_guard()` | offline chain normalize + dup-safety + hours guard |
| `tests/test_panel.py:test_late_entrant_keeps_full_panel()` | late entrant keeps full panel; short history excluded |
| `features/algebra.py:evaluate()` | expression AST + deterministic evaluator |
| `strategies/model.py:Strategy()` | Strategy object (no arbitrary Python) |
| `strategies/genome.py:mutate()` | mutate symbolic + ML (incl. model choice); clears oos_seal (new lineage) |
| `backtest/engine.py:run_backtest()` | date-aligned union panel; <60-bar symbols excluded+reported; no lookahead |
| `backtest/validation.py:run_locked_oos()` | shared-date train/OOS split; eligibility gate on full history |
| `backtest/costs.py:roundtrip_cost()` | fees, slippage; `realistic_breakdown()` = STT 20bps + stamp 1.5 + exch 0.65 + SEBI 0.01 + slip 5 + impact 8×√ + DP ₹15 flat (capital.yaml knobs) |
| `backtest/validation.py:seal()` | hard OOS seal (hash+cut; MUTATED_AFTER_SEAL); cost stress, perturbation, walk-forward, locked OOS, falsification gate |
| `research/alpha_screen.py:expr_nodes()` | cheap pre-sim gate (freq/turnover/stability/complexity; ML max-IC) |
| `research/scoring.py:score()` | multi-objective ResearchScore (eco/stab/rob − DD/cx/gap); elites rank by score |
| `research/allocate.py:prior_of()` | bandit allocator (prior×ready_rate+UCB; explore/exploit/validate) |
| `research/stage1.py:ic_screen()` | signal-level rank-IC + spread screen (no exits/costs, NW-t kill); structural-only exploit pool lives in job |
| `research/falsify.py:_shift_signals()` | permutation/halves/shift/LOO attacks on passers only; FALSIFIED downgrade |
| `research/firewall.py:fingerprints()` | provenance fingerprints + execution-layer seal binding (data+code) |
| `research/liquidity.py:gate()` | ADV/participation/spread gate pre-PAPER_READY |
| `paper/reality.py:check()` | backtest-vs-paper deviation check → REVALIDATED/DEGRADED/REJECTED |
| Universe PIT + snapshots | `resolve_asof`; registry pins members + snapshot hash |
| `ml/family.py:attribution()` | hgb/rf/ridge registry; shared rank target; attribution for findings |
| `kernel_bridge.py:emit_signals()` | signals + topic findings + sim_runs |
| `connector.py:StockConnector()` | `run_and_extract` / `run_episode` / `register_to_kernel` for develop.*; datasets synthetic/csv/marketdb (+registry pin) |
| `research/questions.py:from_objective()` | questions from objectives, observations, gaps |
| `research/job.py:grant_epoch_override()` | day + overnight resumable jobs; bandit allocation; shrunk-median elites; seeded RNG + step/i split; firewall seal binding; epoch cap + override; ledger in market.db (full strategy_json + provenance + regime) |
| `research/dedup.py:seen_global()` | cross-run exact-hash `seen_global` probe for dedup-before-screen |
| `ml/dataset.py:build_panel()` | 19-feature panel on algebra primitives + 4 sector-relative; fwd-5 labels; embargoed splits |
| `ml/sectors.py:bench_map()` | NIFTY + 6 sectoral trailing-return bench map (causal, DB-backed, {} fallback) |
| `ml/ranker.py:top_n_signals()` | family-dispatched ranker (hgb/rf/ridge); top-N signals via engine hook; pickle artifacts |
| `ml/strategies.py:quick_screen()` | ML validation (screen→dropout→stress→locked test→falsify); sealed embargo; attribution |
| `research/job.py:family_rejects()` | families compete via bandit; tiered screen (alpha→stage-1 IC→quick→full); retirement after 25 consecutive REJECTs; SPACE_EXHAUSTED at >30% dups; symbolic retired |
| `tests/test_ml_ranker.py:test_ranker_end_to_end_on_real_data()` | train→score→backtest on locked test; OOS gating; artifact round-trip |
| `tests/test_ml_dataset.py:test_embargo_split_has_gaps()` | panel integrity, causality (no peek), embargo gaps |
| `data/universe.py:import_universe()` | `import_universe[_file]` for hand-picked lists; DB-first resolve |
| `tests/test_research_ledger.py:test_ledger_resume_and_dedup()` | import, resume, hash-dedup |
| `paper/gate.py:propose_paper()` | PAPER_READY propose; **human_approved required** |
| `paper/gate.py:propose_paper()` + `paper/trader.py:report()` | proposal gate; live-CMP execution (NSE quote → Yahoo-1m, 60s cache, `live_prices` persist); whole-share floor sizing; frozen ATR, max_positions cap, bar-count hold, stale/action/settlement guards; SIGNAL preview `~N shares`; mode PAPER/LIVE; ledger + scale + settled-cash report |
| `paper/league.py:step_all()` | `step_all` (non-DEAD trees, full notional per subtree) + `league_report` rank; `log_live_fill` (floored qty); `live_vs_paper` twin divergence |
| `paper/trees.py:members()` | policy-tree registry + members; run-gated `create_tree`; `demote` splinter; `sweep_dead`; `default_tree` (newest ACTIVE); `live_strategies` |
| `paper/cli.py:portfolio()` | `trees` / `portfolio --tree [--live]` (day/holding/unreal/settled-cash + position tables w/ Status, Hold Days) / `backfill --universe/--symbols` / `next` / `promote` / `migrate` |
| `capital.yaml` + `config.py:resolve_active_tool_mode()` | capital 50000, Rs60 flat/trade, max 8 positions, Rs25000 steps; `paper_use_cmp`, `settlement_mode` (T1_EPI/T1), `retired_trees` manual override |
| `backtest/costs.py:floor_qty()` | flat Rs/trade (default) or bps fallback; realistic STT/stamp/impact breakdown; ATR vol sizing; shared `floor_qty` (whole shares, backtest + paper) |
| `data/live.py:load_cmps()` | live CMP (NSE → Yahoo-1m, 60s proc cache); `save/load_cmps` in `live_prices` for no-network portfolio |
| `tests/test_capital.py:test_engine_tracks_net_of_flat_costs()` | flat costs, config, net tracking, paper ledger |
| `tests/test_stock_analyser_smoke.py:test_smoke()` | synthetic → backtest → finding |
| `data/workflows/stock_analyser_dev.json` | subgraph for research_development (+ manual branch: manual_screen→manual_backtest→manual_review→paper_mtm→register) |
| `research/manual_screen.py:screen()` | manual chart-pattern screener P1–P5 (candidates only, human confirms); rs_pct20/weekly_pass/quality_score; `--json-out` for frontend |
| `research/manual_journal.py:main()` | journal close-out + MTM engine (next-open entry; target/invalidation/15-session exits; net46/stress92 bps, R, MAE/MFE) |
| `research/pattern_backtest.py:main()` | pre-registered P1/P5 mechanical backtest + placebo (params hash-locked; trials logged to `pattern_trials.jsonl`) |
| `research/events.py:event_study()` | event-study harness: same-symbol placebo dates, tradable mask, month-clustered t on excess-vs-placebo, per-horizon event clustering |
| `research/event_prep.py:adjusted_price_wide()` | event data hygiene: split-safe adjusted prices, artifact/corp-action-day flags, disclosure→tradable date, bulk-deal netting, verified action-table load/back-adjust |
| `research/pattern_timeline.py:main()` | precomputed pattern-event timeline for Nifty-200 (forming + triggered episodes, visibility windows) → `data/pattern_timeline.json` |
| `data/nse_bhav.py:backfill()` | NSE bhav archive → `data/bhav_copy.db` (zip + XLSX payload decode; resumable; BAD-quarantine) |
| `agent_core/server/paper_routes.py:paper_manual_scan_entry()` (manual endpoints) | `/api/paper/manual/{candidates,replay,timeline,journal,journal/close,screen}` + bhav series/symbols/summary |
| `frontend/stock_paper/` (paper.html/js, paper_data.js, paper_chart.js, paper_manual.js) | Paper League UI: League/Datasets/F&O OI tabs; 4-panel chart grid (pan/zoom/sync), ticker drawer (all tickers), candidates, replay stepper with capital/book, journal |

### Kernel / development edits

| File | Change |
|---|---|
| `kernel/simulator_registry.py:sim_patterns()` | Discovers `modules/stock_analyser` via manifest; `sim_patterns` honors absolute `codebase/...` patterns |
| `development/develop_tools.py:develop_state()` | `sim==stock_analyser` uses `StockConnector`; analyse path uses `get_signals`, skips compression |
| `development/validation_gate.py:required_level()` | `stock_analyser` path → L3 |
| `kernel/ontology/signal_types.py:SignalTypeDefinition()` | `abnormal_volume`, `momentum_burst`, `drawdown_breach`, `strategy_edge` (market) |
| `data/workflows/research_development.json` | `subgraphs` += `stock_analyser_dev.json` |

## Architecture (do not duplicate PIE)

                 PIE UNIVERSAL RESEARCH LOOP
                           │
                    Research Episode
                           │
             ┌─────────────┴─────────────┐
             │                           │
        Question Generator          Prior Knowledge
             │                           │
             └─────────────┬─────────────┘
                           ↓
                  STOCK RESEARCH ENGINE
                           │
                    LEVEL 0 SCREEN
                           │
              ┌────────────┴────────────┐
              ↓                         ↓
       SYMBOLIC DISCOVERY          ML DISCOVERY
              │                         │
              └────────────┬────────────┘
                           ↓
                 CHEAP CANDIDATE TESTS
                           ↓
                    FULL BACKTEST
                           ↓
                HARD ROBUSTNESS GATES
                           ↓
                   FALSIFICATION
                           ↓
                    LOCKED OOS
                           ↓
               ┌───────────┴───────────┐
               ↓                       ↓
           REJECTED              DISCOVERY
                                       ↓
                              PIE FINDING ENGINE
                                       ↓
                              KNOWLEDGE / PRIORS
                                       ↓
                              NEXT RESEARCH EPISODE

Stock is a **domain engine**, not a second research loop. 

## Simulator identity

- Name: `stock_analyser` (dir spelling)
- Topic: `sim_stock`
- Git pathspec: `codebase/modules/stock_analyser/**`
- Run shard: `data/units/simulations/stock_analyser/{run_id}/` (`params.yaml`, `signals.json`, `summary.json`); auto-pruned to newest 50 successful (ledger in market.db is the complete record)
- Ontology: `codebase/modules/stock_analyser/ontology.yaml`

## SQLite tables (CREATE IF NOT EXISTS on `data/market.db` — never `kernel.db`)

```
instruments(instrument_id PK, symbol, exchange, asset_type, underlying, lot_size, expiry, strike, right, active_from, active_to, meta_json)
equity_bars(instrument_id, ts, timeframe, open, high, low, close, volume, source, PRIMARY KEY(instrument_id, ts, timeframe))
option_bars(... option fields ..., PRIMARY KEY(instrument_id, ts, timeframe))
universes(name, member_id, effective_from, effective_to)
research_datasets(id, name, universe, timeframe, start_ts, end_ts, split_json)
paper_proposals(id, strategy_json, status, human_approved, created_at)
```

Indexes: `(instrument_id, ts)`, `(ts, instrument_id)`. Raw bars only — never persist indicators. OHLC rounded to paise (2 decimals) at ingest; Greeks keep full precision.

## V1 behavior

1. **Universe:** `NIFTY_200`, `OPTIONS_ELIGIBLE`, `ALL_EQUITIES`, `MY_RESEARCH_UNIVERSE`. Seed ~15 Indian symbols in YAML; 200 is a dataset size, not a code cap.
2. **Data:** CSV ingest + deterministic synthetic provider (offline). Daily history: `fetch_daily_history` — 1y split-adjusted 1D from Yahoo (`yahoo-adj`; 200 NIFTY symbols, ~50k bars in `market.db`). Live: NSE cookie-session recorder (no key, stdlib) with Yahoo chart fallback; quality gate trims the live forming bar, flags adj-mix, excludes short symbols. Upstox adapter stays a stub.
3. **Features:** LLM emits expressions, not code. 15 trailing-only ops-built features (rets, vol/volume, trend/range/position) + agent-invented algebra; ML discovers over the pool.
4. **Strategy:** universe, timeframe, features, entry (bool expr), exit (stop_atr, take_atr, max_hold), position, risk; ML = model+top_n+features+exits. No lookahead.
5. **Backtest metrics:** n, wins, losses, avg/median ret, max DD, Sharpe/Sortino, CAGR, final_equity, costs.
6. **Validation:** cost stress → param perturbation → walk-forward → hard-sealed OOS (MUTATED_AFTER_SEAL enforced) → falsification (permutation/halves/shift/LOO) on passers. Multi-objective ResearchScore ranks elites, not Sharpe alone.
7. **Research job:** families (symbolic + ML hgb/rf/ridge) compete via bandit allocator (priors + UCB, explore/exploit/validate); tiered screen (alpha gate → quick backtest → full pipeline); retirement after 25 consecutive REJECTs; ledger resume in market.db. ~16s/candidate on 200 symbols (i3).
8. **Findings:** claim, experiments, metrics, universe, timeframe, regime, confidence, status in `{HYPOTHESIS,SUPPORTED,ROBUST,REFUTED,REGIME_DEPENDENT,INSUFFICIENT_DATA,SUPERSEDED}`.
9. **Paper:** `propose_paper(..., human_approved=False)` always blocked. Live execution interface exists as raise-NotImplemented; research agent must not call it.
10. **Options:** instrument + chain models + recorder schema in V1; no options research until live history exists.

## develop_experiment contract

`params` for stock:

```
{"strategy": <Strategy dict>, "dataset": "synthetic"|"csv", "start", "end", "timeframe": "1D"|"15m"}
```

`run_id` still `run_basic` or `run_policy_<param><int>` (existing validator).

## Manual market data recording

```python
cd /home/manigupt/Hello/Agentic_Unit_PIE
conda run -n myenv python -c "
import sys; sys.path.insert(0,'codebase'); sys.path.insert(0,'.')
from modules.stock_analyser.data.recorder import Recorder
r = Recorder(index_symbols=('NIFTY','BANKNIFTY'),
             equity_symbols=('RELIANCE','TCS','INFY','HDFCBANK'),
             timeframe='15m', poll_s=180)
print(r.run_once())   # single snapshot; use r.loop() to poll till close
"
```

## Paper league CLI (from workspace root)

```bash
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py trees                    # list policy trees
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py portfolio                 # newest ACTIVE tree (cached CMP)
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py portfolio --tree T1/batch3 --live  # backfill holdings bars + fresh CMP
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py backfill                 # backfill MY_UNIVERSE_200 (200 syms, span 1mo)
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py backfill --universe NIFTY_200 --span 1y  # first-ever full fill
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py backfill --symbols RELIANCE INFY  # ad-hoc top-up
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py next                     # evenings: steps non-DEAD, sweeps flat→DEAD
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py promote --run <rid> --policy <name>  # new tree from COMPLETE run
conda run -n myenv python codebase/modules/stock_analyser/paper/cli.py migrate --from A --to B  # rotation plan
```

## Horizon-scan CLI (from workspace root; Round-3 step 2)

```bash
conda run -n myenv python codebase/modules/stock_analyser/research/horizon_cli.py scan   # cached panel, ~30s/horizon-set
conda run -n myenv python codebase/modules/stock_analyser/research/horizon_cli.py scan --horizons 5 --perms 100  # quick check
conda run -n myenv python codebase/modules/stock_analyser/research/horizon_cli.py build-panel  # ONLY when trailing bars moved on (~6 min, 92MB)
conda run -n myenv python codebase/modules/stock_analyser/research/horizon_cli.py controls  # standing regression: 6 hand factors + power (~10 min)
```

Panel cache: `codebase/utils_files/hscan_panel_200sym_2016-2026.pkl` (200 syms, 2423 dates, bars as of 2026-10-03). Do NOT rebuild after restarts — `scan` loads the cache. Rebuild only when fresh trailing bars matter. 2026-10-03 result: no horizon net-positive (h=5 real but net −49bps) → search stays parked.

## Manual chart-pattern track + data assets (2026-12-19)

Separate from the algo search above (CLOSED per `closure_memo.md` — no
validated algo edge at 46bps tariff; do not reopen by tuning).
Design: `MANUAL_STRATEGY.md`; frontend:
`batch_authoring/runs/stock_strategy_2026-12-22/FRONTEND_MANUAL_TRADING.md`.

- **Protocol (two tracks, never mixed)**: the forward journal is the ONLY
  track allowed to claim the manual strategy works (≥30 closed trades,
  net expectancy > 0). Backtests only falsify; every variant or parameter
  peeked at is a logged trial (no halo re-mining).
- **Backtest honesty rules**: confirm at close t → enter open t+1; as-of
  liquid all-EQ universe (today's N500 list = labelled survivorship
  variant); 46bps base + 92bps stress net; placebo date-shuffle and
  block-null; ≥100 occurrences before any read; exits identical to the
  journal; split/bonus windows excluded; params hashed and pre-registered
  before running.

- **Data**: `data/bhav_copy.db` — NSE daily OHLCV+delivery, all-EQ,
  2020-01-01→2026-12-18 (1,725 dates, 3,239,577 rows, 3,512 symbols);
  raw files in `data/raw_nse/`; `data/ind_nifty500list.csv` (501);
  `data/nifty200_review.txt` (200 official names — replay universe).
- **Patterns P1–P5** (base breakout / bull flag / double bottom /
  support bounce / gap continuation): detectors in
  `research/manual_screen.py` (candidates only); selection state in
  frontend Patterns tab (localStorage `pie_manual_patterns`).
- **Mechanical backtest (pre-registered, placebo-controlled)**: P1
  falsified (net46 −54bps, placebo p=1.0, n=5,097); P5 timing real
  (placebo p=0.0099, gross +42bps) but net46 ≈ −4bps ≈ zero after
  tariff (avg R 0.09). Params hash + trials log in
  `research/pattern_prereg.json` / `pattern_trials.jsonl`. Variants
  require NEW pre-registered trials — no tuning on these results.
- **Variant trials (2026-12-20)**: P5 exit variants be1r / partial-50% /
  resistance-cap move net46 from −3.8 to +3…+6bps (best: partial), still
  negative at 92bps stress; 5-session stop hurts; R≥2 entry filter does
  not rescue P1 or P5. No variant promotes anything.
- **Trial 2 (2026-12-20, merged spec)**: FAIL on every pass criterion
  (n_closed 902, net46 −30.9bps, bootstrap LB95 −64.6) — no mechanical P5
  variant clears the bar; the journal stays discretionary.
- **min_history addendum**: backtest warm-up lowered 60→20 bars and
  re-registered (old prereg preserved as `*_min60_superseded_*`). P5 moved
  −3.8→+4.8bps, but that rerun also included the corp-action guard, so the
  swing cannot be attributed to min_history alone.
- **Event-study harness** (`research/events.py:event_study()`, `research/event_prep.py:adjusted_price_wide()`):
  same-symbol placebo dates, tradable mask, month-clustered t on
  excess-vs-placebo, per-horizon clustering; split-safe adjusted prices,
  artifact/corp-action-day flags, disclosure-time→first tradable date,
  bulk-deal netting, verified action-table load/back-adjust. Built for the
  event-door preregistrations; the closing verdict is `closure_memo.md`.
- **Screener/journal hardening (2026-12-22)**: P2 `breakout_confirmed` +
  detector version on every candidate; stale/delisted symbols excluded;
  screen cache key hashes detector + filter sources; versioned
  `NO_FILL` / `REVIEW_CA` journal guards (legacy default preserved);
  verified corporate-action table back-adjusts prices; blind
  APPROVE/REJECT capture hides quality/filter verdict until the label is
  recorded; auto-replace rows can never carry a human label.
- **Journal**: `data/manual_journal.csv` via frontend Journal form
  (take/reject), close-out engine `manual_journal.py`, history/close/
  stats in frontend. Promotion rule: ≥30 closed trades net-positive.
- **Kernel record**: tested-and-failed strategies recorded as
  `kind=strategy_result` nodes in topic `sim_stock` (9 entries:
  7 closure-memo families + P1/P5 mechanical) — fetch via
  `scripts/dev/kernel_query.py --topic sim_stock --kind strategy_result`.
- **Replay**: Manual/Datasets replay stepper (2020 start session in
  `data/manual_replay.json`: BHEL/HUDCO P5, INFY P1) with ₹50,000 base
  split in thirds, Paper-League-shaped charges (book_cost formula incl.
  ₹15 DP), Book-at-close per position, pattern-event boxes fed by
  `data/pattern_timeline.json` via `/api/paper/manual/timeline`.
- **Capital model** (algo paper + manual replay mirror): base ₹50,000
  (`capital.yaml`/`config.py:load_capital()`), whole shares only,
  realistic drag above, scale steps ₹25k gated on ≥10 closed trades.

## Next

Moved to `status.md` (single task source). Keep the 15m recorder running for future intraday entries; daily remains the research timeframe.
