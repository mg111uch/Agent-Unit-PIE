# What to Build Next, and Which Tools/Modules the Codebase Needs for the Moonshot

> **Date:** 2026-12-10 · Strategist (Level B; docs only). Labels: `DOC` supplied doc · `HIST` agent-reported · `INF` inference · `DER` arithmetic · `EXT` external source accessed 2026-12-10.

## 1. Direct answer (read this first)
**You do not lack code-navigation tools.** You already have a code atlas with FTS search and impact analysis, a capability knowledge graph, a kernel graph viewer, a doc-parity pyramid, a generated State Brief, a freeze guard, CI 12/12 and a dev loop with an autonomy gate `DOC`. Another search, graph or viewer tool would add maintenance, not leverage.

**What the codebase lacks are five *enforcement-and-execution* capabilities.** Each one addresses a failure class that has *already happened* in this project:

| # | Capability | Failure it prevents (evidence) | Adopt or build |
|---|---|---|---|
| 1 | **Policy-as-code + closure verification** — every rule and every “closed” register item maps to an executable check; module-boundary and cycle contracts | H54: a “closed” outbox loop hid an ack-starvation defect; rule fragmentation across PROJECT_RULES / CONTRACT / HANDOVER; CONTRACT forbidden flows enforced by one static test; a circular dependency (`question_ops._pending`) blocked an integration test | **Adopt** Import Linter (BSD; forbidden / layers / independence / acyclic-siblings contracts, transitive) `EXT` + thin rules registry |
| 2 | **Stateful / property-based invariant harness** | example tests (411) cannot explore sequences: stage order, opt-out, idempotency, outbox drain, ledger conservation, kill switch, claim ladder | **Adopt** Hypothesis stateful testing (`RuleBasedStateMachine`, `@invariant`, `@precondition`; MPL-2.0, Python ≥ 3.9) `EXT` |
| 3 | **Units & dimensional consistency at model boundaries** | H17/H20: labour units mismatch, capital-output conversion open, gate G3 fails units, “unit anchors” declared by hand | **Adopt** Pint (BSD; NumPy-aware; custom definitions/contexts) `EXT` — **boundary-only**, never in hot loops (i3) |
| 4 | **Durable experiment orchestrator** | PROJECT_RULES: *4-core i3, offline*; training one at a time; `conda run` wrapper broken for training; blocking agent mode → long Sobol/ensemble runs cannot be queued, resumed or compared | **Build thin** on the existing run store (evaluate Snakemake/doit/huey in a recon memo; adopt only if offline + minimal deps) |
| 5 | **Provenance-stamp completeness** | CONTRACT §5: `model_version`/`data_manifest_version` missing at the economy boundary; `fee_policy_version` defaults `_UNKNOWN` | **Build small** (extend existing stamping) |

These five are **Batch 4 (H55–H59)**. Next in line (Batch 5): mission-to-capability map + kernel decision ledger, test-impact selection with capability↔test traceability, the space/resilience/materials data batch, twin evidence gaps, and offer productization (once D5 is answered).

## 2. The one domain module the moonshot will eventually need (not yet)
**A Technology & Industry Requirements Graph.** Your research question is concrete: *what must be true for a city to reach ~1000× GDP in 50 years (100× lower bar)* (`PROJECT_RULES`). That needs **14.82 %/yr** (100×: 9.65 %/yr). With *sourced* ranges the engine reaches 1000× in **0.0 %** of hybrid samples; the unsourced result required `materials_recycling ≥ 0.998` against observed 1.3–32.7 % `DOC`. The scale index shows India's observed pace at **5.16 %/yr** (3 of 9 pillars), i.e. 1000× in ≈ 137 years at that pace `DER`.

So the productive reading of the moonshot is: **a ranked list of “must-be-true” breakthroughs** (near-closed material loops, energy per capita multiples, productivity growth rates), each with its current observed level, the gap, and the technologies/industries that could close it. *That list is the technology graph's first job* — and it is where FireFlow's supplier/capability graph, the kernel's relation retriever and the engine's `must_be_true` analysis finally meet.
**Recommendation:** keep the ladder **LOCKED** (STR-02 criteria unchanged), but write an **ADR/schema note only** (no code) after D9 is answered, so the future module is designed against the engine's outputs rather than invented.

