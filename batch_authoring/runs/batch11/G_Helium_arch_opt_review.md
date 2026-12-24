# Follow-Up Architecture & Optimization Review — Gemini (G)

**Assumptions (`INF`):** Analysis uses only `PIE-GEMINI-OPT-2026-12-19.md`. Batch-11 closures (`D_001`–`D_010`) and applied increments in `§1. Outcome note` are accepted as `DOCUMENTED`/`HIST` without live verification. No source code, git history, or databases were accessed.

---

## 1. Answers to M's Three Uncollected Questions (`M_ARCH_REVIEW.md`)

**Q1 — `AC-M01` (engine-drift bisection) vs `AC-M03` (one live loop): sequencing rule.**
- **Rule:** **`AC-M01` gates *scientific interpretation* of any live loop; it does not block *plumbing design or synthetic fixtures*.** `INF`
- Operator history (`§1. Outcome note`) confirmed this split: `D_006` bisected first, `D_007` designed Packet B, `D_009` executed a sink-only *synthetic* fixture (`synthetic_fact_below_required`, 0.12 vs `R-05` 0.998; `PLAN_STATE.md` `D_009`, `HIST`).
- **Why live learning cannot precede attribution:** comparing reality signals against an unreproduced baseline confounds world-model falsification with silent default switches (`787545e`, `§1. Outcome note`). Parallelize read-only bisection with loop *design*, but block live ledger-scoring loops until replay parity is pinned. `INF`
- **Nuance missed in Batch 11:** `D_006`/`D_008` showed H10 loss came from an *intended* H23 default switch (`demand` replacing `legacy`), not mystery corruption (`§1. Outcome note`; `PLAN_STATE.md` `H23`, `DOCUMENTED`). Restoring `legacy` restores H10 masks (`18e94dd28cb8a3c0`) but must be labelled **legacy-compat**, not H23-physics restoration. `INF`

**Q2 — `AC-M04`: `sim.capability_index` `ACTIVE` vs `PARTIALLY_ACTIVE` at 3/9 coverage.**
- **Verdict: keep `PARTIALLY_ACTIVE` today.** Disagree with upgrading the 9-pillar entry to `ACTIVE`. `INF`
- Evidence: v1.3 covers **3/9 pillars** (`economic`, `human`, `energy`), `space` is `BLIND`, and emissions/inequality guardrails breach (`admissible=false`) (`PLAN_STATE.md` `H53`/`H67`/`H72`, `HIST`). `H89` matrix shows **all 9 pillars lack an `ACTIVE` measure** (`H85_H89_BATCH10_combined_report.md` `§H89`, `HIST`).
- `H89` criterion `89-2` tests `ACTIVE-without-consumers` (`H89`), which is a *necessary* wiring check, not *sufficient* mission coverage. Calling a 3/9, `admissible=false` index `ACTIVE` hides 67% blind spots (`DER`: 6/9 unmeasured). If you want `ACTIVE` wiring credit, split per-pillar capabilities or add a separate `pipeline_consumed: true` attribute. `INF`

