# H78 — Doc-Freshness by Generation, Kernel Hygiene & Twin-Tier Audit

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 8 · 4th (after H77) |
| **Class** | Orientation integrity (docs/self-map) · **Effort:** M |
| **Touches** | doc generators and stale-doc scan, `status.md`/README sections that are *generated*, kernel hygiene scripts (derived topic exports, log prune), capability registry completeness for non-kernel modules (metadata only), twin-series tier/confidence audit (data rows, additive), docs. **No hand-rewriting of narrative docs beyond marked generated blocks; no frozen-file edits** |
| **Strategist refs** | SD-053 · SD-045 · H72 findings · H74 query |
| **Needs from human** | embedding model provisioning (you supply once); ratification of the `.env` scan skip (condition below) |

## 1. Why now (evidence-labelled)
- Doc-parity gate: **0/16 PASS, 16 VERIFY** for ~8 batches; stale-doc scan lists many `status.md` last verified in **August** (e.g., `agent_core` 2026-08-02) — `BRIEF`.
- Doctor warnings (9): derived topic exports stale (rerun `backfill_topics`), `logs` 203 rows (>200), embeddings `degraded→jaccard` — `BRIEF`.
- **Self-map is mostly unknown:** 60 of 69 capabilities and 9 of 17 modules have mission pillar `UNK`; **7 of 9 pillars have no ACTIVE capability**, including the three measured ones; the registry is kernel-centric (research engine, economy, FireFlow under-represented) — `HIST`.
- H74 stored a **single-period press report** (Kanpur power 23.26 h, Apr–May 2025 heatwave) as `THIRD_PARTY_VERIFIED` with confidence **0.8** (from 0.3) — overstated — `HIST`/`INF`.
- `secret_scan` now skips local `.env*` (except `.env.example`) — flagged for ratification — `HIST`.
- Original project requirement: an agent or strategist must understand the codebase **from the docs** — `DOC`.

## 2. Recon questions
1. For each stale doc: is it a narrative doc, a generated doc, or a hybrid; what facts in it can be regenerated from code/registry/brief (module lists, tool counts, commands, store lists, test counts, gate tables)?
2. Why parity is 0/16 PASS: what a VERIFY row needs to become PASS (anchors, review, thresholds); which L0–L3 docs are closest.
3. Capability registry coverage of non-kernel modules: which research-engine, economy, FireFlow and tooling capabilities lack entries; what the descriptors already say that can seed entries (with evidence pointers).
4. Derived topic exports: which are stale and the safe regeneration command; log retention policy.
5. `.env` handling: is `codebase/.env` gitignored and *untracked*? What would make a skip unsafe (tracked, or not ignored)?
6. Twin series rows: tier/confidence rules in CONTRACT §3; which ingested rows (H74 and earlier) are single-period, press/secondary, or proxy.

## 3. Scope
**In:** generated blocks for stale docs; parity closer to PASS for the nearest L0–L3 docs; derived-export backfill and log prune (idempotent); registry entries for the main non-kernel capabilities with pillar/level/role or `UNK`; `.env` skip tightened to *gitignored-and-untracked* files; twin tier/confidence audit with corrections; embedding provisioning check (using the model file you supply).
**Out:** rewriting narrative docs by hand, new capabilities, new data sources, changes to frozen files, deleting data.

## 4. Design requirements
1. **Generation first:** wherever a doc fact can be produced from code/registry/brief, mark the block `<!-- generated -->` and regenerate; a freshness stamp is derived from the generation, not typed; the stale-doc scan treats generated blocks as fresh only when the generator ran after the last change of its inputs.
2. **Narrative docs:** list those that remain hand-written and stale, with owner and the exact sections that are likely wrong (do **not** guess new content); propose a review order.
3. **Parity:** for the closest docs, resolve VERIFY rows by anchoring claims to symbols/paths or by narrowing claims; report PASS counts honestly (target direction stated, not a number).
4. **Registry completeness:** add entries (status, evidence pointer, pillar/level/role or `UNK`) for the top non-kernel capabilities identified in Recon; keep the capability-graph hash-parity CI green; no capability marked ACTIVE without evidence of use.
5. **`.env` guard:** the scan skips a `.env*` file only when it is untracked **and** gitignored; negative control: a tracked `.env` is flagged; document the rule (ratification request).
6. **Hygiene:** run derived-export regeneration and log prune under their documented policies; doctor warnings reduced or each remaining one explained; embeddings: install from the supplied model path, re-run the contradiction evaluation and report FN/FP (do not retune thresholds).
7. **Twin audit:** for every ingested twin row, classify source type, period, and whether annual; correct tier/confidence per CONTRACT §3 (e.g., single-period secondary/press figure ≤ 0.5 and not `THIRD_PARTY_VERIFIED`); show before/after coverage with confidence; never delete rows.

