# D_008 — Resources mode explicitness fix (DRAFT — not approved, no execution)

**Artifacts (planned):** this spec file; implementation evidence added at
execution. **Status: DRAFT.** Drafted 2026-12-18 from D_006 attribution +
IMP-D50/D57. No code edit is authorized by this draft; execution needs its
own operator approval + handout SM.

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
