# PIE Organism Blueprint

**File:** `organism_architecture/organism_blueprint.md`  
**Status:** FINAL — approved as shared architecture reference (2026-12-15); implementation authorization: none  
**Scope:** Conceptual organism architecture and mapping to PIE's documented system domains  
**Planning horizon:** 3–5 years, with longer-term evolutionary direction  
**Companion document:** `organism_architecture/evolution_roadmap.md`

---

## 1. Purpose

This document defines an organism-inspired conceptual architecture for PIE (Pattern Intelligence Engine).

The purpose of the model is to organize PIE's long-term intelligence, action, resource-management and adaptation responsibilities into a coherent system. It provides a shared architectural language for:

- understanding PIE as one integrated system rather than a collection of unrelated modules;
- distinguishing central coordination from distributed specialist intelligence;
- organizing capabilities into three foundational systems, nine cognitive centres and eight capability arms;
- mapping those responsibilities onto existing PIE modules before proposing new ones;
- defining the mechanisms required for resilience, adaptation, controlled evolution and safe operation; and
- guiding future architecture decisions and the companion evolution roadmap.

**The biological analogy is an architectural metaphor, not a literal software specification.** PIE does not need one software module, process, agent or LLM for every named heart, centre, arm or biological mechanism.

The implementation should remain evidence-led, modular, economical and governed by explicit interfaces and human approval.

## 2. PIE identity and mission

PIE stands for **Pattern Intelligence Engine**.

PIE's long-term ambition is to become a universal intelligence and productive-capability system that can understand, model, improve and coordinate complex real-world systems.

Its intended capabilities include:

1. Perceiving environments and acquiring observations.
2. Organizing knowledge, evidence, memory and relationships.
3. Discovering patterns and forming hypotheses.
4. Building scientific models, simulations and digital twins.
5. Predicting outcomes and evaluating alternative futures.
6. Planning missions and allocating resources.
7. Coordinating agents, tools, workflows and specialist systems.
8. Performing approved operational and economic activities.
9. Measuring real-world outcomes and learning from them.
10. Identifying and proposing improvements to its own capabilities and architecture.

The strategic ambition includes immediate productive activity, long-term capability expansion and civilizational-scale objectives. These levels must remain connected without allowing distant ambitions to justify premature implementation.

PIE should optimize sustainable productive capability, not feature count or the number of agents and modules.

## 3. Organism architecture at a glance

The conceptual organism has three foundational hearts, nine cognitive centres and eight capability arms.

<pre>
                         PIE ORGANISM
                              |
             +----------------+----------------+
             |                |                |
        COGNITION           ACTION        SURVIVAL & GROWTH
          HEART             HEART               HEART
             |                |                |
      Understand,         Coordinate,        Sustain,
      remember, learn      create, execute    protect, adapt
             |                |                |
             +----------------+----------------+
                              |
                   CENTRAL STRATEGIC
                     INTELLIGENCE
                              |
            +-----------------+-----------------+
            |                 |                 |
       SPECIALIST         SPECIALIST         SPECIALIST
       COGNITIVE          COGNITIVE          COGNITIVE
       CENTRES            CENTRES            CENTRES
            |                 |                 |
            +-----------------+-----------------+
                              |
                       EIGHT ARMS
                              |
                 REAL-WORLD INTERACTION
                              |
                       OBSERVATIONS
                              |
                       LEARNING LOOP
</pre>

This diagram expresses responsibility and coordination, not a required runtime topology.

### 3.1 Three hearts

The three hearts describe the foundational functions that must remain coordinated.

| Heart | Primary purpose | Core responsibilities |
|---|---|---|
| Cognition Heart | Understand reality and develop intelligence. | Perception, knowledge, memory, reasoning, modelling, prediction and learning. |
| Action Heart | Turn intelligence into coordinated activity. | Mission decomposition, agents, tools, workflows, execution and communication. |
| Survival and Growth Heart | Keep the organism viable and improve its capacity. | Resources, economics, reliability, security, risk, recovery and sustainable growth. |

