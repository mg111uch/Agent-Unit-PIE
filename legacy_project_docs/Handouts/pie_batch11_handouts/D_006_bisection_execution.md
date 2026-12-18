# D_006 — Packet A execution: read-only bisection (`AC-C03`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_006_bisection_execution.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_006_preregistration.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_006_evidence.md`

**Provenance:** Batch 11 council cycle, Packet A of D_003
(`D_003_decision_packets.md`). **Authorized by the user 2026-12-18**
("Packet A authorized", recorded in D_003 Operator records): read-only git
archaeology on `codebase/modules/simulators/popula_dyn/`, commits
2026-11-11 (`20261111T121059Z-f7aa2e`) → `c088690`, isolated `/tmp`
worktree, scratch outputs only, no frozen-tree edits.

**Goal.** Attribute the 5/512 → 0/512 dual-pass collapse to exact commit(s)
and symbol(s), or prove INCONCLUSIVE with a git-sha table.

**Tasks (Packet A steps).** 1. Authorization recorded (D_003 Operator
records). 2. Pre-registration hashed before any replay
(`D_006_preregistration.md`). 3. Isolated worktree; verify ext/manifest
hashes at anchor. 4. Replay archived config (seed 7, n=512) ascending
candidate commits in scratch. 5. Isolate first BAD commit + symbol(s).
6. Draft additive attribution (this handout's evidence file; submitted,
not silently applied to `h88_reconciliation.json`). 7. Independent
verification: D diff-analysis cross-checks the attributed commit's hunks.

**Acceptance criteria.** 1. Authorization entry complete (D_003 record).
2. Preregistration sha256 recorded before first replay. 3. Git-sha table
with per-commit dual_pass_1000x_n (or ERROR class) for every candidate.
4. First-BAD commit identified or INCONCLUSIVE proven per prereg stop rule.
5. Symbol-level candidate(s) from the attributed commit's diff, or
INCONCLUSIVE-with-reason. 6. Main tree untouched: ext hash + frozen
manifest sha identical pre/post. 7. Independent verifier (D) sign-off or
dissent recorded.

**Status entering:** `AC-G01` / `AC-C03`: **PARKED — human authorization
required** → authorization recorded 2026-12-18 for this scope only.
Freeze/D8/D2: **RETAINED**.

### D_006 — PASS — 2026-12-18

Criteria D_006-1…D_006-7: D_006.1 MET (Authorization entry recorded in D_003_decision_packets.md Operator records 2026-12-18 (scope quote verbatim, operator directive)) · D_006.2 MET (Preregistration sha256 a8b1c7aaa43cf2ede493955d6e5bd723967544aeba6d2beb9619b92b2f4c9736 recorded before first replay) · D_006.3 MET (Git-sha table in D_006_evidence.md: 8ee831f 5/512 GOOD; 787545e/b850f5c/c8cad1b/c088690 0/512 BAD; all status OK ~1s replays) · D_006.4 MET (First BAD after GOOD = 787545e per prereg stop rule) · D_006.5 MET (Symbols: AggregateModel._update energy branch, engine.update_materials, Energy/MaterialSystem mode default demand (no resources block in archived config); both-legacy ablation restores 5/336 reach1000 0.0117 exact) · D_006.6 MET (Main tree untouched: ext 2ad5c0cc... (143 files), frozen_manifest 0c6577c8..., decisions 552709a0... identical pre/post; changed-paths manifest added-only) · D_006.7 MET (D diff-analysis concurs: 787545e strongest (MaterialSystem.step drops supply_flow inflow, EnergySystem.step demand-capex); b850/c8cad/c088 inert; clamp suspect demoted by ablation)

Evidence

Git-sha table, ablation table, attribution draft: legacy_project_docs/Handouts/pie_batch11_handouts/D_006_evidence.md. Independent diff analysis: D_006_diff_analysis.md (D). Replay outputs /tmp/opencode/d006_<commit>.json (scratch). Attribution entry for h88_reconciliation.json drafted in evidence, NOT applied (Packet A step 6: submitted, not silently applied).

Status language

AC-G01/AC-C03 was PARKED — human authorization required; authorization recorded 2026-12-18 for Packet A scope, attribution complete. Classification: intended H23 subsystem introduction with silent demand-mode default for pre-resources configs (operator decides fix). Freeze/D8/D2 RETAINED throughout.

Open items: Operator decision: fix direction (legacy-by-default when resources block absent vs explicit config modes) — future handout; Packet B sequencing: A complete, B design/implementation approval next per A-first selection; Apply attribution entry to h88_reconciliation.json only via approved follow-up.

Deviations: Anchor replay used summary-metric fallback (ext/analysis/must_be_true absent at 8ee831f; added 787545e) — metric source identical (engine summary shares), anchor reproduced archived 5/512 exactly; Both-modes interaction: neither energy-only nor materials-only legacy restores dual1000 (286/250 dual100); both required — recorded in evidence ablation table.
