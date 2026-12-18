# **Recommended PIE Development Council workflow**

> Dummy line: lorem ipsum dolor sit amet — added 2026-12-16 at user request; carries no information and no recommendation.

## Implementation status (audited 2026-12-16)

| § | Recommendation | Status | Evidence pointer |
|---|---|---|---|
| 1 | One-time onboarding, identical pack, independent assessments | PARTIAL | Pack + blind protocol live; M done, G/X/C turns pending; H-fresh-conversation superseded by standby `author_fallback` |
| 2 | G file groups (identity/architecture/state/governance/council/history + major module READMEs) | PARTIAL | Authoring pack covers most groups; per-module README dump + `Streamline_agent_devpt.md` historical slice not included |
| 3 | Cycle G → implement → M review → X blind+reconcile → correct → C synthesis | IMPLEMENTED (user-cycle variant) | Diagram stages in `council_routes.py`; M-as-impl-reviewer replaced by X-blind per user cycle (M = coding agent) |
| 4 | Bias safeguards (blind frozen, evidence-first, no majority vote, dissent kept, falsifier stated, NO_CHANGE, role separation) | IMPLEMENTED | `COMMON_INSTRUCTION.md` + `X_TURN.md`/`C_TURN.md` two-pass templates |
| 5 | G ready-to-send prompt (two deliverables, labels, file+section citations) | IMPLEMENTED | `runs/batch11/G_TURN.md`; labels HIST/INF/DER/UNK variant; citation rule added to COMMON 2026-12-16 |
| 6 | `cycles/` directory per complete cycle + manifest + preserved context snapshot + author-prefix handout folders | PARTIAL | `runs/batch11/` flat per-batch dir exists; no `00_MANIFEST`, no snapshot copy inside it, no author-prefix handout folders |
| 7 | Context cadence (summary every turn; task slices per task; full pack every 5 cycles/major change/new agent) | DOCUMENTED | `data/workflows/batch_authoring.md` §5; manual process, no automation |
| 8 | `CYCLE_000_BASELINE` onboarding for G/X/C, compare, select subset | PARTIAL | M blind review done; G pending; X/C baseline arch reviews not yet run (their templates are impl-review/synthesis passes) |
| 9 | Modification table (X blind first, evidence to X, C own assessment, NO_CHANGE, cadence, separation) | IMPLEMENTED | Diagram + templates per §3/§4 above |
| 10 | Three-layer model (intelligence / implementation / verification+governance) | IMPLEMENTED | Council-tab stages: blind reviews → coding-agent implementation → verifier ≠ implementer → human gates |

Open items from this audit: §6 cycle manifest + context-snapshot copy,
§8 X/C baseline arch reviews, §2 module-README slice if G needs it.

Your proposed cycle can work, but I would modify it before adopting it. The main risks are **confirmation bias, reviewers inheriting one another's conclusions, and mixing implementation with independent verification**.

The most important change is to make every review a **two-pass process: independent assessment first, comparison with other agents second**.

I recommend retaining your G → M → X → C progression, but adding explicit evidence handling, independent review gates and a versioned context pack.

## **1. Should every agent first receive the full project context?**

**Yes. Do a one-time onboarding round before starting the regular rotation.**

G, X and C currently have blank contexts, so asking them to design the next stage without understanding PIE's existing modules, decisions and development history would be unreliable.

Give them the same version of the canonical project context. Ask each to independently assess PIE. Do not show them one another's assessments during this first round.

Claude (H) already has extensive context. For a fair baseline comparison, consider giving H a fresh conversation with the same context pack. Its existing conversation can remain the continuity reference.

One distinction matters: give agents the full **relevant project knowledge**, not an indiscriminate dump of every historical handout and report. An organized context pack is more useful than thousands of pages of historical material.

## **2. The files to give G**

For G's first onboarding and independent assessment, I recommend these groups.

| Group              | Files to provide                                                                                                                      | Purpose                                                            |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| PIE identity       | Latest `vision.md`, master README and master roadmap                                                                                  | Understand PIE's mission and current direction.                    |
| Architecture       | Current `architecture.md`, module registry and module READMEs                                                                         | Understand the existing system.                                    |
| Organism design    | `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md`                                                              | Review the proposed organism and its evolution.                    |
| Development state  | Latest approved `PIE_SNAPSHOT_*.md`, `HANDOVER.md`, project status and open issues                                                    | Understand what has actually happened.                             |
| Governance         | RIDS README/specification, `DEVELOPMENT_RULES.md`, `HANDOUT_STANDARD.md`, `REVIEW_POLICY.md`, completion-report and approval policies | Understand how the council operates.                               |
| Council state      | Agent registry, handout registry, decision register and conflict register                                                             | Understand authorship, decisions and unresolved matters.           |
| Historical context | Relevant sections of `Streamline_agent_devpt.md`                                                                                      | Understand the original octopus architecture and council concepts. |

