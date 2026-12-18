# Architecture review — Muse (council turn, pre-authoring)

Reviewer: Muse (Ember) · Role: ARCHITECTURE REVIEWER (not the Batch 11 author;
Claude blocked on free-tier output limit, standby sequence Muse → Gemini → Grok)
· Inputs: `organism_architecture/{architecture_map,gaps_uncertainties,decision_backlog}.md`,
Batch 10 combined report, H88/H89 outcomes. Labels per COMMON_INSTRUCTION.

## Verdict (one screen)

The organism is **fully mapped on paper (32/32 responsibilities, every one
"partial") and not yet looping in reality** (`DOCUMENTED`). Batch 11 should
NOT add modules. Four binding constraints, in leverage order:

1. **No live reality loop.** FireFlow disconnected, outreach sink, orchestrator/
   revenue systemd units disabled, workers human-triggered (`VERIFIED` state
   brief via ORG-G16/G17). Without one end-to-end live chain (source → vault →
   kernel → decision), C2/A1/A5 remain conceptual.
2. **The scientific core cannot reproduce its own headline.** H88: archived H10
   config on today's engine reaches 0/512 dual-pass (max 74× < 100); every
   config axis exonerated by pre-registered replay — engine drift, unattributed
   (`HIST`, H88 §10). Until a reaching envelope is restored, R-10/11/12 requireds
   and the H14 bounds stay NOT AVAILABLE, and gate claims rest on a stale run.
3. **No pillar has an ACTIVE measure capability** (`VERIFIED`, H89 matrix):
   `sim.capability_index` is PARTIALLY_ACTIVE (3/9 pillars, space BLIND) and
   upgrading it needs a recorded human approval (89-8 rule). The organism
   largely cannot measure what it claims to govern.
4. **Governance is human-coordinated, not C1-coordinated.** All P0 decisions
   ORG-D01…D07 are PROPOSED (`DOCUMENTED`); no single strategic-coordination
   owner exists (ORG-G01). This is workable now, but every new centre/loop
   added before D01/D02 lands multiplies ambiguity.

## Structural gaps (evidence-labelled)

| # | Gap | Evidence | Consequence |
|---|---|---|---|
| 1 | Scientific reproducibility broken (engine drift since 2026-11-11) | H88 replay A–F+S (`HIST`) | Ledger requireds frozen; G-gate claims stale |
| 2 | Reality loop open at every joint (FF, ingestion, schedulers) | ORG-G16/G17 (`VERIFIED`) | A1/A5/A6 cannot demonstrate feedback |
| 3 | Kernel interface set has no stable-contract inventory (88 caps, owner-group level only) | ORG-G02/G22 (`DOCUMENTED`) | New centres risk building on dormant paths |
| 4 | Homeostasis measures but does not act: backup stale 52.5h, OFF_MACHINE unsatisfied, yet no threshold/response fired | ORG-G09/G10 (`VERIFIED`) | M8/M10 are dashboards, not regulation |
| 5 | Canonical-doc conflicts persist (store ownership, counts 53/54/55, stale snapshots) | ORG-G04/G18 (`CONFLICT`) | Planners misassign systems of record |

## Candidate changes for the Batch 11 author (adopt/reject; Muse does not author)

| ID | Change (one handout-sized slice) | Traces | Effort/Risk |
|---|---|---|---|
| AC-M01 | **Engine-drift bisection**: restore a reaching dual-pass envelope vs H10-era engine; then re-extract R-10/11/12 requireds | ORG-G13, A3/C4 | M / Med (needs approval; git-history work) |
| AC-M02 | **Kernel interface inventory**: generated per-interface consumer evidence + stability classes (docs-only generator, no new engine) | ORG-D02, ORG-G02/G03/G22 | S–M / Low |
| AC-M03 | **One live loop**: enable orchestrator worker + exactly one approved source→vault→kernel chain, end-to-end fixture + negative control; D2 sink respected (no money/outreach) | ORG-D12, ORG-G16/G17 | M / Med |
| AC-M04 | **Measure-activation decision pack**: approve/reject `sim.capability_index` ACTIVE upgrade + name first additional computable pillar | ORG-G21, H89 matrix | S / Low (decision; code only if approved) |
| AC-M05 | **Homeostasis baselines v1**: baseline-before-target thresholds from existing brief signals; first wired response = backup-staleness escalation (timers enable) | ORG-D08, ORG-G09/G10 | S / Low |
| AC-M06 | **Decision-rights map** (ORG-D01): one page — who decides what across C1/C5/C8, escalation path; docs-only | ORG-G01/G23 | S / Low |

PDI (one): **PDI-M01** — record standby-author availability as data
(`council/AGENT_AVAILABILITY.md` exists; wire its PASS/FAIL per member into
the Council tab). The ≤2,000-word budget + `author_fallback` node already
landed this session (`DOCUMENTED`); availability is the missing input.

## Do-not-change guardrails

- No new coordinator, planner, or shared-ingestion service (ORG-D01/D04/D05
  reuse-first); one persistence path (SQLite) stands.
- D2/D3/D5/D10 intact (sink-only, caps, ICP, manual pilot); D8 mechanism
  freeze + strike held — AC-M01 restores reproducibility, it does not spend
  strike 2 or tune mechanisms.
- FireFlow remains money/system-of-record outside PIE (CONTRACT §1 precedence).

## Questions for Gemini / Grok turns

1. Is AC-M01 really first, or does AC-M03 (live loop) outrank it — can the
   organism learn from reality while its science core is non-reproducing?
2. AC-M04: is ACTIVE-upgrading the CCI index honest today, or does
   PARTIALLY_ACTIVE correctly reflect 3/9 coverage?
3. Any P0 decision (ORG-D01…D07) you would force before Batch 11 handouts
   touch C1/C5/C2 at all?

TURN COMPLETE ARCH-MUSE
