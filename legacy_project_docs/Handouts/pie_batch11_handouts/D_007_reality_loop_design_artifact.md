---
AC-C04: OPEN
---

### Purpose

Define a design-only, deterministic, sink-only reality-loop fixture for Packet B
(`D_007_reality_loop_design.md` Tasks 1–7): synthetic source observation →
single-SQLite Kernel persistence → Kernel retrieval → one decision artifact,
with negative control and D2/D8/freeze compliance. **Design only; no
implementation is authorized.** All interfaces below are read-only code
observations; no file was implemented, no store written, and no git command
run.

### Fixture source input (deterministic synthetic observation spec + its hash/how computed; what a "new kernel fact" looks like, concretely)

Fixture input record `D007-SYN-001` is a local JSON object (no external
source, no live FireFlow, no money/DSAR/personal data):
`{"fixture_id":"D007-SYN-001","variable":"materials_recycling","value":0.12,"unit":"share","truth":"synthetic_fixture","source":"fixture://d007/syn-001","horizon_years":50,"scenario":"growth identity","observation_engine":"fixture_local"}`.

Canonical bytes for hashing: UTF-8 of
`json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`;
fixture hash recorded as `HASH(recorded, D_007 fixture_input_canonical_json)`
and computed with standard SHA-256 (method named here; digest value is
UNK-not-observed(implementation not run)). Exact hash must be recorded in the
implementation evidence before any persistence write. No bare digest prefixes
are used.

**"New kernel fact" concretely:** one `semantic_nodes` row/node with
`node_id="D007-SYN-FACT-001"`, `node_type="observation"`, title
`"D007 synthetic materials_recycling observation"`, content carrying the
canonical record text, concepts `["materials_recycling","reality_loop_fixture"]`,
tags `["D007","synthetic","sink_only"]`, and `metadata` containing the record
plus `{"observation":{"variable":"materials_recycling","value":0.12,"unit":"share",
"truth":"synthetic_fixture","simulator":"popula_dyn","source":"fixture://d007/syn-001",
"fixture_hash":"HASH(recorded, D_007 fixture_input_canonical_json)"}}`.
This is a synthetic fixture fact, never an observed scientific row and never a
replacement for ledger evidence.

### Persistence write path (exact store/table/function names from KernelDB; single SQLite only)

Single store: `codebase/kernel/persistence/db.py` `DB_PATH = DATA_ROOT /
"kernel.db"` (the workspace `data/kernel.db`, per `D_007_reality_loop_design.md`
Task 2). No second SQLite or side store.

Write path (existing interfaces only): `KernelDB.save_semantic_node(...)`
(`codebase/kernel/persistence/db.py`, `KernelDB` lines 338–376) executes
`INSERT OR REPLACE INTO semantic_nodes` with columns `node_id, node_type,
title, content, concepts_json, tags_json, importance, confidence, created_at,
updated_at, topic_id, embedding, metadata_json`, then `self.conn.commit()`.
Table `semantic_nodes` is declared in `SCHEMA_SQL` (`codebase/kernel/persistence/db.py`).
Connection path: `KernelDB.conn` (sqlite3 WAL, foreign_keys on; `db.py` lines
220–232); read-only inspection uses `KernelDB.ro_conn` (lines 235–250). The
**Canonical write path (IMP-D52, pre-registered):**
`semantic_memory.add_node(node)` (`codebase/kernel/memory/semantic_memory.py`,
`SemanticMemory.add_node`), which calls
`memory_engine.save_object(memory_type="semantic", object_id=node.node_id,
data=node.to_dict())` (`codebase/kernel/memory/memory_engine.py`), and
`MemoryEngine._persist_structured` routes `memory_type="semantic"` to
`self.db.save_semantic_node(...)`. This registers the node in-memory AND
persists it, so retrieval sees it without hydration. Direct
`KernelDB.save_semantic_node` alone is FORBIDDEN as the write path (DB-only;
invisible to retrieval until `load_node_from_disk`). Idempotence (mandatory
pre-check): assert `node_id` absent from `semantic_memory.nodes` /
`search_by_type` index before add; duplicate → abort, never overwrite.
`load_node_from_disk` is used ONLY for the cross-process verification step
(fresh process loads from disk and retrieves), never as ad-hoc hydration.
No schema change is required. No `logs` or other table is required.