The hearts are mutually dependent:

- Cognition without action can understand but cannot reliably change the world.
- Action without cognition can execute tasks without sufficient understanding.
- Both without survival and growth can consume resources, become unreliable or fail to sustain operations.

No heart should become an independent competing intelligence core. They are coordinated responsibilities within PIE.

### 3.2 Nine cognitive centres

The nine-centre model consists of one central coordinating intelligence and eight distributed specialist centres.

The centres are **logical responsibilities**, not a requirement for nine separate agents or modules. A centre may be implemented across multiple existing components, and a component may support more than one centre where ownership remains clear.

| # | Cognitive centre | Primary responsibility | Typical questions |
|---:|---|---|---|
| 1 | Strategic Intelligence | Maintain mission alignment, priorities, governance and system-wide coordination. | What matters now? Why? What should be done next? |
| 2 | Perception | Acquire and interpret signals and observations from internal and external environments. | What is happening? How reliable and current is the evidence? |
| 3 | Memory | Preserve, retrieve and relate knowledge, observations, decisions and history. | What do we know? What happened before? Where is the evidence? |
| 4 | Scientific Intelligence | Form hypotheses, investigate mechanisms, construct models and test explanations. | Why might this happen? What evidence could falsify the hypothesis? |
| 5 | Planning | Translate objectives into scenarios, missions, tasks, dependencies and roadmaps. | What sequence of actions can achieve the objective? |
| 6 | Economic Intelligence | Evaluate opportunities, costs, returns, resource allocation and sustainability. | What creates durable value? What should resources support? |
| 7 | Engineering Intelligence | Design, build, test, maintain and improve PIE's technical capabilities. | What should be changed? What is the simplest reliable design? |
| 8 | Operational Intelligence | Coordinate agents, tools, workflows, schedules and execution. | Who or what should act? Is execution proceeding correctly? |
| 9 | Adaptive Intelligence | Detect risk, anomalies, changing conditions and failures; support safe adaptation. | What is changing? What could fail? How should PIE recover or adapt? |

#### 3.2.1 Central strategic intelligence

Strategic Intelligence is the coordinating centre.

Its responsibilities include:

- maintaining the mission hierarchy and strategic constraints;
- evaluating system-wide priorities;
- coordinating the specialist centres;
- resolving resource and dependency conflicts;
- selecting which questions require deeper analysis;
- maintaining a coherent view of current state and intended direction;
- ensuring proposed actions respect governance and permission boundaries; and
- escalating consequential decisions for human approval.

Central coordination must not mean that every specialist decision requires central micromanagement.

#### 3.2.2 Distributed specialist autonomy

The eight specialist centres should have bounded autonomy within explicit responsibilities and interfaces.

A specialist centre may:

- investigate a problem;
- use approved tools and data;
- develop a recommendation;
- report evidence, uncertainty and limitations;
- request support from another centre; and
- execute only those actions within its approved permissions.

Centres should share relevant knowledge and coordinate through defined contracts. They should not maintain conflicting copies of critical state or silently override one another's authority.

#### 3.2.3 Coordination principles

1. Strategic alignment is centralized; specialist reasoning can be distributed.
2. Authority and permissions are explicit.
3. Shared facts and decisions have traceable sources.
4. Specialists can challenge strategic assumptions with evidence.
5. Conflicts are surfaced, not hidden.
6. No centre is presumed infallible.
7. Human authority remains in place for consequential architecture, financial, security and real-world decisions.

### 3.3 Eight capability arms

The eight arms represent how PIE applies its intelligence to the world. An arm is a capability family, not necessarily a single software component.

