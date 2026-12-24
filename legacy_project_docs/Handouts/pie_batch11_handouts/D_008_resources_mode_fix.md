# D_008 — Resources mode explicitness fix

**Artifacts:** this spec file; `D_008_evidence.md` (implementation evidence).
**Status: EXECUTED 2026-12-18** under operator approval ("approved both",
2026-12-18). Drafted from D_006 attribution + IMP-D50/D57. Implementation:
`energy.py` `normalize_mode` default `demand`→`legacy` (materials.py imports
it, unchanged); parity verified by D (evidence) and independently by M
(mask hashes exact vs anchor).

**Problem (D_006, iteration 125):** commit `787545e` made Energy/Material
systems default to demand mode when config has no `resources` block,
silently breaking archived-config replay parity (5/512 → 0/512).

**Fix design (pre-registration outline, to be hashed before execution):**
1. Explicit mode required: configs/sweep entrypoints must resolve
   `energy_mode`/`materials_mode` explicitly; absent `resources` block
   defaults to **legacy** (preserve archived-config behavior), demand only
   when explicitly configured.
2. Parity regression: archived replay (n=512, sobol, seed 7) at fixed code
   must reproduce anchor masks exactly — dual1000 mask
   `HASH(recorded, D_006_evidence.md)` `18e94dd28cb8a3c0` count 5 of 512;
   dual100 `a00ac7cb1faf04ef` count 336 of 512 (IMP-D47 mask equality).
3. Post-fix 2×2 ablation rerun (energy × materials modes) recorded.
4. Ledger application gated: apply D_006 attribution entry to
   `h88_reconciliation.json` (replace `attribution_pending` pointer) only
   after parity regression passes; re-probe evidence after.
5. Existing configs carrying explicit demand modes unaffected (mode
   explicitness is additive).

**Acceptance (for the future execution handout):** archived parity masks
equal anchor; 2×2 table recorded; no existing explicit-mode config changes
behavior; ledger pointer resolved; freeze/ext hashes unchanged by the fix
except the intended aggregate/resources diff (reviewed).

**Human gates:** execution approval; attribution-application approval.

### D_008 — PASS — 2026-12-19

Criteria D_008-1…D_008-5: D_008.1 MET (energy.py normalize_mode default legacy (git diff -1 line); materials.py resolves via imported normalize_mode, empty diff) · D_008.2 MET (M independent parity replay on fixed tree: dual1000 5 mask 18e94dd28cb8a3c0, dual100 336 a00ac7cb1faf04ef, final_multiple 5a45ecc216985bd0 — all exact anchor hashes) · D_008.3 MET (2x2 table in D_008_evidence.md: legacy/legacy = anchor; single-demand cells 286/250 dual100; both-demand 0/0) · D_008.4 MET (tests/test_resources_mode_defaults.py 6 passed (M rerun); explicit demand respected + invalid raises covered) · D_008.5 MET (No ledger/reconciliation edits (attribution application gated follow-up); only energy.py + test + evidence files changed by D)

Evidence

Implementation evidence: legacy_project_docs/Handouts/pie_batch11_handouts/D_008_evidence.md (diff summary, test results, parity + 2x2 tables). M independent verification: test_resources_mode_defaults 6 passed; mask_parity_main replay on fixed tree exact vs D_006 anchor hashes.

Status language

Fix complete; D_006 attribution entry in h88_reconciliation.json remains attribution_pending pointer until gated application step. Freeze/D8/D2 RETAINED (ext change is the intended one-line fix in non-frozen ext/).

Open items: Apply D_006 attribution entry to h88_reconciliation.json (gated step, replaces attribution_pending pointer); Packet B implementation close (D_009, parallel track).

Deviations: materials.py needed no edit (shared normalize_mode import) — spec anticipated both files; single-source fix is smaller and safer.