**Node-type acceptance (IMP-D53, resolved):** `SemanticNode.node_type` is a
free-form `str` dataclass field (`codebase/kernel/memory/semantic_memory.py`
lines 18–34); `memory_engine` defaults missing type to `"generic"` with no
whitelist validation found in the handlers checked. The
`metadata.observation` dict convention already exists in-tree
(`codebase/kernel/compression_engine.py` reads
`n.metadata.get("observation", {})`). `"observation"` is therefore accepted
as designed; the implementation pre-check still re-verifies
`add_node` + `search_by_type("observation")` roundtrip in scratch before
any fixture write.

### Kernel retrieval path (exact retrieval_engine call name + signature + what it returns)

Call: `retrieval_engine.search(query: str, limit: int = 10, simulator:
Optional[str] = None, include_historical: bool = False) ->
List[RetrievalResult]` (`codebase/kernel/retrieval/retrieval_engine.py`,
`RetrievalEngine.search`, lines 102–149; module singleton
`retrieval_engine`, line 525). For a specific path:
`retrieval_engine.search_semantic_memory(query: str, limit: int = 10,
simulator: Optional[str] = None, include_historical: bool = False) ->
List[RetrievalResult]` (lines 162–213).

It iterates `semantic_memory.nodes.values()` (line 171), applies
`_valid_for_retrieval(node, simulator, include_historical)` (lines 72–99),
scores text overlap with `_calculate_text_score` (lines 462–488), multiplies by
`node.importance * node.confidence` (lines 186–189), then returns
`List[RetrievalResult]` sorted by descending score, sliced to `limit`.
Each `RetrievalResult` has `item_id`, `item_type`, `score`, `content`,
`metadata` and `to_dict()` (lines 36–63); for semantic nodes `content` is
`node.to_dict()` and `metadata` carries `node_type`, `simulator`, `n`,
`min_support`. Because retrieval reads `semantic_memory.nodes` (in-memory, not
SQL directly), a persisted row must be hydrated with
`semantic_memory.load_node_from_disk(node_id)` (`codebase/kernel/memory/semantic_memory.py`,
lines 394–410, which calls `memory_engine.load_object(memory_type="semantic",
object_id=node_id)` then `add_node(persist=False)`) or via an approved process
restart loader before retrieval can see it. Fixture query:
`retrieval_engine.search("D007-SYN-FACT-001 synthetic materials_recycling
observation", limit=5, simulator="popula_dyn", include_historical=False)`.
Expected result: the `D007-SYN-FACT-001` `RetrievalResult` with positive score
and `metadata["node_type"] == "observation"`. **Pinned scoring (IMP-D54):**
fixture node `importance=1.0`, `confidence=1.0` pinned at creation; query
string exactly as above; assertion = returned `item_id` equals
`D007-SYN-FACT-001` at rank 1 with `score > 0` (exact score not frozen —
corpus-dependent — but recorded verbatim in `D007_DECISION.json`).

### Decision artifact (exact emitted artifact + consumer)

One JSON decision record per fixture run, `D007_DECISION.json`, written as an
evidence report (not a store): fields `fixture_id`, `fixture_hash`,
`retrieved_node_id`, `retrieval_score`, `fact_variable`,
`fact_value`, `fact_unit`, `fact_truth`, `ledger_row`, `required_100x`,
`comparison`, `decision`, `negative_control`, `timestamp`,
`implementer`, `approver`. Expected content: `fact_value=0.12`,
`fact_truth="synthetic_fixture"`, `ledger_row="R-05"`, `required_100x=0.998`
from `data/reports/must_be_true_ledger.json` `rows[id="R-05"].required["100x"]`,
`comparison="synthetic_fact_below_required"`, `decision="FIXTURE_LOOP_OBSERVED_SYNTHETIC"`
(not a scientific pass/fail). Consumer: the human operator/council review of
Packet B implementation evidence plus `HUMAN-FILL(fixture-decision-consumer)`;
an automated downstream consumer is UNK-not-observed(not named in read
sources). The artifact never mutates the ledger or reconciliation files.

### Negative control (named control input + expected discriminator output)

