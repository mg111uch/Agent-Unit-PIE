# D_007 — Packet B execution: reality-loop fixture design (`AC-C04`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_007_reality_loop_design.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_007_reality_loop_design_artifact.md`

**Provenance:** Batch 11 council cycle, Packet B of D_003
(`D_003_decision_packets.md`). Sequencing: operator chose **A-first, then B**
(2026-12-18); Packet A complete (D_006 attribution). **Packet B authorized
2026-12-18** ("ok now packet B", recorded in D_003 Operator records Packet B
entry) — DESIGN authoring only; implementation needs separate approval.

**Goal.** Design-only source observation → approved persistence → Kernel
retrieval → decision fixture, with named existing interfaces, negative
control, D2/D8/freeze compliance, and a falsification target.

**Scope.** In: read-only code inspection to name interfaces; design doc.
Out: implementation, service/timer enablement, live FireFlow, outreach
(D2 sink), money, live DSAR/personal data, frozen `popula_dyn`/`ext` or
`digital_twins` edits, any new coordinator/planner/second persistence store.

**Tasks.** 1. Specify deterministic hashed synthetic source input + what a
"new kernel fact" looks like. 2. Name existing persistence store/table and
write path (recon: `KernelDB` in `codebase/kernel/persistence/db.py`, single
SQLite `data/kernel.db`). 3. Name Kernel retrieval call
(`retrieval_engine.search`) and decision artifact emitted. 4. Define
negative control. 5. D2/D8/freeze compliance checklist; flag any step
needing frozen path or ORG-D-gated store. 6. List existing requireds a
surfaced fact could score against (ledger `must_be_true_ledger.json`;
R-10/11/12 NOT AVAILABLE). 7. Falsification target statement.

**Acceptance criteria.** 1. All interfaces named exactly (file+symbol) or
UNK-not-observed(<reason>). 2. Negative control concrete with expected
discriminator. 3. Compliance checklist complete; gated steps flagged.
4. Scoreable requireds listed honestly (NOT AVAILABLE ones excluded with
reason). 5. Falsification target explicit (what proves B works / what proves
it blocked). 6. No implementation, no frozen touches (hashes + manifest
diff evidence).

**Status entering:** `AC-C04` design packet PARKED→design authorized
2026-12-18; implementation NOT authorized. Freeze/D8/D2: **RETAINED**.

### D_007 — PASS — 2026-12-18

Criteria D_007-1…D_007-6: D_007.1 MET (KernelDB.save_semantic_node/semantic_nodes + retrieval_engine.search signatures cited file+symbol; hydration via load_node_from_disk flagged as implementation detail) · D_007.2 MET (Negative control D007-NEG-SIM-001 (control_engine simulator mismatch) with expected discriminator output both ways) · D_007.3 MET (Compliance checklist 7 items pass-flagged with citations (D2/D8/freeze/no-second-store/schema/ORG-D/retrieval-hydration FLAG)) · D_007.4 MET (Scoreable requireds from ledger: R-05 direct (materials_recycling 100x 0.998 verified in must_be_true_ledger.json), R-01..R-09 listed, R-10/11/12 excluded NOT AVAILABLE with honesty qualification) · D_007.5 MET (Falsification target both branches explicit (works: scoreable synthetic fact via named path; blocked: frozen/gated dependency or unscoreability)) · D_007.6 MET (No implementation: manifest diff added-only (design artifact), ext 2ad5c0cc + manifest 0c6577c8 unchanged, packet_probe ok:true)

Evidence

Design: legacy_project_docs/Handouts/pie_batch11_handouts/D_007_reality_loop_design_artifact.md (1,510 words, 10 template headings in order, YAML AC-C04 OPEN). packet_probe ok:true. Manifest diff added-only. Ledger spot-check: R-05 required 100x 0.998 (must_be_true_ledger.json).

Status language

AC-C04 design complete; AC-C04 remains OPEN (implementation NOT authorized — separate approval required). R-10/R-11/R-12 remain NOT AVAILABLE. Freeze/D8/D2 RETAINED. Fixture hash value UNK-not-observed by design (computed at implementation).

Open items: Packet B IMPLEMENTATION approval decision (separate entry; design reviewer approval HUMAN-FILL in artifact); Fix-direction decision from D_006 attribution (legacy-by-default vs explicit modes) as own handout; REG-01..26 dispositions (D_005).

Deviations: None; fixture hash intentionally UNK-not-observed at design stage per spec (computed at implementation, recorded in evidence before any write).