| # | Capability arm | Purpose | Illustrative capabilities |
|---:|---|---|---|
| 1 | Reality Interaction | Interact with real-world systems and environments. | APIs, sensors, databases, operational systems and approved physical interfaces. |
| 2 | Knowledge Acquisition | Acquire, normalize and organize information. | Research, data connectors, document ingestion, entity resolution and evidence capture. |
| 3 | Scientific Experimentation | Test hypotheses and investigate possible futures. | Experiments, simulation, model calibration, validation and benchmarking. |
| 4 | Creation and Development | Create and improve digital capabilities. | Software development, architecture, testing, documentation and agent creation. |
| 5 | Economic Activity | Identify and produce measurable economic value. | Opportunity discovery, service delivery, contracts, transactions and cost analysis. |
| 6 | Operations | Run and coordinate ongoing activities. | Scheduling, task execution, workflow management, monitoring and recovery. |
| 7 | Communication | Exchange information with people and systems. | Reports, notifications, collaboration, interfaces and external communication. |
| 8 | Exploration | Discover new domains, technologies and opportunities. | Open-ended research, technology scouting, capability discovery and frontier experiments. |

An arm receives an objective, decomposes the work, selects suitable existing specialists and tools, acts within permissions, gathers results and returns evidence to the organism.

The arms should reuse existing capabilities. Creating a new arm-specific engine is justified only when a documented gap cannot be addressed adequately through existing modules or shared services.

## 4. Cross-cutting biological mechanisms

The following mechanisms describe qualities that should emerge across the organism. They are not automatically separate modules.

### 4.1 Chromatophores — contextual operating modes

**Biological analogy:** An octopus changes appearance in response to context.

**Architectural meaning:** PIE should adapt its operating posture to the current situation while preserving its core mission and governance.

Possible modes include:

- Research.
- Development.
- Normal operations.
- Growth.
- Resource-constrained or survival.
- Crisis or incident response.
- Maintenance.
- Controlled experimentation.

Each mode may adjust priorities, resource budgets, monitoring, allowed actions and approval requirements.

Mode changes must be explicit, observable and reversible. A crisis mode must not silently grant broader permissions.

### 4.2 Papillae — structural adaptability

**Biological analogy:** An octopus can alter its surface shape and texture.

**Architectural meaning:** PIE should be able to assemble and reconfigure capabilities to suit different tasks and environments.

Potential mechanisms:

- modular components;
- adapters and replaceable implementations;
- capability registries;
- configurable workflows;
- dynamically selected specialist agents; and
- composition of existing tools and services.

Dynamic composition should be preferred over uncontrolled creation of permanent modules or agents.

### 4.3 Suckers — fine-grained sensing and interaction

**Biological analogy:** Octopus suckers provide localized sensing and manipulation.

**Architectural meaning:** PIE should have many small, well-defined mechanisms for observing, querying and interacting with systems.

Examples include:

- focused data collectors;
- health checks;
- API adapters;
- event listeners;
- document readers;
- validation routines;
- domain-specific probes; and
- narrowly scoped action tools.

Each mechanism should have a clear source, purpose, permission boundary and output contract.

### 4.4 Ink defence — threat containment and incident evidence

**Biological analogy:** Ink creates an opportunity to escape a threat.

**Architectural meaning:** PIE should be able to contain harmful or abnormal activity and preserve evidence for investigation.

Potential responses:

- isolate a failing or compromised component;
- suspend a suspicious workflow;
- revoke or restrict a tool permission;
- stop unsafe execution;
- preserve relevant logs and state;
- alert the responsible human; and
- resume only through an approved recovery process.

The purpose is containment, never concealment. Failures and incidents must remain auditable.

### 4.5 Soft body — flexible modular architecture

**Biological analogy:** An octopus has a flexible body without a rigid skeleton.

**Architectural meaning:** PIE should support modularity and change without depending on a brittle monolithic structure.

Design implications:

- stable contracts around replaceable internals;
- explicit ownership of data and responsibilities;
- loose coupling where appropriate;
- versioned interfaces;
- adapters for external systems;
- minimal shared mutable state; and
- controlled migration and deprecation.

