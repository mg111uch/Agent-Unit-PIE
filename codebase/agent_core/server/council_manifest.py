"""Curated source manifest for Council Context Packs.

Pure data: which documentation an external council agent receives for each
preset, in reading order. Consumed by `council_pack.py`; nothing here reads or
writes files.
"""
from __future__ import annotations

DEFAULT_QUESTION = (
    "Review the current PIE architecture and coordination state. Identify the "
    "highest-leverage next steps, contradictions, and decisions the human owner "
    "must resolve. Do not assume access to code or live state beyond this pack."
)


def _f(path: str, **extra) -> dict:
    spec = {"path": path}
    spec.update(extra)
    return spec


def _g(pattern: str, **extra) -> dict:
    spec = {"glob": pattern}
    spec.update(extra)
    return spec


# IMP-D10: artifacts reviewers cited but packs never contained. Listed in
# the pack as NOT included so dependent claims resolve as UNK up front.
_ABSENT = [
    "Full PLAN_STATE.md beyond the head excerpt (rows past the excerpt "
    "are UNK — cite only the excerpt you were given)",
    "PIE_SNAPSHOT_001 full snapshot text (unless listed as a source above)",
    "Source code (e.g. harness_tools.py) — behaviour claims about code "
    "are UNK unless a supplied document states them",
]


ARCHITECTURE_GROUPS = [
    {
        "title": "Orientation",
        "intro": "Read first: what PIE is, how it is organised, and the "
                 "rules for interpreting every label in later documents.",
        "files": [
            _f("HANDOVER.md"),
            _f("README.md"),
            _f("organism_architecture/README.md"),
        ],
    },
    {
        "title": "Organism blueprint and map",
        "intro": "The canonical organism model: organs, responsibilities, "
                 "ownership and interfaces.",
        "files": [
            _f("organism_architecture/organism_blueprint.md"),
            _f("organism_architecture/architecture_map.md"),
            _f("organism_architecture/ownership_interfaces.md"),
        ],
    },
    {
        "title": "Gaps, decisions and roadmap",
        "intro": "What is still unresolved, what the human owner must decide, "
                 "and the staged evolution plan.",
        "files": [
            _f("organism_architecture/gaps_uncertainties.md"),
            _f("organism_architecture/decision_backlog.md"),
            _f("organism_architecture/evolution_roadmap.md"),
        ],
    },
    {
        "title": "Phase-0 reconciliation and console design",
        "intro": "How the architecture was reconciled with the shipped code and "
                 "the read-only Operator Console slice.",
        "files": [
            _f("organism_architecture/ORG_01_phase0_architecture_reconciliation.md"),
            _f("organism_architecture/ORG_02_operator_console_design.md"),
        ],
    },
    {
        "title": "Product vision",
        "intro": "Long-form intent behind the organism architecture.",
        "files": [_f("system_devpt_reports/vision.md")],
    },
]

COUNCIL_GROUPS = ARCHITECTURE_GROUPS + [
    {
        "title": "Council operating system",
        "intro": "How the rotating AI Development Council is organised and how "
                 "members are expected to contribute.",
        "files": [
            _f("pie_development_intelligence/README.md"),
            _f("pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md"),
            _f("pie_development_intelligence/council/AGENT_REGISTRY.md"),
            _f("pie_development_intelligence/council/AGENT_AVAILABILITY.md"),
            _f("pie_development_intelligence/council/ROTATION_POLICY.md"),
        ],
    },
    {
        "title": "Governance standards",
        "intro": "Rules for handouts, reviews, completion reports and decisions.",
        "files": [
            _f("pie_development_intelligence/governance/DEVELOPMENT_RULES.md"),
            _f("pie_development_intelligence/governance/REVIEW_POLICY.md"),
            _f("pie_development_intelligence/governance/HANDOUT_STANDARD.md"),
            _f("pie_development_intelligence/governance/COMPLETION_REPORT_STANDARD.md"),
            _f("pie_development_intelligence/governance/DECISION_REGISTER.md"),
        ],
    },
    {
        "title": "Live coordination state",
        "intro": "Current project state, next turn, open issues, conflicts and "
                 "handout registry as recorded by the coordination layer.",
        "files": [
            _f("pie_development_intelligence/state/PROJECT_STATE.md"),
            _f("pie_development_intelligence/state/NEXT_TURN.md"),
            _f("pie_development_intelligence/state/OPEN_ISSUES.md"),
            _f("pie_development_intelligence/state/CONFLICT_REGISTER.md"),
            _f("pie_development_intelligence/state/HANDOUT_REGISTRY.md"),
            _f("pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md"),
        ],
    },
    {
        "title": "Build truth and generated brief",
        "intro": "What the running system actually is, plus the generated state "
                 "brief and canonical decision ledger.",
        "files": [
            _f("system_devpt_reports/sim_twn/MISSION_MAP.md"),
            _f("system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md"),
            _f("system_devpt_reports/sim_twn/rules_registry.md"),
            _f("system_devpt_reports/sim_twn/decisions.json"),
            _f("generated_reports/state_brief.md"),
            _f("system_devpt_reports/frontend/README.md"),
        ],
    },
    {
        "title": "Execution ledger excerpt",
        "intro": "Only the most recent portion of the long handout ledger is "
                 "included; earlier handouts are summarised in the state files.",
        "files": [
            _f("system_devpt_reports/sim_twn/PLAN_STATE.md", head=400,
               note="Excerpt: first 400 lines (recent-handout table at head; AC-G03)."),
        ],
    },
]

