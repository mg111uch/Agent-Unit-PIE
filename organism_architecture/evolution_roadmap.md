# PIE Organism Evolution Roadmap

**Document:** `organism_architecture/evolution_roadmap.md`  
**Status:** FINAL — approved as shared architecture reference (2026-12-15); phases remain Proposed/Exploratory  
**Scope:** Strategic architecture and evolutionary implementation roadmap  
**Planning horizon:** 3–5 years, adaptive  
**Related document:** `organism_architecture/organism_blueprint.md`

---

## 1. Purpose

This roadmap defines how PIE can evolve toward the organism architecture described in `organism_blueprint.md`.

Its purpose is to translate the organism's conceptual design into a staged, measurable and controlled evolution of PIE's existing systems.

It must answer:

1. What capabilities already exist?
2. Which capabilities are incomplete, disconnected, dormant or missing?
3. Which existing modules should be extended or integrated?
4. Which architectural changes are justified?
5. What should be documented before code changes begin?
6. What sequence minimizes risk and maximizes strategic value?
7. How will each stage be verified?
8. How will PIE learn from real-world outcomes and improve?

The roadmap is not an instruction to implement every biological concept as a software module. The organism model is a way to organize responsibilities and guide evolution, not a mandate to reproduce biology literally.

## 2. Strategic direction

### 2.1 Long-term identity

PIE aims to evolve into a universal Pattern Intelligence Engine and autonomous digital organization capable of:

- Perceiving and understanding complex environments.
- Acquiring, organizing and validating knowledge.
- Discovering patterns, relationships and causal mechanisms.
- Building scientific models and digital twins.
- Predicting outcomes and evaluating scenarios.
- Planning and coordinating complex missions.
- Creating and operating specialized agents and systems.
- Performing useful economic and operational activities.
- Learning from measured outcomes.
- Improving its own architecture and capabilities under human governance.

The long-term ambition is not simply to create a larger collection of agents. It is to develop a coherent intelligence-and-action system that can turn observations into reliable decisions and measurable real-world outcomes.

### 2.2 Evolutionary principle

The central development principle is:

**Connect and strengthen existing capabilities before creating new engines.**

A missing capability does not automatically justify a new module. First evaluate whether it can be provided by:

1. An existing module.
2. An extension of an existing module.
3. An interface or integration between existing modules.
4. A reusable shared service.
5. A new specialist module, only when the preceding alternatives are inadequate.

### 2.3 The reality-feedback cycle

The long-term operating cycle is:

**Reality → Perception → Knowledge → Models → Prediction → Decisions → Execution → Measurement → Learning**

Each transition must have an identifiable mechanism, responsible component, evidence trail and verification method.

The cycle should progressively become operational rather than remain a conceptual architecture diagram.

## 3. Roadmap governance and evidence rules

### 3.1 Evidence classifications

Every significant roadmap statement must use an appropriate evidence classification.

| Classification | Meaning |
|---|---|
| DOCUMENTED | Described in an available project document. |
| VERIFIED | Supported by documented implementation or test evidence. This does not imply independent source-code inspection by a planning agent. |
| INFERRED | Reasonable conclusion derived from available evidence. |
| PROPOSED | Recommended future work awaiting approval. |
| UNKNOWN | Insufficient evidence to establish the current state. |
| CONFLICT | Available sources disagree. |

Planning agents without source-code access must not describe a documented capability as independently verified.

### 3.2 Work-status classifications

Roadmap activities must also be distinguished by approval status.

- **Existing:** Already documented as part of PIE.
- **Adopted:** Explicitly approved by the human development director.
- **Proposed:** Recommended but awaiting approval.
- **Exploratory:** A potential future direction requiring research or experimentation.
- **Rejected:** Explicitly declined or superseded.
- **Blocked:** Cannot proceed until a prerequisite is satisfied.

Previous planning recommendations are not automatically adopted work.

### 3.3 Decision authority

| Participant | Responsibility |
|---|---|
| Human Development Director | Final authority over mission, architecture, priorities and implementation approval. |
| External Development Council | Independent architecture, research, review and challenge. |
| Coding agent | Source-code inspection, implementation, technical verification and completion reports. |
| PIE internal intelligence | Future internal coordination, learning and architecture-evolution capabilities. |

The external Development Council is independent of PIE's internal organism. It must not be treated as one of PIE's cognitive centres or internal modules.