## 3. What *not* to build now (and why)
| Item | Reason |
|---|---|
| New simulator mechanisms | D8 pending; sourcing removed the 1000× result — gaps are data, units and gates, not mechanisms |
| More code-search / graph / viewer plugins | already 5 plugin UIs; sprawl, no new capability |
| Postgres / distributed infrastructure | no evidence of a bottleneck; corruption root cause fixed; revisit with backup/restore evidence |
| GPU/cloud compute | not constrained by evidence yet; the i3 limit is a scheduling problem first (orchestrator) |
| Space/lunar modelling | no measurable baseline; measurement-only until data exists |
| More revenue machinery | SD-022: human decisions, not code, are the constraint |
| Public marketplace, compute/data markets, social features | frozen |

## 4. How the five tools fit together (architecture for a growing codebase)
```
CONTRACTS (what must hold)   rules registry ── PROJECT_RULES · CONTRACT · HANDOVER · freeze · money/outreach invariants
        │                              │ each rule → enforcing check (test / guard / import contract / manual-flagged)
ENFORCEMENT (it is checked)   Import Linter contracts · stateful invariant tests · units checks · stamp-completeness probe
        │                              │ results land in the State Brief (“unverified closures”, “unenforced rules”)
EXECUTION (work runs)         experiment orchestrator (queue, checkpoint, resume, provenance, CPU budget)
        │
KNOWLEDGE (system knows)      kernel + capability graph + State Brief + decision ledger (Batch 5)
```
Rule of thumb for any future module: **it ships with (a) its contract in the registry, (b) at least one stateful invariant, (c) declared units for every exported quantity, (d) stamps on every outcome, (e) a job type in the orchestrator if it runs longer than a minute.** This is how a 19-module project stays tractable without a human holding the architecture in their head.

## 5. Hardware and compute — what the evidence says
`PROJECT_RULES`: 4-core i3, offline after download, vectorized NumPy. H09: ~373 steps/s at 1e4 agents, ~30 steps/s at 1e5 `DOC`. Implications:
- **Scheduling before hardware.** An orchestrator that runs long jobs unattended, resumes after crashes and leaves one core free turns the same machine into an overnight research instrument.
- **Units must not slow the loop** → Pint at initialisation, gates and reporting; bare NumPy inside.
- **Aggregate / hybrid engines** (already built) remain the path for city-scale and beyond; per-agent 1e6 runs are not the plan.
- A small **second always-on machine** would help *operations* (backup target for D1, timers, nightly cross-process rehearsal) more than it would help research compute. `PRO`.

## 6. Moonshot ladder readiness (honest status)
| Rung | Needs | State | Gate to move |
|---|---|---|---|
| 1 City twin (Kanpur, Delhi) | real feeds, G2/G5 gates, units | skeleton: 3/10 & 4/10 observed fields; gates 1/6 | units layer (H58) → gate recovery; twin evidence gaps (Batch 5) |
| 2 Industrial capability | customers, supplier graph | built, no customers | first pilot (SD-018) |
| 3 India twin | country accounts + city library | 217-country accounts; Scale Index 3/9 | index data batch (space, resilience, materials) |
| 4 Industry/technology graph | requirements graph schema | **not started — ADR only after D9** | D9 + gates ≥ 3/6 |
| 5–7 Space → cislunar → lunar | baselines, models | architecture diagram only; **LOCKED** | STR-02 criteria |

## 7. Governance fixes (cheap, high value)
1. **Amend PROJECT_RULES** with an explicit exception: *economy/FF-track handouts may modify the FireFlow repo with human approval; SIM/TWN/SMDE handouts may not* (SD-029). Today the rule and the practice disagree and reports say “no conflicts”.
2. **D6 is resolved** (CONTRACT approved 2026-11-14); update the decisions registry.
3. **Closure rule:** an item may be marked closed only with a named executable check (H55 enforces it).
4. **Guardrail pre-registration** before the next index run: one primary variant per concern, declared in advance (SD-030).

## 8. Sources used (`EXT`, accessed 2026-12-10)
Hypothesis docs (stateful testing, MPL-2.0, Python ≥ 3.9) · Import Linter docs (BSD; forbidden/layers/independence/acyclic-siblings; transitive analysis via grimp) · Pint on PyPI (0.26.2, BSD, NumPy support, minimal dependencies). Choices are `PRO`; each handout requires a recon check of offline installability and licence before adoption, and **human approval to add any dependency**.