HANDOUT_GROUPS = [
    {
        "title": "Current work brief",
        "intro": "Handover plus the generated state brief for the active handout.",
        "files": [
            _f("HANDOVER.md"),
            _f("generated_reports/state_brief.md"),
        ],
    },
    {
        "title": "Coordination state",
        "intro": "What the council believes is done, next, blocked or conflicting.",
        "files": [
            _f("pie_development_intelligence/state/PROJECT_STATE.md"),
            _f("pie_development_intelligence/state/NEXT_TURN.md"),
            _f("pie_development_intelligence/state/OPEN_ISSUES.md"),
            _f("pie_development_intelligence/state/CONFLICT_REGISTER.md"),
            _f("pie_development_intelligence/state/HANDOUT_REGISTRY.md"),
        ],
    },
    {
        "title": "Rules and decisions",
        "intro": "Guards that constrain implementation plus the canonical "
                 "decision ledger.",
        "files": [
            _f("system_devpt_reports/sim_twn/rules_registry.md"),
            _f("system_devpt_reports/sim_twn/decisions.json"),
        ],
    },
    {
        "title": "Architecture pointer",
        "intro": "Compact map of responsibilities; use the Architecture Core "
                 "preset when full design context is required.",
        "files": [_f("organism_architecture/architecture_map.md")],
    },
    {
        "title": "Execution ledger excerpt",
        "intro": "Recent handout history for the active work stream.",
        "files": [
            _f("system_devpt_reports/sim_twn/PLAN_STATE.md", head=200,
               note="Excerpt: first 200 lines (recent-handout table at head; AC-G03)."),
        ],
    },
]

BATCH10_GROUPS = [
    {
        "title": "Batch 10 outcome",
        "intro": "What the closed Batch 10 delivered (H85–H89), including "
                 "evidence, disclosures and exit outcomes. Read this before "
                 "planning the next handout batch.",
        "files": [
            _f("system_devpt_reports/sim_twn/Handouts_completion_review/"
               "H85_H89_BATCH10_combined_report.md"),
        ],
    },
] + ARCHITECTURE_GROUPS + [
    {
        "title": "Current state for next-batch planning",
        "intro": "Live coordination state, guards, canonical decisions and the "
                 "recent ledger tail the next batch must build on.",
        "files": [
            _f("pie_development_intelligence/state/PROJECT_STATE.md"),
            _f("pie_development_intelligence/state/NEXT_TURN.md"),
            _f("pie_development_intelligence/state/OPEN_ISSUES.md"),
            _f("pie_development_intelligence/state/CONFLICT_REGISTER.md"),
            _f("pie_development_intelligence/state/HANDOUT_REGISTRY.md"),
            _f("generated_reports/state_brief.md"),
            _f("system_devpt_reports/sim_twn/rules_registry.md"),
            _f("system_devpt_reports/sim_twn/decisions.json"),
            _f("system_devpt_reports/sim_twn/PLAN_STATE.md", head=300,
               note="Excerpt: first 300 lines (recent-handout table at head; AC-G03)."),
        ],
    },
]

