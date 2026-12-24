# Session formalization assessment — what graphs can carry (2026-12-19)

Question: how much of this session (kernel cognition wave, DCE build,
stock backfill+manual strategy, frontend, server restart) can be
formalized into workflow graphs so the next agent runs faster — with
room to breathe, no duplication of existing graphs, MCP calls named at
nodes, and pitfall avoidance built in?

## Verdict: ~65% formalizable, ~35% judgement (same ratio as FORM-D for Batch 11)

| Session activity | Formalizable? | Graph home |
|---|---|---|
| Kernel consultation (Savant+D recommend → merge → implement) | Mostly — the *cycle* is council-shaped; merge judgement is not | council_cycle (annotated) + handout graphs |
| Kernel fixes (F-04 repair, prune, claim-strength, metadata repair, pins stamp) | Yes — doctor-driven loop | kernel_ops (labels annotated) + handout_implementation |
| Queryable-memory slices (kernel_query, pack/validator) | Yes — handout-shaped implementation | handout_implementation (verify annotations) |
| DCE coordinator+worker build | Yes — spec-driven handout | handout_implementation (+server_smoke edge note) |
| Bhav backfill (zip/XLSX decode, gap fill) | Yes — ingest node already exists | stock_analyser_dev.ingest |
| Manual strategy loop (screen→backtest→review→journal→MTM) | **Was missing — added** | stock_analyser_dev manual branch (new nodes) |
| Pattern verdicts, design choices, merge adjudication | **No** — evidence-weighing judgement | stays prose; graphs only checkpoint artefacts |

## Changes made (extensions only, no duplicates, no new graph files)

1. **stock_analyser_dev.json** — manual branch added:
   `ingest → manual_screen → manual_backtest → manual_review → paper_mtm → register`
   (manual_screen also reachable directly from manual_review path).
   Each new node carries `actions` (exact scripts/endpoints),
   `pitfall` (the session failure it prevents) and `skip` token.
   File also gained derived `edges` (validator structure); the 5 legacy
   nodes remain minimal-schema as before (pre-existing, untouched).
2. **handout_implementation.json** — verify node: receipt-sample mode
   (probe_stamp receipts + one sampled rerun; full rerun only on sample
   failure / auth-critical); `mcp` field on recon/verify; server_smoke
   annotation on implement→verify edge. Topology unchanged.
3. **council_cycle.json** — blind_reviews action: kernel_query facets
   before prose docs; execute→close edge: receipt-sample verification.
4. **kernel_ops.json** (legacy chart format — labels only, structure
   untouched): orient node gains kernel_query census/facets hint;
   doctor node gains ageing/pins lines.

All dict-format graphs re-validated (`development.contracts`):
handout + council `valid: True`; stock manual nodes clean.

## Flexibility measures (room to breathe — by design)
- **Skip-with-reason tokens on every advisory node**
  (`manual_screen_skipped:<reason>`, `backtest_skipped:<reason>`, …):
  agents may bypass with a recorded reason — the graph records the
  deviation instead of forbidding it (same honesty pattern as
  `member_unavailable` / `UNK-not-observed` / `HUMAN-FILL` tokens).
- **Advisory vs gating split**: gating nodes remain only where safety/
  honesty is at stake (dry-run gate preview, pre-registration hash,
  admin-role restart, tariff math). Everything else annotates.
- **MCP annotations are hints, not mandates**: each node lists the
  time-saving MCP/tool calls, but shell equivalents (TOOL_CARD) remain
  legitimate with a recorded reason — prevents tool-forcing drift when
  a pack isn't exposed in the current session.
- **Success tokens stay permissive**: new stock nodes accept their
  skip tokens as `success` equivalents via skip field; engine never
  dead-ends on a skipped advisory step.
- **Judgement checkpoints, not scripts**: manual_review/pilot merge
  nodes require an artefact (journal row, verdict table) but prescribe
  no reasoning path — reading the chart IS the work.

## Pitfalls from this session → graph countermeasure
| Pitfall observed | Countermeasure now in graphs |
|---|---|
| Re-testing falsified strategies | manual_screen action: query `strategy_result` nodes first |
| Tuning backtest params after results | manual_backtest: preregister hash gate + trials log (graph action) |
| Double-verification token sink | receipt-sample in handout verify + council close edge |
| Ad-hoc SQL probes instead of facet tools | kernel_ops orient label + council blind_reviews action |
| Server-restart archaeology (ps/ss/curl loops) | server_smoke edge annotation on handout implement→verify |
| Silent gate failures (except:pass) | kernel_ops doctor node: gate_error must surface (loudness rule) |
| Dropdown-style silent caps (200-of-3512) | doctor/census counts reconcile totals (kernel_query header counts) |

## What deliberately stayed prose
Consultation synthesis (agree/disagree per claim), pattern chart
reading, verdict adjudication, and design trade-offs. Graphs
checkpoint their artefacts; they do not script the thinking —
consistent with the standing rule that LLMs think inside workflows
while engines enforce transitions.