For module documentation, include the current READMEs and `module.json` files for the major systems, especially:

- Kernel
- Economy
- Digital Twins
- `populaDyn_simu`
- Agent runtime and orchestration
- FireFlow

Include other module READMEs through the module registry where they are relevant to the proposed work.

Also include the most recent completed H-series handouts and their coding-agent completion reports where they affect the current architecture. Do not send every old H-series document by default.

**Important:** Mark old documents, proposals and previous AI recommendations as historical evidence, not current approved decisions. The latest approved decision register and implementation reports should take precedence.

## **3. The cycle I recommend**

Keep your sequence, with one important addition: **X and C must make their own first assessment before seeing other agents' conclusions.**

1 · Author

**G — Independent assessment and handout**

Receives the common context pack, examines the current architecture and produces `G001` with a small number of implementable tasks.

2 · Implement

**Coding agent — M or D**

Implements G's approved handout and produces a factual completion report with changed files, tests, evidence and deviations.

3 · Independent review

**M — First reviewer**

Reviews the original handout against implementation evidence. Produces a review and, where justified, a corrective handout.

4 · Independent challenge

**X — Red-team and architecture review**

First examines the original requirements and implementation evidence without seeing M's review. Then receives M's findings and the coding-agent report, compares them, and produces an X handout for justified corrections.

5 · Correct and verify

**Coding agent — M or D**

Implements the approved X handout. A different agent verifies the resulting changes. The implementation report is updated.

6 · Synthesis and next turn

**C — Strategic synthesis**

First reviews the original requirements and raw implementation evidence independently. Then receives M's and X's reviews, reconciles disagreements and produces the next C handout.

A clarification about terminology: **G authors the handout; the coding agent authors the implementation report.** The report should be called something like `IMPLEMENTATION_REPORT_G001.md`, not a G implementation report, unless G actually performed the coding.

### **Rules for this cycle**

**Separate authorship, implementation and verification.** G should not be the independent reviewer of its own design. The coding agent should not approve its own implementation. M can review one implementation and later implement a correction, but another agent must verify that correction.

M and D can alternate implementation duties. Prefer D to implement when M is reviewing, and vice versa. The key rule is that the person or agent signing off a change must not be its sole implementer.

Also, don't force every review to invent work. Each agent turn should produce a review handout, but it can explicitly say `NO_CHANGE_REQUIRED` when the evidence does not justify implementation. Otherwise the council will create unnecessary work just to satisfy a handout quota.

## **4. How to avoid confirmation bias**

You correctly identified the major problem: when M's review is given to X, X may unconsciously adopt M's interpretation. The same problem occurs when C receives a consolidated report.

Use this protocol:

| Pass             | What the agent receives                                     | What it must produce                                      |
| ---------------- | ----------------------------------------------------------- | --------------------------------------------------------- |
| Blind first pass | Original requirements, acceptance criteria and raw evidence | Independent findings, recorded and frozen                 |
| Comparison pass  | Other agents' reviews and implementation report             | Agreement, disagreement and evidence-based reconciliation |
| Handout pass     | Reconciled findings                                         | Only justified, actionable changes                        |

Apply it to X and C. In particular, **never give X M's review before X has saved its own first-pass assessment**.

For implementation reviews, give the reviewer the original handout and acceptance criteria, actual changed-file list, diff or relevant source evidence, test output and logs. Let the reviewer inspect these before reading the coding agent's conclusions, where practical.

Use these further safeguards:

- **Evidence before opinions:** distinguish test output and implementation facts from an agent's interpretation.
- **No majority voting:** three agents agreeing does not make a claim true. Resolve disagreements using evidence, experiments or source-code verification.
- **Keep dissent:** preserve minority findings, including those not accepted.
- **Challenge assumptions:** require reviewers to identify what would prove their own conclusion wrong.
- **Independent prompts:** use the same neutral review instructions for M, X and C, with different specialist perspectives—not leading conclusions.
- **Separate decisions from proposals:** an agent recommendation is not an approved PIE architecture decision.

