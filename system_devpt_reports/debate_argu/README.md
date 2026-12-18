# ArguGod Debate Engine (Level 1)

> Code: `$PIE_ROOT/codebase/modules/argu_god/` + bridge `modules/argu_god/engine/debate.py:debate_step()` · Topic data is owned by `engine/topic_store.py` (SQLite canonical, exported by the kernel — see `kernel/README.md`).
> **Level-2 files (same dir, still live):** `roadmap.md` (unimplemented only), `status.md` (next task + recent changes).
> This doc **corrects** three contradictions found between the old debate README and the kernel manual (DBT-01/02/03); items marked ❓ still need a coding-agent answer. Facts below were re-checked against code on 2026-10-25 — the old README's file list (Jul 17) was stale.

## 1. Role

ArguGod is the **epistemic validation engine** and human-belief tracker: contradiction detection, counter-argument generation, hypothesis testing, evidence comparison, uncertainty analysis, belief tracking, perspective exploration, simulation of alternative viewpoints. System evolution: `Static knowledge → Interactive debate → Belief tracking → Adaptive intelligence → Recursive epistemic intelligence`.

**Constraints:** **3 predefined options per question + always a custom-text option added by the frontend** (= 4 total); break complex reasoning into steps; **never overwrite user history**; keep **LLM knowledge separate from human beliefs**. Currently single-user (`local_user`).

## 2. Code map

| Path | Purpose |
|---|---|
| `modules/argu_god/main.py:compile_topic()` | FastAPI app: `/`, `/ws`, `/api/topics`, `/api/graph`, `/api/compile/{topic}`, `/api/mindmap` |
| `modules/argu_god/engine/loop.py:load_graph()` | argument graph loading + next-argument selection (`load_graph`, `get_next_argument`) |
| `modules/argu_god/engine/debate.py:_populate_semantic_memory()` | the loop itself — `debate_step` (prepare/wait phases), `debate_expand`, `export_topic`, `import_topic`, `_populate_semantic_memory` |
| `modules/argu_god/engine/debate_helpers.py:_check_novelty()` | extracted knowledge-check / novelty-check / write-back helpers |
| `modules/argu_god/engine/storage.py:load_state()` | state + belief persistence (`interaction_log.json`, `belief_state.json`) |
| `modules/argu_god/engine/topic_store.py:export_graph()` | **single writer/reader of topic data** (SQLite canonical; `export_graph` writes the derived `graph.json` view) |
| `modules/argu_god/engine/expand.py:expand_topic()` | `expand_topic` — add nodes/edges through `topic_store` (strict duplicate-error contract) |
| `modules/argu_god/engine/dedup.py:cosine_similarity()` | duplicate detection for proposed nodes |
| `modules/argu_god/engine/retriever.py:get_best_counter()` | counter-argument retrieval (vector/semantic) |
| `modules/argu_god/engine/vector_store.py:embed()` | ChromaDB (`all-MiniLM-L6-v2`) argument embeddings |
| `modules/argu_god/llm_compiler.py:compile_topic_llm()` | topic compiler — `compile_topic_llm`, `generate_llm_question`, and `compile_topic_to_store` (LLM proposes → `build_batch_spec` → `topic_store` add-node/add-edge, contradiction gate enforced; DBT-04) |
| `modules/argu_god/engine/debate.py:debate_step()` | thin bridge (`agent_core/tools/debate_ops` re-export) exposing `debate_step` as a tool |
| `modules/argu_god/engine/expand.py:expand_topic()` | thin bridge (`agent_core/tools/expand_ops` re-export) exposing `expand_topic` as a tool (graph expansion, not a CLI) |
| `modules/argu_god/debate_agent.py:emit_belief_signal()` | `emit_belief_signal` / `emit_confidence_signal` / `emit_contradiction_signal` — the kernel bridge, relocated here (the old kernel bridge module was deleted) |
| — | `engine/analyzer` was **deleted** (dead code); contradiction detection now runs through the kernel's generalized detector (`kernel/patterns/contradiction_detector.py:detect_contradictions_for_beliefs()`, `detect_contradictions_for_beliefs`) plus the edge check inside `debate_step` |
| `prompt_fragments/debate_playbook.md` | the `CAT_DEBATE` playbook injected with the debate tools |
| `data/topics/<topic>/` | canonical topic store (`theism_atheism`, `popu_sim`, `sim_stock`, `project_history`, `controlworks_*`) |
| `data/mindmaps/local_user/` | beliefs, state, sessions (`belief_state.json`, `interaction_log.json`, `sessions/`); mindmap layer is largely a schema stub |

> `engine/question_builder.py` is a one-line deprecation stub — `build_structured_question` no longer exists. Question shape is built by `debate.py::_build_debate_question`.

## 3. Interaction (`/argu explore <topic>`; topic is required)