AUTHORING_GROUPS = BATCH10_GROUPS + [
    {
        "title": "Authoring standards",
        "intro": "The handout, completion-report, review and development rules "
                 "the author must follow.",
        "files": [
            _f("pie_development_intelligence/governance/HANDOUT_STANDARD.md"),
            _f("pie_development_intelligence/governance/COMPLETION_REPORT_STANDARD.md"),
            _f("pie_development_intelligence/governance/REVIEW_POLICY.md"),
            _f("pie_development_intelligence/governance/DEVELOPMENT_RULES.md"),
        ],
    },
    {
        "title": "PDI operating model",
        "intro": "How PIE Development Intelligence, the council rotation and the "
                 "review turns are supposed to work.",
        "files": [
            _f("pie_development_intelligence/README.md"),
            _f("pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md"),
            _f("pie_development_intelligence/council/AGENT_REGISTRY.md"),
            _f("pie_development_intelligence/council/ROTATION_POLICY.md"),
        ],
    },
    {
        "title": "Agent core reference",
        "intro": "Orchestrator, loop, tools, providers and guardrails, for "
                 "architecture changes that touch agent_core.",
        "files": [_f("system_devpt_reports/agent_core/README.md")],
    },
    {
        "title": "Handout density reference",
        "intro": "One real Batch 10 handout. Use it as a rigour reference, not a "
                 "length target; Batch 11 handouts must be much shorter.",
        "files": [
            _f("legacy_project_docs/Handouts/pie_batch10_handouts/"
               "H89_self_map_truth_ii.md"),
        ],
    },
    {
        "title": "Canonical baselines",
        "intro": "Pinned numbers every author/reviewer must quote verbatim "
                 "(IMP-D07) — never paraphrase or mix runs.",
        "files": [
            _f("system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md"),
        ],
    },
]

REVIEW_GROUPS = [
    {
        "title": "Review standards",
        "intro": "Handout structure, completion evidence, risk-based review and "
                 "development rules the reviewer must enforce.",
        "files": [
            _f("pie_development_intelligence/governance/HANDOUT_STANDARD.md"),
            _f("pie_development_intelligence/governance/COMPLETION_REPORT_STANDARD.md"),
            _f("pie_development_intelligence/governance/REVIEW_POLICY.md"),
            _f("pie_development_intelligence/governance/DEVELOPMENT_RULES.md"),
        ],
    },
    {
        "title": "Council rotation",
        "intro": "Who may review, how turns are assigned, and how findings are "
                 "recorded without changing authorship.",
        "files": [
            _f("pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md"),
            _f("pie_development_intelligence/council/AGENT_REGISTRY.md"),
            _f("pie_development_intelligence/council/ROTATION_POLICY.md"),
        ],
    },
    {
        "title": "Architecture facts",
        "intro": "Compact architecture map, ownership boundaries and gaps for "
                 "fact-checking the draft.",
        "files": [
            _f("organism_architecture/architecture_map.md"),
            _f("organism_architecture/ownership_interfaces.md"),
            _f("organism_architecture/gaps_uncertainties.md"),
        ],
    },
    {
        "title": "Decision baseline",
        "intro": "Canonical decisions and open decisions the review must respect.",
        "files": [
            _f("system_devpt_reports/sim_twn/decisions.json"),
            _f("organism_architecture/decision_backlog.md"),
            _f("system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md"),
        ],
    },
]

COUNCIL_TURN_GROUPS = [
    {
        "title": "Review standards",
        "intro": "Handout structure, review modes and finding format.",
        "files": [
            _f("pie_development_intelligence/governance/HANDOUT_STANDARD.md"),
            _f("pie_development_intelligence/governance/REVIEW_POLICY.md"),
            _f("pie_development_intelligence/council/ROTATION_POLICY.md"),
        ],
    },
    {
        "title": "Architecture slice",
        "intro": "Map, ownership boundaries and current gaps needed to judge the "
                 "one handout under review.",
        "files": [
            _f("organism_architecture/architecture_map.md"),
            _f("organism_architecture/ownership_interfaces.md"),
            _f("organism_architecture/gaps_uncertainties.md"),
        ],
    },
    {
        "title": "Decision baseline",
        "intro": "Rules and canonical decisions the reviewer may not silently "
                 "overturn.",
        "files": [
            _f("system_devpt_reports/sim_twn/rules_registry.md"),
            _f("system_devpt_reports/sim_twn/decisions.json"),
            _f("system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md"),
        ],
    },
]