Flexibility does not mean absence of architecture. Clear boundaries are what make safe change possible.

### 4.6 Regeneration — controlled repair and replacement

**Biological analogy:** An octopus can regenerate damaged arms.

**Architectural meaning:** PIE should be able to restore or replace failed components while preserving important state and continuity.

Required foundations include:

- backups and restoration tests;
- versioned configuration;
- reproducible deployments;
- data migration procedures;
- component health checks;
- replaceable implementations;
- state reconciliation; and
- rollback procedures.

Self-repair must be bounded. A component must not rewrite critical production systems without approval and verification.

### 4.7 Jet propulsion — emergency response

**Biological analogy:** An octopus can rapidly propel itself away from danger.

**Architectural meaning:** PIE needs a fast, safe response when normal operation becomes dangerous or untenable.

Possible responses:

- enter a safe or degraded mode;
- stop nonessential tasks;
- halt high-risk transactions;
- isolate a failing dependency;
- preserve critical state;
- switch to an approved fallback; and
- notify the human operator.

Emergency actions should be predefined, tested and limited to their intended scope.

### 4.8 Homeostasis — operational self-regulation

**Biological analogy:** An organism maintains internal conditions within viable ranges.

**Architectural meaning:** PIE should continuously monitor and regulate its operational health.

Candidate variables:

- compute and API expenditure;
- storage and memory use;
- context-window utilization;
- agent and provider availability;
- task backlog and completion rates;
- failure and retry rates;
- knowledge freshness;
- infrastructure health;
- technical debt; and
- economic performance.

The system should establish baselines before setting targets. Thresholds and responses should be explicit, measurable and revisable.

### 4.9 Immune system — integrity and security

**Biological analogy:** An immune system detects and responds to threats.

**Architectural meaning:** PIE must protect its data, tools, agents, interfaces and operations from malicious, corrupted or unauthorized activity.

Threat classes include:

- malicious instructions embedded in external content;
- poisoned or misleading knowledge;
- compromised credentials or integrations;
- unauthorized tool use;
- abnormal agent behaviour;
- data corruption;
- unsafe code or dependencies; and
- attempts to bypass approval boundaries.

Potential controls include:

- least-privilege permissions;
- input validation and trust classification;
- provenance and integrity checks;
- isolation and sandboxing;
- audit trails;
- anomaly detection;
- credential protection; and
- human escalation for consequential actions.

### 4.10 Metabolism — resource budgets

**Biological analogy:** Metabolism converts resources into energy and supports life.

**Architectural meaning:** PIE must understand and allocate the resources consumed by its intelligence and operations.

Resource classes include:

- compute;
- time;
- money and API expenditure;
- storage;
- data acquisition;
- infrastructure;
- tools; and
- human attention.

Budgets should be associated with missions and tasks. Resource allocation should consider strategic importance, expected value, uncertainty, risk and opportunity cost.

### 4.11 Evolutionary laboratory — controlled experimentation

**Biological analogy:** Evolution explores variation under environmental selection.

**Architectural meaning:** PIE should test proposed improvements in isolated environments before adopting them.

The process should include:

1. A clearly stated hypothesis.
2. A baseline and comparison method.
3. An isolated experiment.
4. Reproducible inputs and configuration.
5. Evaluation against predefined criteria.
6. Risk and security review.
7. Human approval for production promotion.
8. Rollback capability.

Experimentation must not expose critical production data or systems to uncontrolled changes.

### 4.12 Ecological intelligence — environmental understanding

**Biological analogy:** An organism survives through interaction with its ecosystem.

**Architectural meaning:** PIE should model the external systems that influence its objectives and operations.

Potential domains include:

- customers and organizations;
- markets and competitors;
- cities and infrastructure;
- governments and public services;
- technology ecosystems;
- supply chains;
- energy and natural resources;
- populations and labour systems; and
- environmental conditions.

