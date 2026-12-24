# D_010 — Attribution application to h88_reconciliation.json

**Status: EXECUTED 2026-12-18** under operator approval ("approved").
Applied by M: `attribution_pending` replaced by `attribution`
(ATTRIBUTED (D_006, iteration 125), commit `787545e`); metrics subset
sha256 `8a2596faca033753` identical pre/post (asserted programmatically);
file sha256 `35b1d3a61046352a…`. Evidence re-probed ok:true after token
cleanup (recorded in D_006 evidence addendum lineage). Independent
reviewer sign-off requested from D (IMP round 10). This application
disposes NO REG-01…26 row (IMP-D63).

**Independent sign-off (IMP-D64/D65, recorded 2026-12-19):** D (DeepSeek)
SIGN-OFF on all three checks — (a) content matches D_006 evidence, paths
exist, prereg sha matches, packet_probe ok:true rc=0; (b) register
unchanged (26 rows none disposed), ledger untouched; (c) metrics subset
recomputed `8a2596faca033753`, file then `35b1d3a61046352a`.
Probe record (IMP-D65): command `python scripts/dev/packet_probe.py
--artifact legacy_project_docs/Handouts/pie_batch11_handouts/D_006_evidence.md
--canonical system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md`
→ ok:true rc=0 after token cleanup (2026-12-19).

**Normalization (IMP-D66, 2026-12-19):** undocumented truncated
`applied_from_pointer` field removed by M bookkeeping edit; metrics sha
unchanged `8a2596faca033753`; file sha256 now `e5467a12ad453df8…`
(supersedes sign-off file hash; metrics identical). Rollback (IMP-D68):
pre-change copy was not retained — reconstruct pointer version by
swapping `attribution` back to `attribution_pending` with the status text
recorded in the IMP-D48 insertion (see D_006 evidence addendum) and
re-asserting metrics sha `8a2596faca033753`.

**Current state:** `data/reports/h88_reconciliation.json` carries
`attribution_pending` pointer (added 2026-12-18, metrics byte-unchanged,
asserted programmatically at insertion).

**Proposed field-level change (exact):**
1. REPLACE key `attribution_pending` with `attribution`:
   - `status`: `ATTRIBUTED (D_006, iteration 125)`
   - `commit`: `787545e`
   - `mechanism`: ENERGY+MAT demand-mode defaults when `resources` block absent
   - `evidence`: `legacy_project_docs/Handouts/pie_batch11_handouts/D_006_evidence.md`
   - `diff_analysis`: `legacy_project_docs/Handouts/pie_batch11_handouts/D_006_diff_analysis.md`
   - `preregistration_sha256`: `a8b1c7aaa43cf2ede493955d6e5bd723967544aeba6d2beb9619b92b2f4c9736`
2. All other keys (`variants`, `sensitivity`, `sensitivity_on`, `preregistration`,
   `handout`) byte-identical — asserted by before/after JSON comparison script.

**Acceptance for the gated execution:**
1. Field-level diff shown above applied exactly; metrics subset unchanged (asserted).
2. `packet_probe` on D_006 evidence still ok:true after application.
3. Independent reviewer sign-off recorded (name/role + date).
4. Explicit statement recorded: attribution application dispositions NO
   REG-01…26 row and authorizes no engine/config change (fix itself was
   D_008, already closed; this step is ledger bookkeeping only).

**Rollback:** restore prior file content (pointer version) — single-key swap.