**Q3 — P0 decisions (`ORG-D01`…`D07`) to force before Batch 12 touches C1/C5/C2.**
- **Force `ORG-D01` (coordination owner / decision-rights map)** first — **owner: human operator**. Evidence: `ORG-G01` flags no single C1 owner (`M_ARCH_REVIEW.md` `§Verdict`), and `§1. Outcome note` shows `REG-25` (`AC-M06` map) is *authored*, not ratified (`DOCUMENTED`).
- **Secondarily force `ORG-D02` (kernel stable-interface contract)** — **owner: human operator**. Prevents C2/C5 centres from building on dormant paths (`M_ARCH_REVIEW.md` `§Structural gaps` #3, `DOCUMENTED`).
- **`ORG-D03`–`D07` exact text/owners: `UNK`** — `DECISION_REGISTER.md` is absent from the pack; do not guess their dispositions (`M_ARCH_REVIEW.md` `§Do-not-change guardrails` implies `ORG-D04`/`D05` are reuse-first only, `DOCUMENTED`). Batch 12 kickoff is already properly blocked by the blank ack in `runs/batch12/OPEN_ACTIONS.md` (`§1. Outcome note`).

---

## 2. Independent Architecture Review (`ARCH-D01`…`D07` + Missed Risks)

| ID | Verdict | Pack Evidence (file + heading) | Evidence That Changes Verdict |
|---|---|---|---|
| `ARCH-D01` (single adapter + event log; L) | **PARTIAL / disagree on new event log** | `§1. Outcome note`: `gen_plan_state.py` sidecar (`90 rows, 0 missing`) + `ledger_parity_check.py --strict` (`88=88, rc=0`) landed; `H77` already owns `integrity_chain` (`PLAN_STATE.md` `H77`, `HIST`). New event log duplicates SQLite history. | Proof of unresolved divergence across `kernel.db`, `PLAN_STATE.md`, and `integrity_chain` after sidecar migration. |
| `ARCH-D02` (kernel sidecar process; L) | **Disagree** | `§1. Outcome note`: `GET /api/operator/catalog-stamp` + `catalog_meta` generation counter in `kernel.db` (bumped by `kernel_reload`) landed (`DOCUMENTED`). Sidecar adds IPC/service tax while `pie-orchestrator.service` is still disabled (`PLAN_STATE.md` `H59`). | Measured multi-process stale-read failures unsolvable by generation-id check-on-read. |
| `ARCH-D03` (explicit mode schema + default audit; M) | **Agree** | `§1. Outcome note`: `replay_parity_check.py` CI gate + `D_008` (`energy.py normalize_mode` `demand->legacy`) landed (`DOCUMENTED`). Still lacks hard error on absent `resources` block. | Proof `registry.validate_config` already rejects absent `resources` without defaulting. |
| `ARCH-D04` (generated exposure manifest; M) | **`NO_CHANGE_REQUIRED`** (applied) | `§1. Outcome note`: `tools/exposure.py` is now single source (`MCP_ALWAYS`/NEVER/dormancy delegate to it, `DOCUMENTED`). Count gap (`TOOL_CATALOG.md` 105/96 vs `tool_usage_stats.md` 96/50) is stat staleness, not missing policy module. | Live mismatch between `tools/exposure.py` output and MCP server exposed list. |
| `ARCH-D05` (lazy DB handles + test injection; M) | **Agree (minor residual)** | `§1. Outcome note`: lazy `MessageStore`/`KernelDB` handles applied; `PLAN_STATE.md` `H65` already enforces autouse live-store isolation (`0 LIVE rw`). Residual is `pilot_ledger._con` write-on-read in brief probes (`handout_implementation.json` `verify`). | Live audit showing non-probe import paths still open live DBs rw. |
| `ARCH-D06` (split `data/`, retention, indexes; L) | **Disagree on split now; agree on backup policy** | `DATA_INVENTORY.md`: `backups` = **4.1 GiB / 73.7%**, `runs` class = **59.3 MiB / 1.0%** (`DER`). `data_inventory.py` + `data_budget_check.py` landed (`§1. Outcome note`); `REG-23` counsel gates retention (`DATA_POLICY.md`). Directory split won't fix backup gravity. | Post-`REG-23` growth pushing `runs`/`reports` >500 MiB or backup I/O blocking tests. |
| `ARCH-D07` (graph canonical, render-only synth; L) | **Agree (mostly landed)** | `§1. Outcome note`: graph-derived `EDGE_TOKENS` from `council_cycle.json` + `graph_projection_check.py` (`zero graph/synthesizer drift`, `DOCUMENTED`). | `ci_local.py` shown *not* executing `graph_projection_check.py`. |

### Additional Architecture Risks Missed by `ARCH-D`
1. **Unrelated-domain co-location in `data/` (`DOCUMENTED`/`DER`):** `stock_analyser` stores (`bhav_copy.db` 499.8 MiB, `raw_nse` 469.2 MiB / 3,421 files, `market.db` 97.8 MiB) consume **18.8% of bytes (1.04 GiB)** and **66.5% of all files (3,423/5,144)** (`DATA_INVENTORY.md`), inflating scan/backup gravity for an unrelated module (`PLAN_STATE.md` `H13`).
2. **Silent-default inversion & freeze ambiguity (`INF`/`UNK`):** `D_008` flipped `normalize_mode` default `demand->legacy` (`§1. Outcome note`), fixing H10 parity but recreating the *same silent-default class* for H23 callers omitting `resources`. Whether `D_008` edited inside the frozen `2ad5c0cc…` tree without manifest re-baseline is **`UNK`** (`frozen_manifest.json` absent).
3. **Write-on-read side effects in probes (`HIST`/`DOCUMENTED`):** `pilot_ledger._con` materialised empty `pilot_*` tables during brief probes (`H85_H89_BATCH10_combined_report.md` `§Inter-handout changes`; `handout_implementation.json` `verify`), forcing unit-baseline churn (`H87`).
4. **Dormancy/catalog denominator drift (`CONFLICT`):** `MCP_UNDERUSE_ANALYSIS.md` cites **56/93 dormant** (2026-12-18), `tool_usage_stats.md` cites **50/96 dormant** plus **10 stale ghost rows** (`Read` 156, `grep_search` 55, `list_files` 10 errs=8/10), while `TOOL_CATALOG.md` lists **105 registered / 96 exposed**.
5. **Unresolved dual-core scientific fork (`DOCUMENTED`/`INF`):** `PLAN_STATE.md` `H31`–`H33` shipped `core_v2` (stamp `4/11`, `7.265x`), yet Batch 10–11 (`H85`–`D_010`) reconcile `extended_v1` (`3/10`/`3/11`). No deprecation or active-status decision appears in `§1. Outcome note`.

*(Minor ledger observation: `§1. Outcome note` marks `D_001..D_010` closed and `gen_plan_state.py` at 90 rows, yet `PLAN_STATE.md` §3 lacks a `D_010` row and jumps `H25`→`H44`→`H26..H33`, `UNK`.)*

---

## 3. Optimization & New Developer Tools (Ranked)

*Users: `(i)` web council agent (one `.md` attachment, no repo), `(ii)` M coordinator (`pie` MCP + native + shell), `(iii)` D delegated subagent (shell only).* Already-applied items (`NOV-D01..D08`, `council_close_check.py`, `TOOL_CARD`, `exposure.py`, `replay_parity_check.py`, `ledger_parity_check.py`, `graph_projection_check.py`, `data_inventory.py`, `gen_plan_state.py`) are **not** re-proposed.

| Rank / ID | User | Problem It Kills (pack evidence) | Input → Output | Effort | Risk If Deferred | Falsifier / Negative Control · Unnecessary If |
|---|---|---|---|---|---|---|
| 1. `NOV-G01` `EXTENDS context_pack_sm.py` | (i) | ~126k-token single attachment; prior pack `PIE-CTX-AUTH-FFA5C57D48` sliced tail `H27–H33` and hid `H40–H89` (`G_ARCH_REVIEW.md` `§Gaps`). | Cycle stage + cap + source paths → `.md` bundle + `MANIFEST` header (per-section sha256, full/excerpt flag, omitted IDs, est. tokens, highest H/D IDs first). | S | Silent free-tier truncation; reviewers audit stale history. | Plant reversed 5-row `PLAN_STATE`; highest IDs must appear, dropped IDs listed. Unnecessary if packs stay `<60k` tokens with 0 slice errors across 2 cycles. |
| 2. `NOV-G02` `EXTENDS artifact_digest` / `packet_probe.py` | (i) | Web agents lack repo access, burning turns on `UNK` asks (4 in `G_ARCH_REVIEW.md`) and stale prose conflicts (`56/93` vs `50/96` vs `105/96`). | Cited JSON/SQLite/count keys → `<2 KiB` `DIGEST.md` block (`key \| val \| path \| sha[:12] \| delta_vs_prev`). | S | Council debates stale prose counts instead of architecture. | Mutate 1 digit in fixture JSON; digest must emit `HASH_MISMATCH`/delta. Unnecessary if 0 stale-count `CONFLICT`s occur in 2 cycles. |
| 3. `OPT-G01` `EXTENDS tool_dormancy.py` | (ii) | `tool_usage_stats.md` carries 10 stale ghost rows (`list_files` 8/10 errs) and disagrees with `TOOL_CATALOG.md` (`96/105`) and `MCP_UNDERUSE_ANALYSIS.md` (`56/93`). | `tools/exposure.py` manifest + lifetime + Code-Mode logs → reconciled table (`exposed`, `native-CAT_FILE`, `stale-ghost`, `never-called`) asserting `sum == registered`. | S | Dormancy/retirement decisions run on mismatched denominators. | Inject renamed ghost call + 1 uncategorised tool; ghost routed properly, sum guard fails. Unnecessary if `diff == 0` live vs `TOOL_CATALOG.md`. |
| 4. `OPT-G02` `EXTENDS NOV-D01/D03` (`evidence_run` / `delegated_ro`) | (ii)/(iii) | `pilot_ledger._con` materialised empty `pilot_*` tables during brief probes (`H85_H89_BATCH10_combined_report.md` `§Inter-handout changes`; `handout_implementation.json` `verify`). | `PIE_FORCE_RO=1` wrapper (`?mode=ro` + pre/post `sqlite_master` hash) → rc=0 if schema+logical hash unchanged, else fail naming offending table. | S | "Read-only" probes silently dirty live DB schemas. | Run against scratch DB missing `pilot_leads` calling `_con`; must hard-fail. Unnecessary if all brief/delegated probes are proven `?mode=ro` in CI. |
| 5. `NOV-G03` Static default-value AST guard | (ii)/(iii) | Silent default-switch class (`787545e`, `D_008` `demand↔legacy`, `H87` 2024 fallback). `replay_parity_check.py` catches past anchor drift only, not *new* default flips. | `ext/{resources,gates,anchoring}` + pinned defaults JSON → AST diff of mode-affecting defaults & `.get(k, default)`; rc≠0 on unrecorded flip (no edits). | M | Future default tweak silently alters H23 vs legacy behavior. | Flip one `.get("mode", "demand")`→`"legacy"` in scratch; guard must flag symbol+old+new. Unnecessary if missing `resources` raises instead of defaulting. |
| 6. `OPT-G03` `EXTENDS NOV-D06/D08` | (ii)/(iii) | Post-close churn (`OPTIMIZATION_B11.md`: `IMP-D44`, `D64–D68`, 22 scattered decision rows); mixes mechanical stamps with judgement calls. | Turn diff + probe JSON → split `RECEIPTS.jsonl` (mechanical) vs `IMP_QUEUE.md` (judgement-only PROPOSED rows). | S | Judgement edits sneak in as hygiene or close burns turns chasing stamps. | Diff touching both a timestamp and a rule threshold must route rule edit to `IMP_QUEUE.md`. Unnecessary if `<3` manual post-close IMPs per batch. |
| 7. `OPT-G04` `EXTENDS data_inventory.py` / `data_budget_check.py` | (ii) | `data/backups` = 4.1 GiB (73.7% of `data/`); `DATA_POLICY.md` lacks executable dry-run eviction candidate report (`REG-23` gated). | `data/backups/` metadata + restore-drill log → read-only eviction-plan table (age, bytes, verified-restore flag, reclaimable GiB; `--no-delete` hard-coded). | S | Unbounded backup growth or accidental deletion of sole good restore set. | Mark oldest backup as only verified restore; planner must output `UNSAFE_TO_EVICT`. Unnecessary once `D1` + `REG-23` rotation timer runs live. |

**Mechanical hygiene vs judgement separation (Rule 4):**
- *Mechanical hygiene* (`sha256`, `rc`, counts, timestamps, stale markers) auto-appends to append-only `RECEIPTS.jsonl` — zero governed-file mutations; `council_close_check.py` flags missing/stale receipts automatically.
- *Judgement calls* (default flips, rule/threshold edits, wording, evictions, `ACTIVE` promotions) enter `IMP_QUEUE.md` as `PROPOSED` rows (`id | owner | evidence | risk`), triaged by M/human at `handout_select` or close. **Nothing auto-applies.**

---

## 4. Files Still Needed (`UNK` Resolution List)

| Group | Exact Path / Symbol | Single Question Settled | Digest Suffices? |
|---|---|---|---|
| **Must-have** | `pie_development_intelligence/governance/DECISION_REGISTER.md` | Exact text, owners, and gates of `ORG-D03/D06/D07` (Q3). | Excerpt (`ORG-D01..D07`) |
| **Must-have** | `scripts/ops/freeze_manifest.py` + `frozen_manifest.json` + `D_008` diff | Whether `D_008` (`energy.py`) touched the frozen `2ad5c0cc…` tree and if manifest moved. | Diff digest + `git show D_008` |
| **Must-have** | `scripts/ops/ci_local.py` | Whether `graph_projection_check.py`, `ledger_parity_check.py --strict`, and `replay_parity_check.py` run in CI. | Step-list digest |
| **Must-have** | `codebase/agent_core/tools/{exposure.py,mcp_server.py}` | Exact mapping behind 105 vs 96 vs 93 tool counts and `delegated_ro` boundary. | Generated manifest excerpt |
| **Must-have** | `data/reports/must_be_true_ledger.json` | Exact post-`D_010` caveats/values on `R-05`, `R-09`, `R-10/11/12`. | Row-level JSON excerpt |
| **Must-have** | `system_devpt_reports/sim_twn/PLAN_STATE.generated.md` (diff vs `PLAN_STATE.md`) | Why `D_010` is absent from `§3` and confirm `H34–H43` status. | Diff digest |
| **Must-have** | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` | Whether snapshot still holds `H85/H86 proposed` (`G_ARCH_REVIEW.md`). | Header + status table |
| **Nice-to-have** | `codebase/agent_core/tools/harness_tools*.py` | Post-`D_001` parameter-schema guard inside `close_handout`/`handout_close_prep`. | Schema-vs-signature digest |
| **Nice-to-have** | `scripts/dev/{packet_probe,council_close_check,replay_parity_check,ledger_parity_check,graph_projection_check,evidence_run}.py` | Negative-control coverage and exit-code contracts. | CLI `--help` + contract digest |
| **Nice-to-have** | `system_devpt_reports/00_README_master.md` | `ORG-G04` precedent wording vs `CONTRACT.md` §1. | Section excerpt |
| **Nice-to-have** | `system_devpt_reports/sim_twn/engine_changes.md` + `core_v2/README.md` | Whether `core_v2` (`H31–H33`) is active, paused, or deprecated vs `extended_v1`. | Status-header excerpt |

---

## 5. What Would Prove This Review Wrong

1. **Reverses Q1/`NOV-G03`:** `git show D_008` + `freeze_manifest.py --check` showing `energy.py` is outside the frozen tree *and* `registry.validate_config` already raises (not defaults) on an absent `resources` block.
2. **Reverses Q2 (`PARTIALLY_ACTIVE`):** `DECISION_REGISTER.md` or `capability_registry.yaml` schema formally defining `ACTIVE` solely as "has live pipeline consumers" regardless of pillar coverage or `admissible=false`.
3. **Proves `NOV-G01`/`NOV-G02` unnecessary:** Next two council packs stay `<60k` tokens with zero slice errors (no `H27–H33` repeat), zero stale-count `CONFLICT`s, and live `tool_dormancy.py` matching `TOOL_CATALOG.md` (`diff == 0`).

TURN COMPLETE ARCH-OPT-GEMINI