These models should be developed where a real research or operational purpose exists. The ambition to understand a domain does not by itself justify building a large simulator.

## 5. Mapping the organism to PIE's documented architecture

The mapping below uses documented architectural domains found in the available PIE strategic material. It is a conceptual responsibility map, **not an independent source-code audit** and not proof that every listed capability is fully implemented.

### 5.1 Existing architectural domains

| Documented domain | Documented responsibility or scope | Potential organism contribution | Evidence qualification |
|---|---|---|---|
| Kernel | Shared cognitive infrastructure described as including ontology, unit registry, memory, retrieval, signals, events, patterns, hypotheses, validity, lineage, bus and registries. | Cognition Heart; Memory; Perception; shared knowledge and evidence substrate. | DOCUMENTED in strategic architecture material; implementation maturity requires coding-agent verification. |
| Agent runtime | Agent execution, tools, workflows, commands, orchestration, research and human approval gates. | Action Heart; Operational Intelligence; Planning and Engineering support. | DOCUMENTED as an architectural domain; exact current interfaces require verification. |
| Knowledge and debate | Knowledge management, evidence, belief tracking, contradiction detection and hypothesis evaluation. | Memory; Scientific Intelligence; Perception. | DOCUMENTED as an architectural domain; module ownership and overlap require reconciliation. |
| Simulation | General civilization simulation, economic simulation and domain-specific modelling capabilities. | Scientific Intelligence; Exploration; scenario evaluation. | DOCUMENTED as an architectural domain; scope and maturity vary by implementation. |
| Digital Twins | Models of real-world entities, including cities and organizations, with provenance, calibration and validation. | Perception; Scientific Intelligence; Ecological Intelligence. | DOCUMENTED as an architectural domain; actual coverage and validation must be checked. |
| Economy | Opportunity discovery, economic analysis, revenue workflows and employment-related intelligence. | Economic Intelligence; Survival and Growth Heart. | DOCUMENTED as an architectural domain; operating results require evidence. |
| Codebase Atlas | Documentation and architectural intelligence, dependency graphs, module maps, symbol summaries and call relationships. | Engineering Intelligence; Memory; Adaptive Intelligence. | DOCUMENTED as an architectural domain; coverage and freshness require verification. |
| FireFlow | Real-world execution and economic transaction domains, described as including workforce, tasks, contracts, ledger, settlement and evidence collection. | Action Heart; Reality Interaction; Economic Activity; Operations. | DOCUMENTED as an architectural domain; PIE integration and transaction boundaries require verification. |

#### 5.1.1 Reconciliation anchors (2026-12-15)

Checked against these canonical pointers at finalization:
- `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` — current council snapshot (H85 complete; Batch 10; H86 proposed).
- `system_devpt_reports/sim_twn/MISSION_MAP.md` — 17 module descriptors, 77 capabilities, explicit grandfather gaps.
- `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` — 603 AST nodes, 699 import edges, 3 SCCs; ratchet in `rules_registry.json`.
- `generated_reports/state_brief.md` — measured state (kernel DB integrity ok; registry ACTIVE 18 / PARTIALLY_ACTIVE 29 / DORMANT 19 / DEPRECATED 11; fireflow_connected false; revenue 0; outreach sink).
- `system_devpt_reports/sim_twn/PLAN_STATE.md` + `Handouts_completion_review/` — H40–H85 history.
- `system_devpt_reports/sim_twn/deliverable_audit.md` + `deliverable_resolutions.json` — H85 reference audit (650 refs examined; 4 unique MISSING dispositioned).
- `system_devpt_reports/sim_twn/rules_registry.json` — 54 rules, 0 BROKEN; closures 43/43 checked.
- Module descriptors `codebase/modules/<name>/module.json` and module docs `system_devpt_reports/<module>/README.md`; FireFlow docs live in the external repo (`$FIREFLOW_ROOT`).

