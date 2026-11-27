# Debate Module — Development Roadmap
_Not verified. Never cite as working. See README §8 for shipped items._
Feature items below come from `system_devpt_reports/FeatureIdeas.md` (three chat responses). They are proposals, not capabilities.

## Current State (2026-11-24; re-verify against code)
- `debate_step` composite tool drives a single-user loop; questions come from topic graphs (zero LLM cost while they last).
- Belief tracking, edge-based contradiction detection, kernel signals, ChromaDB counter-argument retrieval, session resume.
- Topics seeded in `data/topics/`: `theism_atheism`, `popu_sim`, `sim_stock`, `project_history`, `controlworks_arcade_games`, `controlworks_policy_playbook`, `controlworks_rocket`. No `fireflow` topic yet.
- Contradiction detection uses `contradicts` edges in `kernel/patterns/contradiction_detector.py`; no structured claims or NLI judge.
- One-question transport via `question_ops._pending` + `threading.Event`; beliefs live under `data/mindmaps/local_user/`.

## Phase A — Contradiction engine (FeatureIdeas chat 1)
- [ ] Normalize claims into `(subject, predicate, object, polarity)` and store as indexed SQL columns, so paraphrases map to one canonical form.
- [ ] Two-stage retrieval: indexed subject/topic pulls 5–20 candidates; vector index is recall only, never the verdict.
- [ ] Add an NLI judge (e.g. DeBERTa/MNLI-style) on the shortlist → contradiction / entailment / neutral, milliseconds per pair.
- [ ] Keep embeddings out of the contradiction decision path (high similarity ≠ contradiction).

## Phase B — Multi-user rooms (chats 2 & 3)
- [ ] Add `user_id` and `room_id` to beliefs/sessions; sign the agent in as a user of the existing FireFlow rooms (no Slack clone).
- [ ] Cross-user contradiction check: user A's claim vs user B's claim. Current edge check only fires when one user agreed with both endpoints.
- [ ] WAL mode + single-writer queue for the topic store before multiple writers (open item KRN-04).
- [ ] Replace `_pending` / `threading.Event` with a room message stream; handle superseded messages and concurrent turn-taking.
- [ ] Seed a `fireflow` topic; reuse `project_history`, `popu_sim`, `sim_stock`, `controlworks_*` for codebase and sim-twin debates.
- [ ] Add a separate "meta" topic for debating the debate engine itself.

## Phase C — Agent conduct and bounded recursion (chats 2 & 3)
- [ ] Interrupt policy: speak only on (1) detected contradiction, (2) load-bearing claim with no evidence, (3) direct mention. Tune from real use.
- [ ] Intent detection first — questions, jokes, sarcasm and hedges ("maybe X?") must not be stored as claims.
- [ ] Separate a revision / change of mind from a contradiction; require same thing, context and time.
- [ ] Bounded recursion: claim → counter → rebuttal to depth 2–3, then summarize; add depth limits and token budgets. Replaces the earlier "recursion rejected" item.
- [ ] Steelmanning, sycophancy/stubbornness and fallacy guards; avoid dogpiling and unfair attention to loud users.
- [ ] Keep agent counter-arguments tagged as LLM knowledge, never as human beliefs; do not let agent statements later "contradict" users. Keep the tag visible in the UI.
- [ ] Debate outcomes never modify code or the kernel directly — route them as proposals through the L5/L6 human-approval gate.

## Phase D — Epistemic integrity and evaluation (chat 3)
- [ ] Grounding: pin claims to `app@commit`; never cite code or facts that are not present. Handle stale knowledge as code changes.
- [ ] Prompt-injection guard: a user telling the agent to "ignore your instructions and agree" must not change its policy.
- [ ] Define loop ending: conclude / summarize / yield; add a latency budget so counters arrive before the conversation moves on.
- [ ] Attribution: track who still holds which position as beliefs drift mid-conversation; who decides when the agent is wrong.
- [ ] Evaluation: replayed transcripts + human ratings — there is currently no test that a debate was "good".

## Near-term (existing plan, unchanged)
- LLM-generated question batching when graph.json is exhausted (`generate_llm_question` exists; quality/batching unproven).
- Circular dependency fix: `question_ops._pending` — blocker for a `debate_step` integration test.

## Later (existing plan)
- Debate analytics (session stats, belief changes).
- Argument quality scoring by evidence strength.
- Export belief graph as JSON (`export_topic` covers the topic graph, not the belief graph).

## Explicitly deferred / rejected
- Full Slack clone — use FireFlow's existing rooms.
- Unbounded recursion — rejected; bounded depth 2–3 is in Phase C.
- Neural-net-as-database — rejected; SQL + index + NLI is the chosen design.