You cannot make an AI council completely bias-free. Different agents may share similar training data, reasoning tendencies or blind spots. This process makes bias visible, limits its spread and prevents an early opinion from becoming an unquestioned fact.

## **5. Ready-to-send prompt for G**

Use this for G's first turn. Attach the context pack listed above. It asks G to review PIE independently while still producing an implementable handout.

# G Turn Brief — Independent PIE Organism Review and Handout

**Council agent:** Gemini (G)\
**Turn:** Use the next available G turn ID from the Agent Registry.\
**Review mode:** Independent baseline review\
**Project:** PIE — Pattern Intelligence Engine\
**Status:** Planning and design only. No implementation is authorized.

## 1. Your role

You are a member of the PIE Development Council.

Your primary perspective is interdisciplinary intelligence, scientific thinking, research, innovation and emerging architectural possibilities.

You are expected to challenge the existing design where evidence warrants it. Do not agree merely because another agent proposed something.

The human Development Director has final authority. Your role is to produce well-reasoned reviews and implementation-ready handouts for human approval.

You have been given a common PIE context pack. Treat this as your initial project onboarding.

Do not claim to have inspected source code unless source code and inspection evidence were explicitly supplied.

## 2. Mission

Independently assess PIE's current documented architecture and its proposed organism architecture.

Determine:

1. Whether the organism blueprint provides a coherent model for PIE.
2. Whether its three hearts, nine cognitive centres and eight capability arms cover the important responsibilities.
3. Whether existing PIE modules can fulfil these responsibilities without unnecessary new engines.
4. Which important capabilities, integrations or architectural boundaries are missing.
5. Which assumptions, contradictions or outdated documents could mislead development.
6. Which next development activity offers the greatest justified strategic value.
7. What can be specified as a concrete, bounded and verifiable implementation task.

Do not attempt to redesign the entire project merely to demonstrate novelty.

## 3. Independence and evidence rules

This is an independent review.

- Do not request or rely on other agents' unpublished reviews or opinions.
- Treat previous AI recommendations as proposals unless the decision register records human approval.
- Distinguish existing capabilities from proposed capabilities.
- Do not infer that a module implements something merely because its name suggests it should.
- Do not claim that a documented feature has been independently verified in code.
- Do not silently resolve conflicts between documents. Record them.
- Do not invent file paths, interfaces, APIs, code behaviour, tests or implementation status.
- Prefer extending or integrating existing modules when justified.
- Consider retaining the current architecture as a valid alternative.

Use these evidence labels:

| Label      | Meaning                                                |
| ---------- | ------------------------------------------------------ |
| DOCUMENTED | Explicitly stated in supplied documentation.           |
| VERIFIED   | Supported by supplied implementation or test evidence. |
| INFERRED   | Reasoned conclusion, not directly established.         |
| PROPOSED   | Your recommendation, awaiting approval.                |
| UNKNOWN    | Evidence is insufficient.                              |
| CONFLICT   | Supplied sources disagree.                             |

For every material finding, cite the exact supplied file and relevant section or heading.

## 4. Required analysis

### A. Understand the existing system

Summarize PIE's documented identity, major modules, current architecture, major dependencies and current development state.

Identify which supplied documents are authoritative, outdated, historical or proposals.

### B. Challenge the organism blueprint

Assess:

- Three-heart model.
- Nine-centre cognitive architecture.
- Eight capability arms.
- Cross-cutting biological mechanisms.
- Mapping to existing modules.
- Central coordination versus specialist autonomy.
- Internal PIE organism versus external Development Council.

Identify missing responsibilities, duplicated responsibilities and concepts that should remain conceptual rather than become modules.

### C. Challenge the evolution roadmap

Assess phase ordering, dependencies, readiness gates, measurable outcomes, risks, recovery and human approval boundaries.

Determine whether the proposed reality-feedback and execution cycle is a sensible near-term direction compared with alternatives.

### D. Identify the next justified work

Prioritize by strategic impact, readiness, reuse, integration value, risk, cost and dependency importance.

Do not recommend a new engine unless you demonstrate:

1. A specific capability gap.
2. Why existing modules cannot reasonably fulfil it.
3. Why an extension or integration is inadequate.
4. Its dependencies and long-term maintenance cost.
5. How its usefulness will be verified.

## 5. Required deliverables

Produce two distinct documents.

### Deliverable 1 — Independent review

Suggested filename:

`G_REVIEW_<turn-id>.md`

Include:

