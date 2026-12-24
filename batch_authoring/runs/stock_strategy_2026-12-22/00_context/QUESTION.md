# Stock strategy improvement — question delta for Claude (H)

Paste order: (1) `batch_authoring/COMMON_INSTRUCTION.md` in full — it applies
to this turn (labels, blind rule, output budget, verdict vocabulary, end
marker). (2) This delta. Attach ONLY
`00_context/PIE-CTX-STKQ-903FA72B0E.md` (same corpus for every member).

Role delta: `Role: COUNCIL ADVISOR (H). Strategy improvement + other
improvements for stock_analyser only. End: TURN COMPLETE H`

## Deliverables (this delta only; format per COMMON)

1. **Strategy improvements, ranked S1, S2…** Each: falsifiable hypothesis;
   exact change (pattern P#, gate, entry/exit/target/cost or portfolio rule);
   annexed file(s) touched; COMPLETE new preregistration draft — population,
   next-open actual entry, 46bps primary / 92bps stress, primary metric +
   pass threshold, minimum n, placebo/selection/timing tests, stop rule.
   Prefer the manual track's claimed advantages (human selection, ≥8%
   targets, invalidation exits) or the untested event door (`events.py`)
   over re-tuning dead knobs.
2. **Other improvements, ranked O1, O2…** correctness/parity (Python↔JS
   filter mirror, server scan), data hygiene (adj-mix split display,
   `artifact_days` exclusion), journal/screening workflow, dead-code/doc
   cleanup (incl. verdict on the moved `PlanFixes3.md`), test gaps. Each:
   files by exact name, change, risk if ignored, effort class.
3. **Top-3 files to send next** from the CONTEXT name-only manifest, exact
   names, one line each on the decision they would change.

## Stock hard constraints (in addition to COMMON)

- OHLCV+delivery+OI long-book search is CLOSED (annexed closure memo): no
  reopening, sweeps, or ML rescues on the same inputs.
- Locked preregistrations are never retuned in place (base/variants min20,
  pattern trial2, `filter-actual-entry-v1`, `filter-gaprisk-v3`): every
  change is a NEW preregistration written before touching data.
- Filter gates are trap-avoidance/selectivity, NOT validated expectancy:
  never cite PASS/reject cohorts, shadow associations, or PASS rates as
  edge evidence; gate cohorts overlap (multi-label); today's symbol list
  on history = survivorship caveat. No promotion on backtest/shadow alone:
  forward journal needs ≥30 closed trades, net expectancy >0.
- Bulk/insider forward accumulation has NOT started (script built, never
  run; no `data/raw_nse_events/`, no `bulk_trial_prereg.json` on disk).
  If you propose starting it, give exact first steps + pass rule.