### 3.4 Change-control principles

1. Preserve approved architecture decisions and their rationale.
2. Do not silently rewrite approved handouts or historical records.
3. Record amendments as separately identifiable proposals.
4. Require human approval before implementation.
5. Maintain a recoverable baseline before high-risk changes.
6. Keep implementation evidence separate from planning-agent conclusions.
7. Revisit decisions when new evidence materially changes their assumptions.

## 4. Evolution strategy

Three possible strategies should be considered.

| Strategy | Description | Advantages | Risks |
|---|---|---|---|
| Conservative | Strengthen documentation, reliability and existing integrations before adding capabilities. | Lower disruption and easier verification. | Slower capability expansion. |
| Balanced | Strengthen existing systems while selectively developing missing shared capabilities. | Combines measurable progress with architectural evolution. | Requires disciplined prioritization. |
| Aggressive | Rapidly create new engines, autonomous workflows and broad capabilities. | Potentially faster capability expansion. | Higher complexity, integration and reliability risk. |

**Recommended planning baseline: Balanced.**

This is a proposal, not an approved implementation decision. The actual choice should be reviewed against the organism blueprint, existing module capabilities and implementation evidence.

## 5. Evolution phases

The phases below describe a recommended sequence. They are readiness-based, not calendar commitments. A phase may overlap another only when dependencies, ownership and integration boundaries are clear.

### Phase 0 — Establish the organism architecture baseline

**Type:** Documentation and architecture validation  
**Priority:** Foundational  
**Status:** Proposed

**Objective**

Establish a reliable relationship between the conceptual organism model and PIE's existing architecture.

**Activities**