## 5. Deliverables
Generated blocks + generator wiring + stale-scan results · parity before/after · registry additions · `.env` guard change + test · hygiene run record · embedding provisioning + evaluation (if model supplied) · twin tier audit table + corrections · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 78-1 | Stale-doc scan: every doc classified generated/hybrid/narrative; generated ones regenerated and shown fresh |
| 78-2 | Remaining stale narrative docs listed with exact suspect sections and owners (no guessed content) |
| 78-3 | Doc-parity PASS count increased from 0 or each blocker per doc is documented |
| 78-4 | Registry entries added for the main non-kernel capabilities; `UNK` allowed but counted; hash-parity CI green |
| 78-5 | `.env` skip applies only to untracked + gitignored files (negative control with tracked `.env` fails); rule registered |
| 78-6 | Derived exports regenerated and logs pruned; doctor warnings reduced or explained |
| 78-7 | Embeddings: provisioned and evaluated (FN/FP reported) **or** reported NOT PROVISIONED with the exact missing input |
| 78-8 | Twin tier/confidence audit complete; Kanpur power row corrected (≤ 0.5, lower tier) with note; coverage table shows confidence changes |
| 78-9 | No data deleted; no frozen files edited; no new capabilities invented |
| 78-10 | Existing suites/CI/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Generated blocks only where the generator exists; never hand-edit generated blocks. Contradiction thresholds are not retuned after embeddings arrive. Report anything a doc claims that the code contradicts.

## 8. Risks & rollback
Generator drift → stamp from generation; CI check. Over-claiming ACTIVE capabilities → evidence pointer required. Rollback: generated blocks and metadata are additive.

## 9. Docs to update
Module READMEs/status docs (generated blocks), parity docs, rules registry, twin coverage doc, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H78 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 78-1…78-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Doc table (doc → class → before → after) · Parity before/after · Registry additions
`.env` guard evidence · Hygiene record · Embedding evaluation · Twin tier table (row → old → new)
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H78 — PASS — 2026-12-14

Criteria 78-1…78-10: 78-1 MET (`render_status.py` regenerated all 9 status docs and writes `<!-- generated-status: DATE -->`; `state_brief._doc_freshness()` classifies generated/hybrid/narrative and reports 0 stale / 9 current / 0 unmapped) · 78-2 MET (`H78_doc_classification.md` lists the 8 narrative READMEs with exact `[VERIFY]` sections + owners; no content guessed) · 78-3 MET (gate bug fixed: anchored refs were double-counted as shorthand, making PASS impossible; codebase_atlas + kernel_graph anchored → PASS 0→2, FAIL 0; per-doc blocker documented) · 78-4 MET (8 non-kernel capabilities added: economy approvals/integrity/pilot ledger/outreach, data_vault ingest, digital_twins state/series/calibration; pillars UNK and counted 60→68; capability graph 77 caps hash-parity green) · 78-5 MET (`secret_scan._skip` skips a `.env*` file only when untracked AND gitignored, fail-safe scan otherwise; tracked-`.env` negative control in `tests/test_h78_docs_hygiene.py`; rule SEC-02 registered) · 78-6 MET (8 derived exports regenerated from store, logs 200/200, doctor warnings 9→1 — remaining OFF_MACHINE explained by D1; doctor now hydrates before parity so it no longer reports every export stale) · 78-7 MET (sentence-transformers 6.3.0 + torch 2.15.0+cpu installed from the supplied MiniLM cache; contradiction eval FN 4/7 = 0.571, FP 0/3 = 0.0, thresholds not retuned, sidecar candidates high on misses) · 78-8 MET (all 7 rows classified; Kanpur power `THIRD_PARTY_VERIFIED`/0.8 → `THIRD_PARTY_REPORTED`/0.4, period Apr–May 2025 heatwave, note updated; press budgets 0.5; coverage stays 9/9/2, no rows deleted) · 78-9 MET (7 rows remain; `freeze_manifest --check` green — frozen code untouched, effective tier applied in non-frozen `twin_coverage.apply_audit_overrides()`) · 78-10 MET (affected suites + delta/full CI, doc parity, freeze, capability graph all green; docs/registry/PLAN_STATE updated).