```
/argu explore → ws_handler routes through the agent loop with a debate-moderator instruction
 → LLM calls debate_step(raw_input) with {"topic": …} — ONE tool call per iteration
 → prepare phase: pick next argument, create _pending[session_id] with threading.Event, return question (non-blocking)
 → engine yields {"type":"question"} → ws_handler relays to frontend → user answers
 → resolve_all_questions unblocks the Event → wait phase: map choice→stance+confidence, update beliefs, detect contradictions
 → returns a JSON string with {choice, stance, contradictions, next_argument, done, …}
 → LLM adds conversational framing and calls debate_step again until done:true → wraps up with a summary
```

Two-phase execution is transparent to the LLM: `prepare_only=True` picks the argument and returns the question; `complete_only=True` (or a plain call) blocks on the Event and processes the answer. Reuses `question_ops._pending` + `resolve_all_questions`/`cancel_questions` (no new question transport). Works from one topic store: `debate_step` errors with `Topic not found` when the topic has no graph.

| Option | Meaning | Confidence |
|---|---|---|
| Agree | accept argument | 0.7 |
| Counter | disagree | 0.7 |
| Explore | unsure/curious | 0.5 |
| Custom | typed response (frontend-added) | 0.6 |

**Zero LLM calls to generate questions** while the graph lasts; when it is exhausted the caller may pass `llm_generated` (LLM-proposed next argument + evidence) and the compiler's `generate_llm_question` can produce one. Free-text answers are accepted and go through knowledge check → novelty check → write-back with provenance.

**Argument selection:** prioritize arguments the user disagrees/is neutral on → untested → never repeat; fetch a semantic counter from the vector DB if available. **Belief model per argument:** `{stance: agree|disagree|neutral|custom, confidence 0–1, history[], last_updated}`. **Session persistence:** state and beliefs are saved after each answer to `data/mindmaps/local_user/interaction_log.json` and `belief_state.json` (`storage.py`). Session IDs live only in the in-flight `_pending` map, not on disk; resume via `seen_arguments` in state.

**Contradiction detection:** agreement with two arguments linked by a contradicting edge, e.g.
```
⚠️ Potential contradiction detected:
- You agreed with both: Argument A AND Argument B
```
The legacy `refutes` relation is aliased to the kernel vocabulary `{contradicts, requires, supports, supersedes}` on write and on load via `engine/relation_vocab.normalize_relation`; the LLM compiler now asks for `contradicts` directly (DBT-03, pinned by `tests/test_debate_contract.py`).

## 4. Kernel integration

Every response emits `belief_shift`, `confidence_change`, `contradiction_detected` via `modules/argu_god/debate_agent.py:emit_belief_signal()` → `signal_engine` persists to episodic memory → `belief_signal_handler` stores in working memory, detects patterns, emits `pattern_detected` → retrievable with `kernel_retrieve(query="argument belief", limit=5)`. Working memory after a session holds belief shifts per argument, confidence changes, contradictions, session metadata.

## 5. Status

| Capability | Status |
|---|---|
| Argument navigation (`debate_step`) | ✅ |
| 3 predefined options + frontend custom | ✅ |
| Belief tracking (stance + confidence) | ✅ |
| Contradiction detection | ✅ (`refutes` aliased to `contradicts`) |
| Kernel signal emission, session persistence, hypothesis engine | ✅ (bridge now `modules/argu_god/debate_agent.py:emit_belief_signal()`) |
| Vector counter-arguments (ChromaDB) | ✅ |
| Topic expansion (`expand_topic` + `expand_ops`) | ✅ |
| LLM topic compiler (`llm_compiler.py:compile_topic_to_store()`) | ✅ `compile_topic_to_store()` feeds the engine batch + gate |
| Per-user belief stores | ✅ `PIE_DEBATE_USER` selects `data/mindmaps/<user>/` (mindmap layer itself remains a stub) |

## 6. External paths & hazards (verify — docs conflict)

| Hazard | Detail | ID |
|---|---|---|
| Topic editing | **Never hand-edit `graph.json`** — it is a derived view rewritten by `write_export`. Add topics with `scripts/kernel/topic_ops.py:main() add-node` / `batch`, or `expand_topic` | DBT-01 |
| Data-path drift between docs | live paths are `data/topics/…` and `data/mindmaps/local_user/…`; the old README's `modules/argu_god/{topics,mindmaps}` no longer exist | DBT-02 |
| Relation vocabulary | kernel vocabulary `{contradicts, requires, supports, supersedes}`; `refutes` is aliased on write/load, legacy relations survive only in backfilled data | DBT-03 |
| ~~CWD-relative vector store~~ | **Resolved (DBT-05):** `engine/vector_store._persist_dir()` resolves an absolute path from `CHROMA_DB_PATH` (default `data/chroma_db`), independent of CWD | DBT-05 |
| ~~`sys.path` mutation~~ | **Resolved (DBT-06):** `debate_agent` lives in `modules/argu_god/`; internal `argu_god.engine.*` imports are package-relative; no debate-specific `sys.path` edits remain | DBT-06 |
| Cross-module imports | `modules/argu_god/debate_agent.py:emit_belief_signal()` imports `kernel.extractors.signal_extractor` (which emits the signals); `retriever` imports `argu_god.engine.vector_store`; bridges import `modules.argu_god.engine.*` and `agent_core.tools.question_ops._pending` | — |

