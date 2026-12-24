# Batch 11 council-cycle optimization suggestions (merged M + D, 2026-12-19)

Sources: M analysis (this session) + D retrospective OPT-D01…D08
(persistent subagent `ses_d7dbf240affeV9O529szn91C4m`). Status: PROPOSED —
apply on operator approval, ideally as one optimization patch before Batch 12.

## Convergent priorities (both agents)

1. **Scripted close transaction** (OPT-D01/D02 + M6): one command syncs
   statuses/supersession/open-items across artifacts, records pack +
   changed-paths + rollback hashes, runs probe bundle (packet_probe +
   symbols + require-field + ledger paths), fails on contradictions.
   Batch 11 needed manual post-close edits/re-probes (IMP-D44, D64–D68).
2. **Kickoff gate + decision packet** (OPT-D03/D08 + M10): start-node
   preflight script requiring copied open-actions/IMP index with
   applied/open markers + operator ack/waiver for unresolved P0 gates;
   one grouped-by-authority decision packet with write-back targets
   (`decisions.json`/register) instead of 22 scattered rows.
3. **Roster/standby preflight** (OPT-D07 + M1): quota/availability check at
   context bind; `member_unavailable → author_fallback` edge (today only
   `output_limit`); standby series/role recorded before drafting; skipped
   members marked in traceability.
4. **Turn bundle manifest** (OPT-D06 + M8): `council_turn_init` emits
   artifact paths, paste targets, status skeleton, required-probe command;
   prevalidate blanks; one-command evidence snapshot (freeze+manifest+hashes).
5. **Subagent tooling** (OPT-D05 + M5): per-run tool card DONE this cycle;
   remaining — shell wrappers (`sm_overview.py`, `tree_hash.py` CLIs),
   digest schema/availability snapshot, Code-Mode call counting DONE
   (stats regenerated 2026-12-18), read-only analysis wrappers.
6. **IMP automation** (OPT-D04 + M3): mechanical hygiene auto-appended with
   applied+verified receipts; IMP reserved for judgement; batch-apply per
   cycle close instead of per-round turns.

## M-only

7. **Kernel `rename-node`** op in topic_ops (D_001 rename needed delete+rewrite).
8. **Parallel dispatch default** for independent packets (A/B ran serially).
9. **Single-track council state:** retire `batch_authoring` rotation reads
   for council cycles (patched mid-flight this cycle).
10. **Ledger-value probe** `--ledger-check` JSON-path asserts (R-05 needed
    manual spot-check; partially covered by OPT-D02 probe bundle).