Named control input `D007-NEG-SIM-001`: same content/title/value template as
`D007-SYN-001`, saved as `node_id="D007-NEG-SIM-001"` with
`metadata.observation.simulator="control_engine"` and tag `negative_control`.
Expected discriminator output: with
`retrieval_engine.search("synthetic materials_recycling observation",
simulator="popula_dyn", include_historical=False)`, the fixture node
`D007-SYN-FACT-001` is returned and `D007-NEG-SIM-001` is excluded by
`_valid_for_retrieval` (simulator mismatch, `retrieval_engine.py` lines 72–99);
with `simulator="control_engine"` only the control is returned. A query
containing absent term `D007-NO-SUCH-FACT` must return `[]` (score <= 0). If the
control appears in the `popula_dyn` result or the control query returns the
fixture node, the negative control fails (non-compliant). Missing
`simulator`/`validity` metadata on either node also fails this control because
filtering would not discriminate. Implementation must record both result IDs
and pass/fail in `D007_DECISION.json`.

**Discrimination framing (IMP-D60, corrected after D_009 execution):** the
control property is *discrimination*, not corpus-wide exclusivity —
un-simulated corpus nodes (no `observation.simulator`) legitimately pass
`_valid_for_retrieval` and may also return. Pass condition: fixture node
present AND control absent under `popula_dyn` query; control present AND
fixture absent under `control_engine` query; absent-term query empty.

**Extended assertions (IMP-D55):** the decision record must assert
`fact_truth=="synthetic_fixture"`; ledger + reconciliation file sha256
recorded before/after the run and asserted unchanged; post-run cleanup
deletes BOTH fixture and control node IDs from the same `semantic_nodes`
store (scratch rows only), with deletion evidence (post-delete lookup
returns no rows) recorded in the implementation evidence.

### Compliance checklist (D2 sink / D8 mechanism freeze / freeze paths / no second store — pass-flag per item with citations; flag ANY step needing frozen path or ORG-D-gated store)

| Item | Required state | Status / flag | Citation |
|---|---|---|---|
| D2 sink | Synthetic/local only; no live FireFlow, outreach, money, DSAR/personal data | PASS (design) — fixture input is synthetic local JSON only | `D_007_reality_loop_design.md` Scope; `D_003_decision_packets.md` Packet B Scope in/out |
| D8 mechanism freeze | No engine/mechanism/threshold edits | PASS (design) — fixture only writes an observation row; no mechanism parameters changed | `D_007_reality_loop_design.md` Scope; `D_003_decision_packets.md` Packet B Scope |
| Frozen paths (`popula_dyn`, `ext`, `digital_twins`) | Untouched; no step needs a frozen path | PASS (design) — no write/read symbol under those paths is touched; persistence is `data/kernel.db` | `D_003_decision_packets.md` Packet B Out; `codebase/kernel/persistence/db.py` `DB_PATH` |
| No second store | Single SQLite `data/kernel.db` via `KernelDB` | PASS (design) — `semantic_nodes` only; decision JSON is evidence output, not a store | `codebase/kernel/persistence/db.py` `DB_PATH`, `SCHEMA_SQL`, `KernelDB.save_semantic_node` |
| Kernel schema/persistence change | Existing `semantic_nodes` schema sufficient | PASS (design) — no migration/new column | `codebase/kernel/persistence/db.py` `SCHEMA_SQL` rows 49–63 |
| ORG-D-gated store | None touched | PASS (design) — no new coordinator/planner/store; flag: any implementation requiring new schema, new store, or edits under `codebase/kernel/**` needs separate high-risk approval with two independent reviewers + human approval | `D_003_decision_packets.md` Packet B Authorization; `G_ARCH_REVIEW.md` §1 Constraint 4 as cited there |
| Retrieval hydration | Persisted node visible to `retrieval_engine` | FLAG (implementation detail) — `search_semantic_memory` reads in-memory `semantic_memory.nodes`; use existing `load_node_from_disk` only; no code edit authorized here | `codebase/kernel/retrieval/retrieval_engine.py` `search_semantic_memory`; `codebase/kernel/memory/semantic_memory.py` `load_node_from_disk` |

No step in this design needs a frozen `popula_dyn`/`ext`/`digital_twins` path
or an ORG-D-gated store. Any requested kernel code or schema edit is flagged
as needing separate approval; the design does not authorize it.

### Scoreable requireds (from ledger: which requireds a surfaced fact could score against; NOT AVAILABLE ones excluded with reason; if none scoreable, say so plainly)

