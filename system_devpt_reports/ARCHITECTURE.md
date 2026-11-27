# Combined Project — Single Architecture Diagram

**Status:** conceptual / target architecture, synthesized from the ten diagrams in
`system_devpt_reports/FeatureIdeas.md` (lines 30–295). It is **not** a claim that
every block is implemented; capability status stays in each module's `status.md`.
Source diagrams: PIE split (30–65), economic loop (67–95), cognition↔FireFlow
(96–128), gateway→settlement (131–169), industrial/space path (171–189),
development orchestrator (190–205), universal research loop (207–227), city
adapters (229–245), common city pipeline (247–265), observe→act loop (267–295).

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ REAL WORLD                                                                  │
│ users · firms · cities (Kanpur / Delhi) · goods · data · compute ·           │
│ technology · space / lunar resources (water · oxygen · methane)              │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ observe / act
┌──────────────────────────────────▼───────────────────────────────────────────┐
│ FIRE FLOW                                                                    │
│ identities · marketplace · contracts · payments · tasks · workers ·          │
│ businesses · data · compute · evidence      (multi-user chat rooms)         │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ PIE ↔ FIRE FLOW API / GATEWAY
        ┌──────────────────────────┼──────────────────────────┐
        ▼                          ▼                          ▼
      CRM                       TASKS                      MARKETS
        │                          │                          │
    CUSTOMER                    WORKERS                    SUPPLIERS
        └──────────────────────────┼──────────────────────────┘
                                   ▼
       CONTRACT → ESCROW → EXECUTION → VERIFICATION → SETTLEMENT → LEDGER
                                   │
                                   ▼
                        ECONOMIC RESULT → ENTERPRISE TWIN
                                   │
┌──────────────────────────────────▼───────────────────────────────────────────┐
│ AGENT UNIT / PIE                                                             │
│  COGNITION (kernel owns cognition):                                          │
│    research · reasoning · planning · simulation · ranking · learning         │
│    knowledge + hypotheses · debate / belief tracking                        │
│  EXECUTION: opportunity engine · capital allocation · economy                │
│  DEV ORCHESTRATOR: Agent → Orchestrator → {Kernel ⇄ Simulator, Git}          │
│                    → Development → Development Learning ↺                   │
│  UNIVERSAL RESEARCH LOOP:                                                   │
│    incremental (parameter/code) | search (candidate) | leap (architecture)    │
│    → experiment → evidence → knowledge → research-prior update               │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼───────────────────────────────────────────┐
│ DIGITAL / ECONOMIC TWIN LAYER                                                │
│  ECONOMIC TWIN                                                               │
│  CITY TWIN: Kanpur (KMC/UP) + Delhi (DDA) adapters → canonical schema        │
│             → calibration → popula_dyn → historical test → policy experiment │
│             → kernel knowledge graph                                        │
│  SPACE TWIN: technology graph → space economy → lunar economy → ISRU         │
│             {water · oxygen · methane}                                      │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   ▼
                       OPPORTUNITY DISCOVERY
                          ┌────────┴────────┐
                     SIMULATE            EXECUTE
                          └────────┬────────┘
                                   ▼
                       MEASURE RESULT → LEARN / SCALE
                                   │
     ┌─────────────────────────────┴─────────────────────────────┐
     ▼                                                           ▼
  PIE (updated knowledge/priors)                        enterprise twin / ledger
     └─────────────────────────────┬─────────────────────────────┘
                                   ▼
                 FIRE FLOW → REAL WORLD  (feedback loop closes)
```

## Reading the diagram

- **Downward flow** = observation → cognition → simulation → execution → result.
- **↺ / feedback loop** = evidence updates knowledge, priors and the enterprise
  twin; FireFlow acts back on the real world.
- **Gateway** = the only execution bridge between PIE and FireFlow
  (CRM / TASKS / MARKETS → contract lifecycle → ledger).
- **Twin layer** = shared canonical models (economic, city, space) that feed
  opportunity discovery rather than separate per-domain pipelines.
- Debate outcomes and agent proposals remain advisory; they do not mutate code
  or the kernel directly (approval gate from `FeatureIdeas.md` chat 2).
