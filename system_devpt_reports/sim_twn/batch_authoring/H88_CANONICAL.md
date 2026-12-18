# H88 canonical baseline — quote these numbers, never paraphrase

Single source for the H10→current dual-pass collapse figures every council
reviewer cites (IMP-D07: M/G/X quoted 5/512 vs 0/512 vs 0/0 inconsistently).
Sources: `H88_preregistration.md` §Recon facts; `data/reports/h88_reconciliation.json`.

| Quantity | Canonical value | Source |
|---|---|---|
| Archived H10 run | `data/runs/20261111T121059Z-f7aa2e`, n=512, seed 7 | prereg §Recon |
| Archived dual_pass_1000x | **5/512** | prereg §Recon |
| Archived reach_100x | 76.2% | prereg §Recon |
| H83 recheck (current config then, n=512, seed 0) reach_100x | 0/512 | prereg §Recon |
| H88 replay variant `A_archived_s7` (archived config, seed 7, n=512, current engine) dual_pass_1000x | **0/512** | reconciliation `A_archived_s7` |
| Same variant share_reach_1000x / share_reach_100x | 0.0 / 0.0 | reconciliation `A_archived_s7` |
| Sensitivity variant `S_A_archived_s7_s0` max_multiple | 77.5029 | reconciliation sensitivity[0] |
| Archived config vs then-current `model_city.json` | differ ONLY by absent top-level `productivity`/`resources` keys (deep-diff) | prereg §Recon |

Rules: numerator AND denominator always together ("5/512", never bare "5"
or "0/0"); seed always stated (archived 7 vs recheck 0 are different runs);
"0/512" is the H88-replay result on the current engine — the archived
*run output* was 5/512. Root cause remains UNATTRIBUTED (H88 verdict);
no reviewer may cite a different triple without naming its source.