AGENT_CORE_GROUPS = [
    {
        "title": "Agent core reference",
        "intro": "How the agent orchestrator, tool registry, loop, providers, "
                 "persistence and guardrails fit together.",
        "files": [
            _f("system_devpt_reports/agent_core/README.md"),
        ],
    },
    {
        "title": "Workflow contracts (JSON)",
        "intro": "Executable state-machine contracts: nodes, outputs, success "
                 "tokens, edges and persistence keys. Every JSON file in "
                 "data/workflows is included automatically.",
        "files": [_g("data/workflows/*.json")],
    },
    {
        "title": "Workflow references (Markdown)",
        "intro": "Per-workflow operating notes, state tables and driver "
                 "instructions. Every Markdown file in data/workflows is "
                 "included automatically.",
        "files": [_g("data/workflows/*.md")],
    },
]

PRESETS = {
    "architecture": {
        "label": "Architecture Core",
        "prefix": "ARCH",
        "audience": "An external architect or planning agent new to PIE",
        "purpose": "Understand the organism architecture from documents alone "
                   "before proposing or reviewing design work.",
        "reading_order": "Orientation -> blueprint and map -> gaps and roadmap "
                         "-> phase-0 design -> vision.",
        "groups": ARCHITECTURE_GROUPS,
    },
    "batch10": {
        "label": "Batch 10 → Next Batch",
        "prefix": "B10",
        "audience": "Claude or another planning agent asked to plan the next "
                    "handout batch",
        "purpose": "Understand what Batch 10 shipped and the current organism "
                   "architecture before proposing the next batch of handouts.",
        "reading_order": "Batch 10 outcome -> architecture core -> current "
                         "coordination state -> guards and decisions -> ledger "
                         "excerpt.",
        "groups": BATCH10_GROUPS,
    },
    "authoring": {
        "label": "Claude Authoring Input",
        "prefix": "AUTH",
        "audience": "Claude, asked to author one batch in a single response",
        "purpose": "One-file context for the authoring prompt: Batch 10 review, "
                   "architecture core, current state, governance and PDI rules, "
                   "agent-core reference and one handout density example.",
        "reading_order": "Batch 10 outcome -> architecture -> current state -> "
                         "authoring standards -> PDI model -> agent core -> "
                         "handout density example.",
        "groups": AUTHORING_GROUPS,
        "absent": _ABSENT,
    },
    "review": {
        "label": "ChatGPT Review Input",
        "prefix": "REVW",
        "audience": "ChatGPT, asked to review and improve an authored batch",
        "purpose": "One-file review context: standards, council rotation, "
                   "architecture facts and decision baseline. The authored draft "
                   "is added as an extra input at bundle time.",
        "reading_order": "Review standards -> council rotation -> architecture "
                         "facts -> decision baseline.",
        "groups": REVIEW_GROUPS,
        "absent": _ABSENT,
    },
    "council_turn": {
        "label": "Council Turn Input",
        "prefix": "TURN",
        "audience": "One council member reviewing one handout",
        "purpose": "One-file per-turn context: review rules, architecture slice "
                   "and decision baseline. The single handout and review prompt "
                   "are added at bundle time.",
        "reading_order": "Review standards -> architecture slice -> decision "
                         "baseline -> the one handout under review.",
        "groups": COUNCIL_TURN_GROUPS,
        "absent": _ABSENT,
    },
    "workflows": {
        "label": "Agent Core & Workflows",
        "prefix": "WFS",
        "audience": "An external agent asked to review the agent core and "
                    "propose amendments to the workflow contracts",
        "purpose": "Consolidate the agent orchestration reference with every "
                   "workflow JSON contract and Markdown reference so an external "
                   "agent can propose concrete, contract-level amendments.",
        "reading_order": "Agent core reference -> workflow JSON contracts -> "
                         "workflow Markdown references.",
        "groups": AGENT_CORE_GROUPS,
    },
    "council": {
        "label": "Full Council Review",
        "prefix": "CNCL",
        "audience": "A rotating Development Council member asked for a full review",
        "purpose": "Hold the complete architecture, governance, coordination and "
                   "build-truth context needed for an independent council opinion.",
        "reading_order": "Orientation -> blueprint -> gaps -> council rules -> "
                         "governance -> live state -> build truth -> ledger excerpt.",
        "groups": COUNCIL_GROUPS,
    },
    "handout": {
        "label": "Handout Context",
        "prefix": "HNDT",
        "audience": "A council member reviewing or preparing one handout",
        "purpose": "Focus on the active work stream without loading the full "
                   "architecture corpus.",
        "reading_order": "Current brief -> coordination state -> rules and "
                         "decisions -> architecture pointer -> ledger excerpt.",
        "groups": HANDOUT_GROUPS,
    },
}
