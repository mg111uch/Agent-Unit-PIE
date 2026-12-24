# IMP_D_R9 — D (DeepSeek) improvement suggestions, round 9 (delta after D_008+D_009)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18/19). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D58 | D_008 edited `ext/resources/energy.py` but evidence says "no frozen path touched" with no pre/post ext/manifest hashes or reviewer sign-off. | Correct wording to "approved ext edit, one line"; record pre/post ext+manifest hashes + independent reviewer sign-off; further frozen diffs need separate approval. | S | high |
| IMP-D59 | Mode-default tests miss partial resources blocks (one mode explicit, other absent under shared normalize_mode). | Cross-key tests: explicit+absent resolves explicit/legacy; empty/None behaves as documented; keep parity assertion. | S | med |
| IMP-D60 | D_007 negative-control expectation too strong: un-simulated corpus nodes also pass `_valid_for_retrieval`; M corrected assertion to discrimination. | Amend design guidance to discrimination property (target present, control absent, unique token) not corpus-wide exclusivity. | S | high |
| IMP-D61 | D_009 runner v1 crashed on singleton close after writes; /tmp loss forced recreation; lifecycle depends on temp state. | Pin approved runner outside /tmp with recorded hash; dedicated DB handle (never close singletons); try/finally cleanup with zero-row SQL proof; record idle+incident outcomes. | M | high |
| IMP-D62 | D_008 acceptance item 4 (ledger pointer) deferred by operator while evidence closes fix — acceptance status ambiguous. | Close as "fix verified; item 4 explicitly deferred to gated attribution-application", cite attribution_pending, open separate named gate item. | S | high |
| IMP-D63 | h88_reconciliation still attribution_pending; REG rows OPEN could be conflated with fix. | Pre-approval field-level diff of reconciliation entry, assert metrics/ledger hashes unchanged, operator approval + independent review/re-probe; record fix does not dispose any REG row. | M | med |

TURN COMPLETE IMP-D-R9 (as reported by D)

## Status 2026-12-19 (applied on operator cycle)

- IMP-D58 — APPLIED: `D_008_evidence.md` addendum corrects wording, records pre/post ext hashes (2ad5c0cc… → 0421bf2b…, 143 files) + manifest unchanged + M reviewer sign-off.
- IMP-D59 — APPLIED: cross-key partial-block tests added (7 resources-mode tests pass).
- IMP-D60 — APPLIED: D_007 design negative-control reframed as discrimination property.
- IMP-D61 — APPLIED: pinned runner `D_009_fixture_runner.py` (sha256 71d2d8bf15570ddf) with try/finally cleanup; rerun RUN_OK rc=0.
- IMP-D62 — APPLIED: D_008 addendum records fix-verified closure with item 4 explicitly deferred to gated application step.
- IMP-D63 — DRAFTED: `D_010_attribution_application.md` field-level diff + acceptance (metrics-unchanged assert, reviewer sign-off, no REG disposition) — awaiting operator approval.