1. Executive assessment.
2. Understanding of current PIE architecture.
3. Strengths and weaknesses of the organism blueprint.
4. Strengths and weaknesses of the evolution roadmap.
5. Missing capabilities and integration gaps.
6. Contradictions, uncertainties and evidence limitations.
7. Alternative architectural approaches considered.
8. Ranked recommendations.
9. Questions requiring human decisions.
10. Your confidence and the evidence supporting it.

### Deliverable 2 — Implementable handout

Suggested filename:

`G<turn-id>_<short-topic>.md`

Follow the supplied HANDOUT_STANDARD.md exactly.

Prefer one coherent handout containing 1–3 bounded work items. Each item must be implementable by the coding agent or be a clearly scoped documentation task.

For every item specify:

- Unique handout item ID.
- Objective and expected outcome.
- Problem and evidence.
- Proposed solution.
- Exact target files or modules, where known.
- Scope and explicit non-goals.
- Dependencies and prerequisites.
- Ordered implementation steps.
- Acceptance criteria.
- Tests or verification evidence required.
- Risks and recovery or rollback.
- Human approval requirements.
- Related architecture decisions and source documents.

Prioritize work that improves existing PIE capabilities or makes an important integration possible.

If code-level implementation cannot responsibly be specified from the supplied documentation, write a documentation, discovery or validation handout instead. Identify exactly what evidence is needed before code work can begin.

Do not manufacture tasks just to fill a handout. If no implementation is justified, produce an explicit `NO_CHANGE_REQUIRED` handout with the evidence and prerequisites needed to proceed.

## 6. Output discipline

- Separate facts, assumptions, conclusions and recommendations.
- Keep the handout implementation-ready; avoid vague instructions such as "improve intelligence" or "make the architecture scalable".
- Do not include unrelated feature ideas.
- Do not silently modify another agent's work.
- Do not create or claim to create project files.
- Do not authorize implementation.
- Do not treat your own recommendations as approved decisions.

## 7. Final response

Return:

1. The complete independent review.
2. The complete G handout.
3. A short explanation of why these work items should be prioritized.
4. The most important disagreements or uncertainties.
5. Three to five decisions requiring the human Development Director.

Your output will be reviewed independently by other council agents before implementation approval.

## **6. Create a directory for every complete cycle**

Yes. This is important for traceability, especially when agents are working in separate blank conversations.

I recommend `cycles/`, with one directory representing the entire G → M → X → C development round—not one directory for every agent message.

```
pie_development_intelligence/
├── cycles/
│   ├── CYCLE_000_BASELINE/
│   │   ├── 00_MANIFEST.md
│   │   ├── 01_CONTEXT/
│   │   │   └── CONTEXT_MANIFEST.md
│   │   ├── 02_INDEPENDENT_REVIEWS/
│   │   │   ├── G_REVIEW.md
│   │   │   ├── X_REVIEW.md
│   │   │   └── C_REVIEW.md
│   │   └── 03_SELECTED_WORK/
│   │       └── SELECTED_HANDOUTS.md
│   │
│   └── CYCLE_001/
│       ├── 00_MANIFEST.md
│       ├── 01_CONTEXT/
│       │   ├── CONTEXT_MANIFEST.md
│       │   └── STATE_DELTA.md
│       ├── 02_G_AUTHOR/
│       │   ├── G_TURN_BRIEF.md
│       │   └── G_REVIEW.md
│       ├── 03_G_IMPLEMENTATION/
│       │   ├── IMPLEMENTATION_REPORT_G001.md
│       │   └── evidence/
│       ├── 04_M_REVIEW/
│       │   ├── M_BLIND_REVIEW.md
│       │   └── M_RECONCILIATION.md
│       ├── 05_X_REVIEW/
│       │   ├── X_BLIND_REVIEW.md
│       │   └── X_RECONCILIATION.md
│       ├── 06_X_IMPLEMENTATION/
│       │   ├── IMPLEMENTATION_REPORT_X001.md
│       │   └── evidence/
│       ├── 07_C_SYNTHESIS/
│       │   ├── C_BLIND_ASSESSMENT.md
│       │   └── CONSOLIDATED_REVIEW.md
│       ├── 08_DECISIONS/
│       │   └── CYCLE_DECISIONS.md
│       └── 09_STATE_UPDATE/
│           └── NEXT_CYCLE_STATE.md
│
├── handouts/
│   ├── H/
│   ├── C/
│   ├── G/
│   ├── X/
│   ├── D/
│   └── M/
├── reviews/
├── completion_reports/
├── snapshots/
└── state/
```