[LOOPHOLE DBT-01 · S1] ~~Old README says create `graph.json` by hand~~ — **resolved**: `topic_store` is the single writer, `graph.json` is a derived view. Documented above. [/LOOPHOLE]
[LOOPHOLE DBT-02 · S2] ~~If writers and readers disagree on paths, detection silently never fires~~ — **resolved**: `engine/storage.live_paths()` reports the live paths; `tests/test_debate_contract.py` asserts they match `topic_store.BELIEF_PATH`/`TOPICS_DIR`. [/LOOPHOLE]
[SUGGESTION DBT-03res · P1] ~~Add a regression test pinning `refutes → contradicts`~~ — **done** in `tests/test_debate_contract.py`. [/SUGGESTION]
[LOOPHOLE DBT-05 · S1] ~~CWD-relative vector store~~ — **resolved**: `vector_store._persist_dir()` returns an absolute path from `CHROMA_DB_PATH` (default `data/chroma_db`). [/LOOPHOLE]
[SUGGESTION DBT-06 · P3] ~~sys.path hacks~~ — **resolved**: implementation moved into the package; no debate-specific path mutation. (Editable install remains optional.) [/SUGGESTION]
[SUGGESTION DBT-07 · P3] ~~Fixed confidence / single user~~ — **resolved**: `PIE_DEBATE_CONF_*` env overrides for choice confidences and `PIE_DEBATE_USER` selects `data/mindmaps/<user>/`; defaults unchanged. [/SUGGESTION]
[SUGGESTION DBT-08 · P2] ~~Decide challenge integration~~ — **decision: keep independent**. `economy/challenge.py` stays a pure adapter (no ArguGod imports, no persistence); rationale recorded in its docstring. [/SUGGESTION]
Live paths: `cd $PIE_ROOT/codebase && conda run -n myenv python -c "from modules.argu_god.engine.storage import live_paths; print(live_paths())"`; asserted against the topic store in `tests/test_debate_contract.py`.

## 7. Loopholes closed (register IDs)

| ID | Evidence |
|---|---|
| DBT-01 | live README documents `topic_ops.py:main() add-node/batch`; `graph.json` is a derived view |
| DBT-02 | `engine/storage.live_paths()` asserted against `topic_store` in `tests/test_debate_contract.py:DebateContractTest()` |
| DBT-03 | `engine/relation_vocab.normalize_relation` maps `refutes → contradicts` at every write |
| DBT-04 | `llm_compiler.compile_topic_to_store()` feeds the engine batch + contradiction gate |
| DBT-05 | `engine/vector_store._persist_dir()` absolute from `CHROMA_DB_PATH` |
| DBT-06 | `debate_agent` moved into `modules/argu_god`; no debate-specific `sys.path` edits |
| DBT-07 | `PIE_DEBATE_USER` + `PIE_DEBATE_CONF_*` env keys; defaults unchanged |
| DBT-08 | `economy/challenge.py:challenge()` stays an independent pure adapter (decision in its docstring) |

## 8. Run

```bash
conda run -n myenv python server.py
# Frontend: /agent page → send "/argu explore theism_atheism"
```

## 9. Roadmap hand-off (detail lives in `roadmap.md` / `status.md`)

`roadmap.md` remains the single plan of record for this module; the table below is the direction-session summary. Shipped items were moved out of it rather than copied forward.

| Item | Status | Note |
|---|---|---|
| Topic expansion tool | ✅ shipped | `expand_topic` + `expand_ops` (the old `/argu add-topic` CLI is not what got built) |
| LLM-generated question batching when `graph.json` is exhausted | 🟡 partial | `generate_llm_question` + `llm_generated` param exist; batching/quality unproven |
| Circular dependency fix: `question_ops._pending` | ⬜ open | blocks a `debate_step` integration test (`status.md` blocker) |
| Multi-person debate with user/perspective tracking | ⬜ later | plus debate analytics (session stats, belief changes), argument quality scoring by evidence strength |
| Export belief graph as JSON | 🟡 partial | `export_topic` exports the topic graph; belief-graph export still open |
| Recursive counterarguments (counter-counterarguments) | ⛔ rejected | complexity too high for current scope |

**Doc reconciliation:** `status.md` (2026-08-16) is newer than both READMEs and is the source of the file-relocation/compiler facts kept above; its "Known Gaps" still list `/argu add-topic` and the broken `llm_compiler` — both stale (DOC-03).