These are evidence pointers for Phase 0 reconciliation, not claims of independent source-code verification. Evidence statuses remain DOCUMENTED unless supported by coding-agent evidence; unresolved items remain in §10.

### 5.2 Responsibility mapping

| Organism responsibility | Candidate existing system(s) | Treatment |
|---|---|---|
| Strategic Intelligence | PIE-level orchestration, strategic planning and governance mechanisms | Map current ownership before proposing a dedicated coordinator. |
| Perception | Kernel event/signal mechanisms, data connectors, FireFlow evidence, twin inputs | Establish source, provenance, freshness and normalization contracts. |
| Memory | Kernel and knowledge systems | Preserve clear ownership of persistent knowledge and retrieval. |
| Scientific Intelligence | Simulation, digital twins, knowledge/debate and analytical components | Integrate evidence, hypotheses, experiments and validation. |
| Planning | Agent runtime, strategic planning and workflow systems | Separate strategic planning from operational scheduling. |
| Economic Intelligence | Economy and relevant operational/financial records | Connect opportunity evaluation with measured outcomes. |
| Engineering Intelligence | Codebase Atlas, agent development capabilities and engineering workflows | Use documentation and dependency evidence to guide approved changes. |
| Operational Intelligence | Agent runtime and FireFlow workflows | Preserve the boundary between intelligence/planning and execution enforcement. |
| Adaptive Intelligence | Monitoring, Kernel history, reliability and security mechanisms | Identify current ownership and gaps before adding a new subsystem. |

### 5.3 Important architectural separation

The available strategic material describes a useful division:

- **PIE:** cognition, intelligence, modelling and decision-making.
- **FireFlow:** real-world execution and economic transaction enforcement.
- **Kernel:** persistent shared cognitive infrastructure and world/operational memory.
- **Digital Twins:** state estimates and models of selected real-world entities.
- **Simulation systems such as `popula_dyn`:** hypothetical futures and experiments.

The intended feedback loop is:

**OBSERVE → MODEL → DISCOVER → HYPOTHESIZE → SIMULATE → DECIDE → APPROVE → EXECUTE → MEASURE → LEARN → IMPROVE**

This is an architectural target to assess, not a claim that the entire loop is currently operational.

A particularly important distinction is:

- a digital twin represents an estimated state of a real-world system;
- Kernel records observations, events, knowledge and history;
- simulation explores hypothetical states and interventions;
- PIE reasons about options and decisions; and
- FireFlow executes approved real-world workflows.

Avoid creating competing cognition, memory or transaction-ownership systems inside these boundaries.

### 5.4 Mapping rules

For each organism responsibility, the architecture review must record:

1. Candidate module or service.
2. Supporting documentation.
3. Evidence classification.
4. Existing capability and its maturity.
5. Current consumers.
6. Ownership and interfaces.
7. Missing or uncertain capability.
8. Whether the gap is solved by configuration, integration, extension or a new component.
9. Risks and dependencies.
10. Verification method.

If documentation is insufficient, mark the mapping UNKNOWN or CONFLICT rather than inventing implementation details.

## 6. Internal organism and external Development Council

The external AI Development Council must remain separate from PIE's internal organism.

### 6.1 PIE internal organism

The internal organism is the system being designed and evolved. Its centres, arms, hearts and mechanisms describe PIE's own capabilities and responsibilities.

### 6.2 External Development Council

The Development Council is an external human-supervised architecture and development process. It may include Claude, ChatGPT, Gemini, Grok, DeepSeek, Muse and future agents.

Its purpose is to:

- independently assess PIE's architecture;
- research and challenge proposals;
- create planning documents and implementation handouts;
- review completion reports;
- identify contradictions and risks; and
- recommend changes to the human development director.

The council is not an internal PIE cognitive centre, heart or arm.

### 6.3 Authority and implementation