1. Finalize the organism blueprint.
2. Map the three hearts, nine cognitive centres and eight capability arms to existing modules and documented responsibilities.
3. Identify duplicate responsibilities and unclear ownership.
4. Identify capabilities that exist but are disconnected.
5. Identify dormant, incomplete and missing capabilities.
6. Document module dependencies and communication boundaries.
7. Reconcile conflicting or outdated architecture documents.
8. Establish an architecture decision register.
9. Identify which concepts are responsibilities, shared services, modules or future research areas.
10. Define the minimum evidence needed to move each proposal into implementation.
11. Reuse existing canonical artefacts (`state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `deliverable_audit.md`, `rules_registry.json`) as inputs before creating new inventories.

**Deliverables**

- Approved organism blueprint.
- Current architecture map.
- Capability-to-module mapping.
- Module ownership and interface register.
- Dependency and integration map.
- Gap and uncertainty register.
- Prioritized architecture decision backlog.

**Acceptance criteria**

- Every organism responsibility has a documented treatment.
- Existing modules are mapped using supporting documentation.
- Unknown and conflicting information is explicitly recorded.
- No new module is proposed without an alternatives assessment.
- The blueprint and roadmap do not contradict approved architecture decisions.

**Readiness gate**

Human approval of the architecture baseline.

---

### Phase 1 — Activate the existing organism

**Type:** Documentation, integration and selective code changes  
**Priority:** Very high  
**Status:** Proposed

**Objective**

Make PIE's existing capabilities operate as a coherent system rather than a collection of isolated modules.

**Activities**

1. Identify existing modules that already implement organism responsibilities.
2. Identify dormant capabilities and determine which have meaningful consumers.
3. Define the minimum interfaces required for communication.
4. Establish explicit ownership of shared data and operational state.
5. Identify duplicated functionality and unnecessary parallel implementations.
6. Connect high-value capabilities through tested integration paths.
7. Establish observable execution and failure reporting.
8. Ensure central coordination does not unnecessarily eliminate specialist autonomy.

**Important constraint**

Do not activate every dormant capability merely to increase an activation percentage. Activate capabilities only when a real use case, consumer and verification method exist.

**Deliverables**

- Updated module capability registry.
- Interface and ownership contracts.
- Integration specifications.
- Activation plans for selected dormant capabilities.
- Integration test specifications.
- Updated architecture and dependency documentation.

**Acceptance criteria**

- Selected capabilities have identifiable consumers.
- Module ownership and data contracts are documented.
- Integration paths can be tested independently.
- Failures can be detected and attributed.
- Existing functionality is not silently duplicated.
- Integration changes have regression and recovery procedures.

**Readiness gate**

Demonstration of at least one complete, evidence-backed cross-module workflow.

---

### Phase 2 — Establish the reality-to-intelligence feedback loop

**Type:** Integration and operational capability  
**Priority:** Very high  
**Status:** Proposed strategic initiative

**Objective**

Enable PIE to ingest real operational observations, convert them into persistent intelligence and use the resulting knowledge to improve subsequent decisions.

This phase is the practical foundation for the organism's perception, memory, planning, execution and adaptive capabilities.

**Proposed integration**

| Existing system | Intended responsibility |
|---|---|
| Kernel | Persistent observations, events, signals, relationships and learning. |
| Economy | Opportunity evaluation, economic decisions, resource allocation and outcomes. |
| Agent runtime | Task coordination, scheduling, execution and approvals. |
| FireFlow | Operational task execution, payment workflows and delivery evidence. |
| Digital Twins | Updating models from verified observations and outcomes. |

The exact contracts and responsibilities must be reconciled against current module documentation before implementation.

**Workstream A — Operational event integration**

1. Identify a concrete operational event generated by an existing workflow.
2. Define its event schema, source identity and provenance.
3. Establish reliable delivery into the Kernel.
4. Support duplicate detection and idempotent replay.
5. Make the event retrievable by the appropriate intelligence components.
6. Verify that the event can be traced to its original operation.

**Initial demonstration candidate**

A real FireFlow task and a test-mode payment should produce traceable operational events that become retrievable in the Kernel.

This is a proposed demonstration, not a claim that the integration currently exists.

**Workstream B — Operational and financial controls**

1. Define transaction and settlement ownership.
2. Establish reconciliation procedures.
3. Define backup and restore requirements.
4. Establish operational failure handling.
5. Provide a manual recovery path where automation is unavailable.
6. Ensure financial operations are auditable.

**Workstream C — Outcome feedback**

1. Record task completion and failure outcomes.
2. Associate outcomes with the decisions and resources that produced them.
3. Make the outcomes available to relevant analytical components.
4. Identify patterns and recurring failures.
5. Feed verified observations into relevant models and planning processes.

**Deliverables**

- Event integration contract.
- Operational event bridge.
- Provenance and idempotency rules.
- Financial and operational control specifications.
- Integration and recovery tests.
- Outcome feedback specification.

**Acceptance criteria**

- A selected real operational workflow produces a traceable event.
- The event is persistently retrievable.
- Duplicate replay does not create duplicate logical outcomes.
- Failed delivery is observable and recoverable.
- The original operation can be traced from the stored evidence.
- Financial and operational records can be reconciled.

**Readiness gate**

A complete end-to-end demonstration with documented evidence, failure handling and human-approved operating boundaries.

---

### Phase 3 — Develop economic self-sustainability

**Type:** Operational, economic and organizational capability  
**Priority:** Very high  
**Status:** Proposed

**Objective**

Move PIE from primarily developmental activity toward repeatable, measurable economic value.

Economic self-sustainability is important because it can support compute, infrastructure, research, tools and further development.

**Workstream A — First commercial delivery**

1. Identify a specific customer problem.
2. Define a deliverable that PIE can reliably produce.
3. Establish scope, cost and delivery expectations.
4. Use an approved operational workflow.
5. Include independent quality verification.
6. Capture customer acceptance or documented rejection.
7. Record actual delivery cost and economic outcome.

A first paid pilot is a candidate milestone, not an assumed commitment to a particular market or product.

**Workstream B — Repeatable delivery**

1. Analyze the first delivery.
2. Identify reusable workflows.
3. Improve estimation and quality controls.
4. Measure delivery time and cost.
5. Track customer feedback and repeat demand.
6. Identify where specialist agents can safely automate work.

**Workstream C — Economic intelligence**

Progressively develop the ability to:

- Discover opportunities.
- Estimate costs and expected returns.
- Compare alternative uses of resources.
- Monitor actual economic performance.
- Detect unsustainable activities.
- Recommend changes to the operating strategy.

**Deliverables**

- Commercial opportunity assessment.
- Delivery and quality-control workflow.
- Unit-economics measurement.
- Revenue and cost reporting.
- Repeatability assessment.
- Economic decision evidence.

**Acceptance criteria**

- A defined deliverable has measurable acceptance criteria.
- Actual costs and outcomes are recorded.
- Quality is independently assessed.
- Economic performance is distinguishable from projections.
- Repeatability is evaluated using evidence rather than assumptions.

**Readiness gate**

Human approval of the operating model and demonstrated evidence of sustainable or improving unit economics.

---

### Phase 4 — Build scientific and environmental intelligence

**Type:** Research, modelling, simulation and validation  
**Priority:** High  
**Status:** Proposed

**Objective**

Strengthen PIE's ability to understand complex environments through evidence-based scientific modelling.

This phase develops the organism's scientific intelligence, perception, memory and planning capabilities.

**Workstream A — Evidence acquisition**

Progressively establish reusable mechanisms for:

1. Connecting external data sources.
2. Normalizing incoming information.
3. Resolving entities and relationships.
4. Detecting duplicates and inconsistencies.
5. Recording provenance and confidence.
6. Tracking freshness and data limitations.
7. Representing observations in the appropriate knowledge systems.

A general Reality Ingestion Engine is a long-term architectural possibility. Initially, implement the smallest ingestion mechanisms needed by approved operational use cases.

**Workstream B — Scientific modelling**

1. Define explicit model objectives.
2. Identify measurable variables.
3. Acquire and validate source data.
4. Document assumptions and causal hypotheses.
5. Compare alternative model structures.
6. Test against historical observations.
7. Use out-of-sample validation where applicable.
8. Run multiple seeds and sensitivity experiments when appropriate.
9. Record uncertainty and model limitations.
10. Preserve reproducible experiment configurations.

**Workstream C — City digital twins**

Kanpur and other selected environments can serve as scientific modelling domains.

Potential areas include:

- Water systems.
- Energy.
- Air quality.
- Infrastructure.
- Population and spatial dynamics.
- Economic activity.
- Public services.

These are candidate research domains, not an instruction to implement all domains simultaneously.

**Acceptance criteria**

- Model inputs have traceable sources.
- Assumptions are explicit.
- Validation is independent of model fitting where appropriate.
- Out-of-sample performance is reported.
- Sensitivity and uncertainty are evaluated.
- Model limitations are documented.
- Predictions are compared with subsequent observations when possible.

**Readiness gate**

A selected model demonstrates reproducible results and useful predictive or explanatory performance against an appropriate baseline.

---

### Phase 5 — Develop homeostasis, resilience and immune capabilities

**Type:** Reliability, security and operational governance  
**Priority:** High  
**Status:** Proposed

**Objective**

Enable PIE to maintain stable operations, detect abnormal conditions and recover safely.

The biological mechanisms of homeostasis and immunity should be implemented as practical engineering capabilities rather than decorative architectural concepts.

**Workstream A — Homeostasis**

Monitor relevant operating variables, such as:

- Compute and API expenditure.
- Agent availability.
- Task completion and failure rates.
- Memory and context utilization.
- Knowledge freshness.
- Queue backlogs.
- Infrastructure availability.
- Economic performance.
- Technical debt.

The system should progressively learn acceptable operating ranges and detect deviations.

**Workstream B — Resilience**

1. Detect failed or stalled operations.
2. Support safe retries.
3. Isolate failing components.
4. Preserve recoverable state.
5. Support backup and restoration.
6. Provide degraded operating modes.
7. Recover from unavailable providers and external dependencies.

**Workstream C — Security and integrity**

1. Validate external inputs.
2. Protect against malicious instructions in retrieved content.
3. Restrict agent permissions.
4. Audit sensitive actions.
5. Detect abnormal tool use.
6. Protect critical data and operational records.
7. Isolate compromised or untrusted components.
8. Maintain evidence for investigation and recovery.

**Workstream D — Resource metabolism**

Define budgets for:

- Compute.
- Time.
- External API expenditure.
- Storage.
- Data acquisition.
- Human attention.

Resource allocation should be based on mission priority, expected value, risk and available capacity.

**Acceptance criteria**

- Critical operational conditions are observable.
- Failure states have documented responses.
- High-risk actions have appropriate approval boundaries.
- Recovery procedures are tested.
- Resource expenditure is measurable.
- Security incidents and integrity failures are auditable.

**Readiness gate**

Demonstrated recovery from selected failure scenarios without loss of critical state or unauthorized execution.

---

### Phase 6 — Controlled adaptation and evolutionary intelligence

**Type:** Advanced architecture and self-improvement  
**Priority:** Medium to high, dependent on earlier maturity  
**Status:** Exploratory / Proposed

**Objective**

Enable PIE to identify capability gaps, propose architectural improvements, evaluate alternatives and evolve through controlled experiments.

This phase must not grant uncontrolled authority to modify its own production architecture.

**Workstream A — Architecture intelligence**

1. Maintain an up-to-date architecture and dependency graph.
2. Compare documented architecture with implementation evidence.
3. Detect duplicated responsibilities and circular dependencies.
4. Identify missing interfaces and capability gaps.
5. Evaluate alternative designs.
6. Score proposals against strategic impact, cost, reliability and maintainability.
7. Produce human-reviewable architecture proposals.

**Workstream B — Dynamic specialist assembly**

Investigate whether PIE should dynamically create or assemble specialist agents based on:

- Mission requirements.
- Required expertise.
- Available models and tools.
- Expected cost.
- Reliability.
- Permission boundaries.
- Existing specialist capabilities.

Dynamic assembly should reuse existing agents and capabilities where practical rather than create unnecessary agents.

**Workstream C — Evolutionary laboratory**

1. Create isolated experimental environments.
2. Define hypotheses and success criteria.
3. Compare alternative implementations.
4. Run controlled benchmarks.
5. Record experiment results.
6. Evaluate operational and security risks.
7. Require approval before production promotion.
8. Support rollback to a known-good state.

**Workstream D — Controlled regeneration**

Investigate safe replacement and repair of failing components while preserving:

- Data.
- Configuration.
- Interfaces.
- Provenance.
- Audit history.
- Recovery capability.

**Acceptance criteria**

- Proposals are supported by evidence and alternatives.
- Experiments are reproducible.
- Production and experimental environments are isolated.
- Promotion requires explicit approval.
- Failed experiments can be discarded safely.
- Architecture decisions remain traceable.

**Readiness gate**

Human-approved demonstration of a complete proposal → experiment → evaluation → approval → controlled deployment cycle.

---

### Phase 7 — Expand environmental and organizational intelligence

**Type:** Long-term research and capability expansion  
**Priority:** Long-term  
**Status:** Exploratory

**Objective**

Expand PIE's intelligence beyond individual workflows and projects toward complex multi-system environments.

Potential directions include:

- Organizations and enterprises.
- Cities and infrastructure.
- Regional and national economies.
- Human and population systems.
- Environmental systems.
- Technology ecosystems.
- Markets and industries.
- Natural resources.
- Space infrastructure and long-horizon missions.

The ambition is to develop interconnected models that can explain relationships across multiple domains.

**Constraints**

1. Each domain must have a clear research or operational objective.
2. Models must distinguish observations from assumptions.
3. Cross-domain relationships must be evidence-based.
4. Simulations must be validated against appropriate observations.
5. Uncertainty must remain visible.
6. Ethical, legal and safety boundaries must be respected.
7. No large-scale simulation should be justified solely by architectural ambition.

**Readiness gate**

A selected domain demonstrates validated models, useful decision support and a sustainable evidence-acquisition process.

---

## 6. Cross-phase capability evolution

The organism's biological mechanisms should develop progressively across phases.

| Organism mechanism | Initial treatment | Mature capability |
|---|---|---|
| Three hearts | Document responsibility and ownership boundaries. | Coordinated cognition, action and resource management. |
| Nine cognitive centres | Map responsibilities to existing modules. | Distributed specialist intelligence with central strategic coordination. |
| Eight arms | Identify existing capability groupings. | Goal-driven capability orchestration. |
| Chromatophores | Define operating modes and permissions. | Context-aware adaptation of system behaviour. |
| Papillae | Modular interfaces and replaceable components. | Dynamic capability composition. |
| Suckers | Fine-grained input and interaction mechanisms. | Distributed sensing and evidence acquisition. |
| Ink defence | Failure isolation and incident records. | Safe threat containment and forensic recovery. |
| Soft body | Modular architecture and adapters. | Flexible restructuring within stable contracts. |
| Regeneration | Backup, restore and replacement procedures. | Controlled self-repair and component replacement. |
| Jet propulsion | Safe mode and emergency response. | Coordinated emergency operation. |
| Homeostasis | Operational metrics and thresholds. | Adaptive resource and reliability regulation. |
| Immune system | Input validation and access controls. | Continuous integrity and threat monitoring. |
| Metabolism | Resource budgets. | Mission-aware resource allocation. |
| Evolutionary laboratory | Isolated tests and benchmarks. | Controlled architectural experimentation. |
| Ecological intelligence | Domain-specific environmental models. | Connected multi-domain environmental understanding. |

These capabilities should not be implemented as separate modules by default. Their placement should be decided through the architecture and ownership analysis in Phase 0.

## 7. Strategic workstream prioritization

The following is an initial planning assessment. Scores are qualitative estimates, not measured PIE performance or approved project priorities.

| Workstream | Strategic importance | Recommended treatment |
|---|---:|---|
| Architecture baseline and documentation reconciliation | Foundational | Phase 0 prerequisite |
| Existing capability integration | Very high | Phase 1 |
| PIE–FireFlow reality feedback | Very high | Phase 2 |
| First commercial delivery and quality control | Very high | Phase 3 |
| Financial and operational safety | Very high | Phase 2–3 |
| Evidence acquisition and provenance | High | Progressive development from Phase 2 |
| Kernel capability activation | High | Selective, use-case-driven |
| Scientific and city-twin validation | High | Phase 4 |
| Homeostasis and immune capabilities | High | Phase 5 |
| General causal discovery | Future capability | Research and validate demand |
| Dynamic specialist assembly | Future capability | Phase 6 |
| Broad organizational and environmental intelligence | Long-term | Phase 7 |
| Separate new economic, stock or city simulation engines | Not currently justified by available evidence | Reassess only when a concrete gap is demonstrated |

Prioritization must be revisited when implementation evidence, operational results or strategic conditions change.

## 8. Prioritization method

Every proposed initiative should be assessed using one consistent scoring framework.

Suggested dimensions:

| Dimension | Evaluation question |
|---|---|
| Strategic alignment | How directly does this advance PIE's mission? |
| Capability gain | What new or improved capability becomes available? |
| Economic value | What measurable economic or resource benefit is expected? |
| Integration value | Does it connect or strengthen existing capabilities? |
| Reliability | Does it improve operational stability or reduce risk? |
| Reusability | Can multiple modules or missions use the result? |
| Readiness | Are prerequisites and evidence available? |
| Cost and complexity | What implementation and maintenance burden is introduced? |
| Risk | What can fail, and how severe would the consequences be? |

A weighted score may be used, but the weights must be approved and documented.

**Priority must not be determined by score alone.** Security, data integrity, financial control and critical dependencies may require precedence even when their immediate economic value appears lower.

## 9. Documentation and implementation lifecycle

Every phase must distinguish documentation work from code implementation.

### Stage A — Discover

- Review relevant module documentation.
- Inspect architecture and dependency records.
- Identify evidence gaps and contradictions.
- Determine whether the capability already exists.

### Stage B — Design

- Define the problem and intended outcome.
- Compare alternatives.
- Identify affected modules and interfaces.
- Specify dependencies and failure handling.
- Define acceptance criteria.
- Prepare rollback and recovery requirements.

### Stage C — Review

- Obtain independent architectural review where required.
- Challenge assumptions and duplicated capabilities.
- Resolve material conflicts.
- Obtain human approval.

### Stage D — Implement

- Assign approved handouts to the coding agent.
- Implement only the approved scope.
- Preserve existing contracts unless a change is approved.
- Record actual changes and deviations.

### Stage E — Verify

- Run relevant tests.
- Check acceptance criteria.
- Validate integration behaviour.
- Record evidence and limitations.
- Distinguish tested results from implementation assertions.

### Stage F — Integrate and learn

- Update module documentation.
- Update architecture and dependency maps.
- Record discoveries and unresolved issues.
- Update the roadmap and next priorities.
- Produce a new shared project snapshot.

No proposal should silently move from design to implementation.

## 10. Development handout lifecycle

PIE's external Development Council may use multiple AI agents with different perspectives.

Initial agent prefixes:

| Prefix | Agent |
|---|---|
| H | Claude |
| C | ChatGPT |
| G | Gemini |
| X | Grok |
| D | DeepSeek |
| M | Muse |

The registry may add future agents with unique prefixes.

### Rules

1. The prefix identifies original authorship.
2. Each agent maintains its own sequential numbering.
3. Reviews do not change the original handout identity.
4. Original handouts remain immutable.
5. Amendments are separately authored and reviewed.
6. Human approval is required before implementation.
7. Completion reports must reference the exact handouts implemented.
8. The next planning agent must receive the latest shared state, including work completed while it was unavailable.

### Completion reports

Each report should include:

- Batch and handout identifiers.
- Implementation status for each handout.
- Actual files and modules changed.
- Tests and verification evidence.
- Acceptance criteria results.
- Deviations and explanations.
- Discoveries and unresolved problems.
- Architecture and interface impact.
- Regressions or affected existing functionality.
- Recovery or rollback information.
- Recommended next steps.

Use explicit statuses: `COMPLETE`, `PARTIAL`, `BLOCKED`, `FAILED` and `NOT STARTED`.

## 11. Risk and recovery framework

| Risk | Potential impact | Required mitigation |
|---|---|---|
| Architecture over-expansion | Complexity and maintenance burden | Require gap analysis and alternatives assessment. |
| Duplicate engines | Conflicting implementations and wasted resources | Maintain capability and ownership registries. |
| Incorrect documentation | Planning based on nonexistent or outdated capabilities | Reconcile against implementation evidence. |
| Integration failure | Broken cross-module workflows | Explicit contracts and integration tests. |
| Data corruption or loss | Loss of critical knowledge or operational state | Backup, restore and integrity verification. |
| External provider outage | Interrupted planning or execution | Provider-independent state and resumable workflows. |
| Uncontrolled autonomy | Unauthorized or unsafe actions | Permissions, approval gates and audit logs. |
| Resource exhaustion | Unstable operations and unexpected cost | Budgets, monitoring and safe degradation. |
| Model or data errors | Misleading conclusions and poor decisions | Provenance, confidence and independent validation. |
| Self-improvement failure | Production instability | Isolated experiments, approval and rollback. |
| Groupthink in the Development Council | Shared blind spots | Independent reviews and red-team challenges. |
| Economic over-optimism | Unsustainable operating commitments | Measure actual costs, revenue and outcomes. |

High-risk changes involving the Kernel, shared interfaces, database ownership, event transport, authentication, payments, security or agent permissions require heightened review.

Critical changes should require human approval, independent review, verification evidence and a tested recovery plan.

## 12. Measurement and success criteria

PIE must measure actual capability rather than count modules, agents, documents or lines of code.

### 12.1 Architecture health

Potential measurements:

- Percentage of critical modules with current documentation.
- Percentage of critical interfaces with defined contracts.
- Number of unresolved ownership conflicts.
- Number of unexplained dependency cycles.
- Number of duplicated capabilities.
- Documentation-to-implementation discrepancies.

### 12.2 Intelligence quality

Potential measurements:

- Evidence provenance coverage.
- Knowledge freshness.
- Retrieval relevance.
- Prediction accuracy against appropriate baselines.
- Model calibration and uncertainty.
- Reproducibility of experiments.
- Quality of decisions based on observed outcomes.

### 12.3 Operational performance

Potential measurements:

- Workflow completion rate.
- Failure and recovery rates.
- Mean time to detect and recover.
- Agent availability.
- Integration reliability.
- Percentage of critical actions with complete audit evidence.

### 12.4 Economic performance

Potential measurements:

- Revenue.
- Operating expenditure.
- Compute and API cost.
- Cost per delivered outcome.
- Gross margin or relevant contribution margin.
- Repeat customer demand.
- Economic return on resource allocation.

### 12.5 Evolutionary performance

Potential measurements:

- Time from identified gap to approved solution.
- Time from approval to verified implementation.
- Regression rate.
- Percentage of proposals supported by evidence.
- Experiment success and rollback rates.
- Reduction in recurring technical debt.

### Measurement rule

Do not invent numerical targets before establishing baselines.

For each metric:

1. Define its meaning.
2. Identify its data source.
3. Record a baseline.
4. Set a target with a rationale.
5. Define the measurement interval.
6. Identify the responsible component.
7. Reassess whether the metric actually reflects useful capability.

## 13. Roadmap dependencies

The major dependencies are:

| Dependency | Enables |
|---|---|
| Approved organism blueprint | Architecture mapping and phase planning |
| Reconciled module documentation | Reliable integration and implementation design |
| Module ownership and contracts | Safe cross-module communication |
| Kernel event and evidence mechanisms | Persistent reality feedback |
| Agent runtime and approval mechanisms | Controlled execution |
| FireFlow operational evidence | Practical operational feedback |
| Financial controls | Safe economic activity |
| Validated data acquisition | Scientific modelling |
| Reproducible experiments | Scientific and evolutionary intelligence |
| Monitoring and recovery | Reliable autonomy |
| Architecture and dependency intelligence | Controlled self-improvement |

A phase must not be declared ready merely because its calendar position has arrived. Its prerequisites must be demonstrated.

## 14. Roadmap maintenance

This roadmap is a living strategic document.

It should be reviewed:

- After each major implementation batch.
- When a material architecture decision is approved.
- When new evidence invalidates a roadmap assumption.
- When a critical dependency changes.
- When an initiative becomes unnecessary or is superseded.
- During periodic strategic reviews.

Each update should record:

- Previous and new roadmap versions.
- Changed priorities.
- Completed and blocked phases.
- New evidence.
- Changed assumptions.
- Approved and rejected decisions.
- Reasons for changes.
- Impact on dependencies and future phases.

The roadmap must preserve historical decisions rather than erase the reasoning behind them.

## 15. Immediate next actions

The following sequence is recommended after approval of the organism blueprint.

| Order | Action | Output |
|---:|---|---|
| 1 | Review and approve the organism blueprint. | Approved conceptual architecture |
| 2 | Reconcile module documentation and current architecture. | Evidence-backed architecture baseline |
| 3 | Map organism responsibilities to existing modules. | Capability mapping and ownership register |
| 4 | Identify the highest-value integration gap. | Prioritized integration proposal |
| 5 | Review the proposed PIE–FireFlow feedback workflow. | Approved integration design or alternative |
| 6 | Define operational, financial and recovery controls. | Control and verification specifications |
| 7 | Select the first measurable operational demonstration. | Approved implementation scope |
| 8 | Prepare and review implementation handouts. | Approved development batch |
| 9 | Implement and verify through the coding agent. | Completion report and evidence |
| 10 | Update the snapshot, architecture and roadmap. | New development baseline |

This sequence does not pre-approve any implementation. Each implementation batch remains subject to human approval.

## 16. Open strategic questions

These questions should be resolved through the blueprint review and subsequent architecture decisions.

1. How much authority should central strategic intelligence have over distributed cognitive centres?
2. Which responsibilities require persistent specialist components, and which can be assembled dynamically?
3. What is the minimum shared communication and event architecture needed across existing modules?
4. Should reality ingestion initially remain distributed among modules or evolve toward a shared ingestion service?
5. Which Kernel capabilities are essential for the first complete reality-feedback cycle?
6. What financial and operational controls are mandatory before autonomous economic activity expands?
7. What evidence is required before PIE may propose or execute changes to its own architecture?
8. Which scientific domain offers the best first demonstration of validated predictive intelligence?
9. How should PIE balance economic growth, reliability, scientific progress and long-term mission development?
10. Which organism capabilities should remain conceptual until a concrete use case justifies implementation?

## 17. Definition of successful evolution

The organism architecture should be considered successful not when PIE has implemented every named centre, arm or biological mechanism, but when the system demonstrates progressively stronger integrated capabilities.

The intended progression is:

1. **Understand itself:** Maintain accurate architecture, capability and dependency knowledge.
2. **Understand reality:** Acquire observations with provenance and confidence.
3. **Build knowledge:** Organize evidence and discover meaningful patterns.
4. **Model systems:** Develop reproducible scientific models and digital twins.
5. **Predict outcomes:** Evaluate predictions against real observations.
6. **Make decisions:** Compare options using strategic, economic and risk-aware reasoning.
7. **Act:** Coordinate approved workflows and specialist capabilities.
8. **Measure:** Record operational and economic outcomes.
9. **Learn:** Use verified outcomes to improve knowledge, models and decisions.
10. **Evolve:** Propose, test and safely introduce improvements under human governance.

**The ultimate objective is a coherent, resilient and economically useful intelligence organism that continuously improves its ability to understand and influence the real world while remaining observable, accountable and controllable.**

---

**Document status:** FINAL — approved as shared architecture reference (2026-12-15); phases remain Proposed/Exploratory  
**Implementation authorization:** None granted by this document  
**Next step:** Convert Phase 0 into a documentation-only reconciliation handout; phases remain Proposed until human-approved handouts and readiness gates.  