From `data/reports/must_be_true_ledger.json` `rows`, non-null required values
exist only on:

- `R-05` (`materials_recycling`, status `DERIVED`, required 100x `0.998`, 1000x
  `null`) — **direct match** for fixture variable `materials_recycling`; a fact
  carrying value/unit/horizon can be compared structurally.
- `R-06` (`materials_circularity_given_observed_dematerialization`, `DERIVED`,
  100x `0.9243806620201708`, 1000x `0.992438066202017`).
- `R-01` (`output_growth_pace`, `DERIVED`, 100x `0.09647819614318509`, 1000x
  `0.14815362149688283`).
- `R-02` (`tfp_growth`, `DERIVED`, 100x `0.042252402799693146`, 1000x
  `0.06887274242293959`).
- `R-03` (`investment_share`, `DERIVED`, 100x `0.5256702182365848`, 1000x
  `0.7195039253834652`).
- `R-04` (`learning_rate`, `DERIVED`, 100x `0.43794768651131877`, 1000x
  `0.46487383654262326`).
- `R-07` (`materials_intensity_decline`, `DERIVED`, 100x
  `0.09647819614318509`, 1000x `0.14815362149688283`).
- `R-08` (`energy_intensity_decline`, `DERIVED`, 100x
  `0.09647819614318509`, 1000x `0.14815362149688283`).
- `R-09` (`substitution_sigma`, status `UNSOURCED`, 100x `0.941`, 1000x `null`).

Honesty qualification: the fixture fact is `truth="synthetic_fixture"`, so it
can score **mechanically** against the matching ledger variable but must never
be recorded as observed/sourced evidence or used to close an `UNSOURCED` gap.
`R-10`, `R-11`, and `R-12` are **NOT AVAILABLE** and excluded: their
`rows[].required` values are `null` for both targets and their `run_needed`
fields state that a reaching envelope must be restored first (see
`data/reports/must_be_true_ledger.json` rows R-10/R-11/R-12; `R-10` notes no
artefact states a required demographic value). No existing automated
fact-to-ledger scoring function is named in read sources:
UNK-not-observed(no scoring interface read); scoreability is manual/structural
against the cited ledger rows only until separate implementation approval.

### Falsification target (what implemented-fixture outcome proves B works — a scoreable new fact; what proves B blocked — frozen/gated dependency or unscoreability)

**Proves B works:** a separately approved, implemented sink-only fixture writes
`D007-SYN-FACT-001` to `data/kernel.db` `semantic_nodes` via
`KernelDB.save_semantic_node`, retrieves it via `retrieval_engine.search`
(`simulator="popula_dyn"`) with the negative control excluded, emits
`D007_DECISION.json`, and records a synthetic fact compare-able to an
unaffected existing ledger required (`R-05` above), with no frozen path or
ORG-D-gated store touched and D2/D8/freeze intact. This proves loop mechanics
and scoreability, not scientific validation of the H10 envelope.

**Proves B blocked:** implementation cannot persist/retrieve without editing a
frozen path (`codebase/modules/simulators/popula_dyn/`, `ext`,
`digital_twins`) or an ORG-D-gated/second store; or the emitted fact is
unscoreable because retrieval returns no matching node, its variable/unit has
no non-null ledger required, or the only matching rows are `R-10`/`R-11`/`R-12`
(`NOT AVAILABLE`). In that case diagnostic-first wins (`D_003_decision_packets.md`
Packet B Settling evidence).

### No-implementation statement (design only; implementation needs separate approval; freeze/D8/D2 retained)

**No implementation.** This authoring turn made no code, store, schema, fixture
row, or decision-artifact change; no service/timer was enabled; no git command
was run. Only this design artifact was created. Implementation of any write,
hydration, or decision emission requires separate human approval recorded after
this design (`D_003_decision_packets.md` Packet B Authorization; `D_007` status:
design authorized, implementation NOT authorized). Freeze/D8/D2 boundaries
remain **RETAINED**; `AC-C04` remains **OPEN**; `R-10`/`R-11`/`R-12` remain
`NOT AVAILABLE`. Recorded freeze/manifest hash equality for this turn is
`HASH(recorded, coordinator-manifest-snapshot)` (author-side measurement:
UNK-not-measured-by-author). `HUMAN-FILL(design-reviewer-approval)` required
before implementation.

TURN COMPLETE D-007-DESIGN