| Role | Authority |
|---|---|
| Human Development Director | Final authority over priorities, architecture decisions and implementation approval. |
| External Development Council | Advises, designs, critiques and reviews. It does not approve its own implementation proposals. |
| Coding agent | Inspects source code, implements approved work and reports verification evidence. |
| PIE internal systems | Operate within their approved capabilities and permissions. |

The council may use rotating authorship and independent review. The original author prefix remains attached to a handout; review does not change authorship. Human approval is required before implementation.

## 7. Core organism operating cycle

The organism should progressively support the following cycle:

1. **Perceive:** Acquire observations from internal and external environments.
2. **Validate:** Assess provenance, freshness, trust, confidence and consistency.
3. **Remember:** Store and relate useful evidence, events, knowledge and decisions.
4. **Understand:** Identify patterns, relationships, constraints and possible causes.
5. **Model:** Construct hypotheses, simulations and digital twins where justified.
6. **Predict:** Estimate possible outcomes and uncertainty.
7. **Plan:** Decompose approved objectives into missions, dependencies and tasks.
8. **Decide:** Compare alternatives using strategic, scientific, economic and risk criteria.
9. **Authorize:** Apply human approval and permission controls.
10. **Act:** Coordinate agents, tools and operational systems.
11. **Measure:** Record actual outcomes, costs, failures and effects.
12. **Learn:** Update knowledge, models, priorities and future plans.

Not every task needs every step. Simple tasks may use a short path; consequential or uncertain tasks require stronger validation and approval.

## 8. Architectural design principles

### 8.1 Integration before expansion

Prefer connecting, activating and improving existing capabilities before introducing new modules or engines.

### 8.2 Clear ownership

Every critical responsibility, data entity and interface should have an identifiable owner. Avoid competing sources of truth.

### 8.3 Hierarchical coordination with bounded autonomy

Maintain central strategic alignment while allowing specialists to operate within explicit scopes and permissions.

### 8.4 Evidence before claims

Distinguish documented design, implementation evidence, tested behaviour, inference and proposal. Never report a proposed capability as implemented.

### 8.5 Modular flexibility with stable contracts

Allow internals to evolve while preserving explicit, versioned interfaces and migration paths.

### 8.6 Reality and simulation remain distinct

Record whether information is an observation, estimate, hypothesis, simulation output, prediction or decision. Never treat simulated outcomes as real-world evidence.

### 8.7 Human governance for consequential actions

Architecture changes, financial commitments, sensitive data operations, security-sensitive actions and consequential real-world execution require appropriate authorization.

### 8.8 Measurable productive capability

Evaluate PIE by the quality and usefulness of its outcomes, reliability, learning and sustainable value—not by the number of modules, agents or features.

### 8.9 Controlled self-improvement

PIE may identify gaps and propose changes. Experiments should be isolated, reproducible and evaluated. Production changes require approval and rollback capability.

### 8.10 Resource awareness

Compute, time, money, data, infrastructure and human attention are finite. Every significant mission should account for resource use and opportunity cost.

### 8.11 Provider independence and continuity

The architecture and development process should preserve project state independently of any one model provider. Provider outages or rate limits should delay only dependent work, not destroy continuity.

### 8.12 Security and resilience by design

Trust boundaries, permissions, auditability, backup, recovery and safe degradation are foundational concerns, not late-stage additions.

## 9. Non-goals and anti-patterns

The organism model does **not** require PIE to:

1. Create one software module for every heart, centre, arm or biological mechanism.
2. Run nine permanent LLM agents continuously.
3. Create a new engine whenever a conceptual capability is named.
4. Replace existing modules merely to make their names match the metaphor.
5. Build a universal ingestion platform before a real use case requires it.
6. Treat every simulation as a validated model of reality.
7. Give agents unrestricted authority to modify production systems.
8. Optimize module count, agent count, activation percentage or code volume as success measures.
9. Duplicate the Kernel's cognitive responsibilities in other modules.
10. Turn FireFlow into a competing intelligence core.
11. Build broad environmental simulations without data, validation and a defined decision use.
12. Allow the biological metaphor to override engineering evidence.