Recon answers — Q1: status docs are hybrid (3 generated blocks + narrative); stale stamps were human dates, not generation dates. Q2: PASS was impossible because `FILE_ONLY_RE` also matched validated anchors; VERIFY needs ≥1 resolved anchor, no `[VERIFY]`, no bare `.py` refs. Q3: registry was kernel-only (69); non-kernel evidence pointers existed (economy/data_vault/twins). Q4: doctor compared live export to disk before hydrating (false stale); logs policy keep 200. Q5: `codebase/.env` is untracked + gitignored; tracked or non-ignored makes the skip unsafe. Q6: all 7 ingested rows were 0.8/`THIRD_PARTY_VERIFIED`; 3 are press/secondary (2 budgets annual, Kanpur power single-period).

Doc table + parity: see `H78_doc_classification.md`. Parity 0 PASS/16 VERIFY/0 FAIL → 2 PASS/14 VERIFY/0 FAIL. Registry additions: 8 entries, evidence pointers resolved, none ACTIVE, UNK counted (68/77).

`.env` evidence: `_env_skip(False,True)=True`; `(True,True)=False`; `(False,False)=False`; `.env.example` always scanned. Policy ratified by human 2026-12-14.

Hygiene: re-export counts — capabilities 115/218, project_history 386/209, popu_sim 64/34, sim_stock 165/0, controlworks 38/6, 18/2, 5/0, theism 12/24; logs 200→200 (kept newest). Doctor issues 9→1: `OFF_MACHINE: UNSATISFIED — D1 deferred`.

Embedding evaluation: corpus 10 (7 pos/3 neg), TP 3, FN 4, TN 3, FP 0; misses are 2 moral-objectivism, power-supply, employment-direction pairs (sidecar cosine 0.78–0.95). Embeddings retrieve candidates only; the symbolic gate still decides — no threshold retune.

Twin tier table: see `H78_doc_classification.md` §4. Old→new: Kanpur power VERIFIED/0.8→REPORTED/0.4; Kanpur + Delhi municipal budget VERIFIED/0.8→REPORTED/0.5; Delhi road/water and both industrial_units stay VERIFIED/0.8 (official annual/cumulative sources). `THIRD_PARTY_REPORTED` added to `city_state.TRUTH`/`city_relations.ALLOWED_TRUTH`.

Tests: new `tests/test_h78_docs_hygiene.py` (6 tests); updated pins `test_h72_pillars` (77/68), `test_h74_twins` (power tier/conf), plus affected suites green. Delta and full CI PASS.

Deviations: (1) twin confidence correction is applied in the non-frozen coverage layer because `digital_twins/*.py` is frozen (78-9) — direct `city_series.ingest` callers still see the legacy 0.8 until a thaw is approved; (2) doctor hydration fix was required to make parity honest. Open items: 14 VERIFY READMEs need anchored claims one by one; `THIRD_PARTY_REPORTED` will be coerced to `AI_INFERRED` inside frozen `city_state.field` if a future caller bypasses the overlay. Conflicts with PROJECT_RULES.md: none.

Addendum (same day, found during full gate): (1) the legacy `graph.json` backfill re-created chronology nodes by id and blanked their `metadata.kind`, so the kernel-graph API saw every node as `argument`. Restored 134 iteration/handout nodes from the markdown source via `topic_store.update_node` (metadata/content/sources only — no rows deleted), re-exported `project_history` (386/209), and ranked title matches first in `/nodes/search` so broad queries still surface chronology nodes. (2) Installing torch/transformers exposed a latent hot-reload bug in `agent_core/tools/__init__.py`: the registry-rebind loop called `hasattr` on torch's `registry` custom-class proxy, which raises. The loop now rebinds only a same-class Registry instance. Both fixes are covered by the full suite (764 passed, 0 failed) after the rebuild.

Addendum 2 (embedding side effect): once the embedding sidecar became available, `topic_store.add_node` started blocking new `iteration_log`/`handout_log` nodes as contradictions of older ones (similarity 0.66–0.79), so `record_iteration` silently skipped iteration 108. Chronology records are dated records, not competing claims: the contradiction gate now skips `metadata.kind in {iteration_log, handout_log}` only (all other claims still gated — verified blocked on a real moral-objectivism pair). Iteration 108 now written (`project_history` 387 nodes / 209 edges) and the derived log re-rendered.
