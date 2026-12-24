# Council Cycle Workflow — start here (new agents)

Contract graph: `data/workflows/council_cycle.json`. State key:
`council_cycle:<cycle-id>` in `data/kernel.db`. Driver: existing
`scripts/dev/handout_sm.py --graph council_cycle.json`. Live picture:
operator console **Council** tab (diagram stages mirror this graph).

**New agent?** 1) Paste `batch_authoring/COMMON_INSTRUCTION.md` awareness:
read it. 2) Run `handout_sm.py --graph council_cycle.json --key
council_cycle:<id> status` — current node + allowed next + what you must
produce. 3) Open your node's section below. 4) Do only that node's work,
save the named artifact under `runs/batch<N>/`, advance with its token.

Letters: **H**=Claude (author) · **C**=ChatGPT (synthesis) · **G**=Gemini ·
**X**=Grok · **D**=DeepSeek · **M**=Muse (coding/review).

## States

| Node | Who | Give them | Produce (save as) | Token → next |
|---|---|---|---|---|
| `start` | coordinator | cycle id, pack_id, roster | — | `entered` |
| `context` | coordinator | Context-tab pack (identical for all) | `context` output (pack_id/hash) | `context_ready` |
| `pre_turn_check` | coordinator | member cooldown + question ledger (read synthesis outcome first; never re-ask settled topic) | ledger row + `eligible_at` (record intent before sending) | `turn_eligible` / `turn_cooldown` / `duplicate_question` |
| `blind_reviews` (loop) | M, G, X… | COMMON_INSTRUCTION + pack upload + role delta; **no peer reviews** | `<member>_ARCH_REVIEW.md` each | `more_blind` / `all_blind_done` |
| `handout_select` | **human** | all blind reviews + items | `selected_work` (+ blocked items w/ approval needed) | `approved` |
| `implement` | coding agent M/D | selected items + criteria only | `<src>001_IMPL_REPORT.md` (facts: files/tests/evidence/deviations) | `implemented` (or `blocked_approval` → back) |
| `x_blind_review` | X (Grok) | handout + criteria + impl evidence; **NOT M's review** | `X_BLIND_REVIEW.md` (frozen) | `blind_done` |
| `x_reconcile` | X | own blind text + M/G reviews + impl narrative | `X_REVIEW.md` items AC-Xxx or `NO_CHANGE_REQUIRED` | `reconciled` |
| `implement_correct` | coding agent ≠ verifier | X items | impl report + `verification` sign-off (different agent) | `verified` |
| `consolidate` | synthesizer ≠ authors | blind reviews + evidence; dissent verbatim | `CONSOLIDATED_REVIEW.md` | `consolidated` |
| `c_synth` | C (ChatGPT) | pass1 evidence-only → pass2 reviews | synthesis brief for H | `synth_done` |
| `h_author` | H (Claude) | C brief | final handouts (`CLAUDE_OUTPUT.md`; standby: `DEEPSEEK_OUTPUT.md`) | `draft_ready` / `output_limit` |
| `author_fallback` | standby author | remainder only | draft + `author_assignment` | `fallback_ready` |
| `execute` | coding agents | final handouts, one at a time | §10 reports | `executed` |
| `close` | coordinator | execution state | cycle report + registry updates | `closed` → `done` |

## Flexibility (room to breathe — use these, don't force the happy path)

- `blind_reviews` may exit via `no_review_needed`; `implement` via
  `no_change` (disposition recorded, verification still runs).
- Any agent may emit `NO_CHANGE_REQUIRED`; quota-filled handouts are defects.
- `output_limit`/`blocked_approval` are honest tokens, not errors: fan out
  to `author_fallback` / back to `handout_select` instead of stalling.
- **Skip turn (operator console Council tab)**: when an agent is unavailable
  (usage limit, offline), *Skip turn* records it in `skipped_turns`
  (reason=unavailable) and advances with a skip token —
  `member_unavailable` (blind self-loop, per member), `blind_unavailable`,
  `reconcile_unavailable`, `consolidate_unavailable`, `synth_unavailable`;
  H-skip reuses `output_limit` → `author_fallback` (standby author,
  `DEEPSEEK_OUTPUT.md` accepted there), fallback-skip uses `author_blocked`
  → `handout_select`. The console standby-author picker records who takes
  the fallback turn in `author_assignment`; step-back replay truncates
  `skipped_turns` to the replayed point so a rewound skip never lingers.
  Skipped stages render as *skipped*, never done; disabled once the stage
  artifact is filled (use Advance).
- **Id series**: `H##` is Claude-authored only; a standby author (D) uses
  its own `D_###` series (`DEEPSEEK_OUTPUT.md`), never the absent member's
  ids. Handout ids are allocated at the `handout_select` gate per letter
  series. Batch 11 handouts are `D_001`–`D_005`.
- **Traceability gate**: before the draft/execute gate run
  `council_turn_init.py --check-traceability` — every reviewer `AC-*` id
  (M/G/X/C) must appear in the authoring output §0 traceability table or be
  explicitly PARKED there; missing ids exit 1.
- **Post-handout IMP ritual (close node)**: after each close the persistent
  D subagent is asked for delta-only improvement suggestions from files
  visited that cycle; `IMP-D##` items are advisory, triaged by M/operator,
  never auto-applied (round 1: `runs/batch11/IMP_D_R1.md`).
- MCP calls are annotated on graph edges (`tool:pie.*`, `run:…`, `ui:…`) —
  prefer them over shell equivalents (`handout_step`/`handout_drive` for
  advances, `run_affected`/`ci_run` for tests, `close_handout` at close).
  Pitfalls from Batch 11 (restarts, schema stripping, filled-detection,
  blind contamination): `batch_execution.md` items 32–38.

## Bias rules (non-negotiable)

- Blind before reveal, everywhere: verdicts are frozen before peer opinions
  are shown. Agreement without evidence = echo = zero weight.
- Author ≠ implementer ≠ verifier per item. Implementer writes facts only.
- `NO_CHANGE_REQUIRED` is a valid output. Dissent is preserved verbatim.
- Context: same pack_id for all members in a cycle; refresh per cycle
  (full pack every 5 cycles / major change / new agent — see
  `batch_authoring.md` §5). One `runs/batch<N>/` dir per cycle.

## Runbook

```bash
SM="conda run -n myenv python scripts/dev/handout_sm.py --graph council_cycle.json --key council_cycle:batch11"
$SM status
$SM advance blind_reviews --produced '{"review_round":{"member":"G","artifact":"G_ARCH_REVIEW.md"}}' --success more_blind
# ... one advance per frozen blind review; last one uses all_blind_done
$SM advance x_blind_review --produced-file x_blind.json --success blind_done
```

`--produced` must contain the *current* node's outputs (engine-enforced);
failure tokens (`output_limit`, `blocked_approval`) are accepted honestly.

Batch 11 seed state (2026-12-16): context ✓, blind M ✓ + G ✓, selected
AC-G02/G03 done + AC-G01 blocked-approval, implementation report G001 ✓ —
current node `x_blind_review`. X's late blind arch review
(`X_ARCH_REVIEW.md`, pack-only) is recorded as that node's
`blind_assessment` when pass 1 lands; verification (pass 2a, `X_VERIFY.md`)
folds into `x_reconcile` inputs. Diagram stages mirror this mapping.