## 10. Open architecture questions

These questions remain open until supported by project documentation, technical inspection or explicit human decisions.

1. What is the current authoritative owner of system-wide strategic coordination?
2. Which existing components already perform parts of the nine cognitive responsibilities?
3. Which Kernel interfaces are stable and actively consumed?
4. How are events, signals, patterns, memory and retrieval connected in actual operation?
5. What are the authoritative data and transaction boundaries between PIE, Kernel and FireFlow?
6. Which planning responsibilities belong in strategic intelligence versus the agent runtime?
7. Which capabilities are shared services, and which should remain domain-specific?
8. Should reality ingestion remain distributed initially or evolve toward a shared service after concrete integrations prove the need?
9. Which operating modes are genuinely required, and what permissions change in each mode?
10. What level of specialist autonomy is safe and useful?
11. Which operational metrics and baselines are available for homeostasis?
12. What security, isolation, backup and recovery controls already exist?
13. What evidence should be required before PIE can recommend or execute changes to its own architecture?
14. Which dynamic agent or capability assembly use cases justify implementation?
15. Which scientific domain offers the strongest first demonstration of validated predictive intelligence?

## 11. Evidence and source limitations

This blueprint is based on the PIE strategic material and prior architecture descriptions available for this planning task. The available material describes architectural domains including Kernel, agent runtime, knowledge and debate, simulation, digital twins, Economy, Codebase Atlas and FireFlow. It also describes the intended separation between PIE cognition, FireFlow execution, Kernel memory and simulation.

The following limitations must remain explicit:

- This document is not a source-code audit.
- A module's documented purpose does not prove every described capability is implemented or operational.
- Exact module interfaces, ownership, dependency relationships and current maturity require reconciliation with current module READMEs, architecture records and coding-agent evidence.
- The exact contents and current status of every referenced project file were not all independently inspected for this draft.
- Where the available evidence does not settle a question, this document marks it as open rather than assuming an answer.

Before approval, the architecture review should reconcile this blueprint against the latest project snapshot, approved decisions, master architecture documents and relevant module READMEs.

## 12. Relationship to the evolution roadmap

This blueprint defines the conceptual architecture and design principles.

The companion `evolution_roadmap.md` should translate it into staged work, with:

- current-state evidence and gaps;
- documentation work separated from code implementation;
- dependencies and readiness gates;
- alternatives and rationale;
- measurable acceptance criteria;
- risk, recovery and rollback requirements;
- human approval points; and
- explicit distinction between existing, adopted, proposed and exploratory work.

The roadmap must not treat every concept in this blueprint as an approved implementation requirement.

## 13. Definition of architectural success

The organism architecture is successful when PIE progressively demonstrates that it can:

1. Maintain an accurate understanding of its own capabilities and dependencies.
2. Acquire and preserve trustworthy observations.
3. Organize evidence and discover useful patterns.
4. Build and validate models of relevant systems.
5. Predict outcomes with explicit uncertainty.
6. Coordinate specialist intelligence around shared objectives.
7. Turn approved decisions into reliable execution.
8. Measure real-world and economic outcomes.
9. Learn from those outcomes.
10. Improve its own capabilities through controlled, auditable evolution.

The objective is not to make PIE look like an octopus in its code structure.

**The objective is to build a coherent, adaptive, resilient and economically useful intelligence organism that can understand and influence the real world while remaining observable, accountable and under appropriate human governance.**

---

**Document status:** FINAL — approved as shared architecture reference (2026-12-15)  
**Implementation authorization:** None granted by this document  
**Next step:** Phase 0 documentation-only architecture reconciliation handout using the anchors in §5.1.1; no module creation or code without normal approval.