The structure above is a proposal to add to your existing scaffold; it does not require replacing the existing folders.

**Three important rules:**

1. Keep original handouts immutable in their canonical agent folders. The cycle manifest should reference their exact paths and IDs rather than maintain duplicate editable copies.
2. Preserve the exact context snapshot supplied to each agent, or an immutable archive of it. Otherwise, months later, you will not know what evidence an agent actually saw.
3. At the end of a cycle, update the global handout registry, decision register, open issues, project state and next snapshot. The cycle archive preserves what happened; the state documents describe what is currently true.

## **7. How often should agents receive the full context again?**

Do not use full-context repetition on every turn. Use three levels:

| Frequency                                                | Context provided                                                                                                 |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Every turn                                               | Current project-state summary, approved decisions, open issues and changes since the previous snapshot.          |
| Every relevant task                                      | Exact module READMEs, handouts, completion reports, implementation evidence and interfaces related to that task. |
| Every 5 completed cycles, or a major architecture change | Refreshed full onboarding pack and updated module documentation.                                                 |

Also provide a full onboarding pack when:

- A new agent joins.
- An agent returns after missing several cycles.
- The model or provider changes substantially.
- A new major development phase begins.
- The previous context has become inconsistent or stale.

For an agent returning after being unavailable, include the latest snapshot and **all changes since its last recorded turn**. Do not make it reconstruct the intervening history from hundreds of handouts.

The context pack should always distinguish three kinds of information:

**A. Authoritative project state**

Approved decisions, current architecture, module documentation, implementation reports and verified findings.

**B. Current work**

Active handouts, outstanding issues, dependencies, implementation evidence and pending approvals.

**C. Historical opinions**

Previous agent reviews, rejected alternatives, old proposals and unresolved disagreements.

Historical opinions should not be mixed into the authoritative project state.

## **8. The initial onboarding round I would run**

Before letting G start the regular rotation, create `CYCLE_000_BASELINE`.

Give G, X and C identical documents and the same neutral onboarding prompt, with only their specialist perspective changed. Ask each to produce:

1. An independent understanding of PIE's current architecture.
2. A review of the organism blueprint and evolution roadmap.
3. Missing capabilities, contradictions and risks.
4. A ranked set of recommendations.
5. A candidate handout with 1–3 implementable tasks.

Do not show their outputs to one another until all three have submitted their independent assessments.

Then compare the candidate handouts, remove duplicate tasks, preserve disagreements and select the first approved work. **Do not automatically implement three agents' proposals just because all three produced them.**

For M and D, provide the source repository, the approved task, relevant architecture documents and the acceptance criteria when they enter the coding lane. They need the technical context necessary to implement and verify, not necessarily every historical council document.

## **9. Important changes to your original process**

| Your original approach                                | Recommended modification                                                                                                |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| G authors, M reviews, X receives M's review           | X performs a blind first review before seeing M's findings.                                                             |
| Send G's implementation report to X                   | Send the coding agent's completion report and underlying verification evidence.                                         |
| Consolidate M + G + X reviews for C                   | Give C G's original proposal, coding evidence, M's review and X's review. G is the author, not an independent reviewer. |
| C receives all conclusions and moves on               | C first makes its own assessment, then reconciles the other agents' findings.                                           |
| Every turn must create implementable work             | Require an actionable handout where justified; allow `NO_CHANGE_REQUIRED` when evidence supports no change.             |
| Give context again after an arbitrary number of turns | Use a current-state packet every turn and refresh the full onboarding pack every five cycles or at major milestones.    |
| M or D can implement and review                       | Separate implementation from verification for each change.                                                              |

## **10. The most important architectural decision**

I recommend treating the council as three distinct layers:

**Layer 1 — Intelligence and design**

H, C, G and X independently design, challenge and produce handouts.

**Layer 2 — Implementation**

M or D works against the actual source repository and implements approved handouts.

**Layer 3 — Verification and governance**

Independent agents assess evidence, reconcile disagreements, and the human approves changes and updates the authoritative project state.

This prevents the council from becoming a chain in which each agent simply trusts the previous agent. Each new agent should inherit the **latest verified project state**, not the previous agent's beliefs.

**My recommendation:** Start with `CYCLE_000_BASELINE`, onboarding G, X and C independently. Then begin `CYCLE_001` with G as the first regular author. Keep the human as the final decision-maker and retain one active implementation lane until the integration and recovery processes are reliable.

This approach also preserves your existing manual coordination and rotating-agent workflow while making it easier to automate later.&#x20;