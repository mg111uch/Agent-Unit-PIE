# H55 — Policy-as-Code: Rules Registry, Boundary Contracts & Closure Verification

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 4 · **1st** (H56–H59 register their invariants/checks here) |
| **Class** | Enforcement foundation · **Effort:** M–L |
| **Touches** | new `rules_registry` + contracts config + checks (new files), CI fast tier, State Brief section, docs. **No edits to frozen files, `digital_twins/` or `popula_dyn/` outside `ext/`** |
| **Strategist refs** | SD-024 · SD-029 · D6 (resolved) · H54 lesson · `moonshot_tooling_assessment` §1–§4 |
| **Needs from human** | approve adding **Import Linter** as a dev dependency (BSD; verify offline wheel + version pin); **PROJECT_RULES is human-owned** — you approve any wording change |

## 1. Why now (evidence-labelled)
- H54 found an **ack-starvation defect behind a “closed” outbox item**, and that the Batch 2 rehearsal crossed **0/32** process boundaries — closures were asserted, not verified — `HIST`.
- Rules live in `PROJECT_RULES.md`, `CONTRACT.md` (§2 forbidden flows, §3 tier mapping, §4 sample scope, §5 stamps), `HANDOVER.md`, `AGENTS.md`, STR-01 freeze, money/outreach invariants and my standing rules; CONTRACT says enforcement today is **one static test**, runtime enforcement “arrives with the bridge” — `DOC`.
- `PROJECT_RULES` says FireFlow is “never modified by these handouts”, yet economy/FF-track handouts modified it with approval and reported “no conflicts” — `DOC`/`HIST`. CONTRACT is **approved (2026-11-14)** while the decisions registry shows D6 open — `DOC` conflict.
- A circular dependency (`question_ops._pending`) previously blocked an integration test — `DOC` (earlier export).
- Import Linter: BSD; contract types forbidden / layers / independence / protected / acyclic-siblings; transitive analysis — `EXT` (accessed 2026-12-10).

## 2. Recon questions
1. Every rule statement in each source doc (id, text, section) and **how it is enforced today** (test name, guard, CI step, manual).
2. The module list and the actual import graph; existing cycles; any `sys.path` mutation; how `tests/test_integration_contract.py` works and what it cannot see (HTTP strings, SQL strings, dynamic imports).
3. Register items marked closed/DONE (S1/S2) and the evidence each cites (test, probe, doc only).
4. Can Import Linter run offline here (wheel, Python version, size, licence)? Which of the project's packages form its `root_package`s (multiple roots?).
5. How the State Brief obtains sections; where a “rules/closures” section fits.

## 3. Scope
**In:** machine-readable rules registry; import-boundary contracts; closure verification and flagging; ≥ 3 new guards for high-risk convention-only rules; PROJECT_RULES/decisions-registry amendment *proposals*; State Brief section.
**Out:** runtime enforcement of cross-process flows (arrives with the bridge), rewriting modules to remove cycles (report only unless trivial and safe), editing PROJECT_RULES without approval, deployment.

## 4. Design requirements
1. **Rules registry** (curated file → generated docs): `rule_id · text · source(doc§) · class (boundary / data-integrity / money / outreach / evidence-tier / process / doc) · severity · enforcement {test, guard, import-contract, probe, manual} · enforcing artifact · verify command · last result/time · status {ENFORCED, PARTIAL, MANUAL, BROKEN}`.
2. **Import contracts:** encode CONTRACT §2/hard-rules as *forbidden* contracts (SIM/`ext`, `model_discovery`, `data_vault` must not import FF clients, economy ledger writers, secret paths, stock `market.db` accessors); *layers* (kernel schemas lowest → modules); *independence/acyclic-siblings* where intended. Exceptions need written justification. Keep the existing static test until the contract set reaches parity, then supersede it. **Document what import contracts cannot see** (HTTP/SQL/dynamic) and keep string/SQL checks for those.
3. **Closure verification:** every closed S1/S2 item must name an executable check (test, probe, command) **or be flagged `UNVERIFIED CLOSURE`**. Run linked checks; State Brief shows counts and the list. Write checks for the **top-10 unverified closures by severity** (candidates: INT-01/02/04/06, FIN-01/02/04, OPS-01, REV-06, DBT-02/03) — include the cross-process outbox chain by linking H54's on-demand test.
4. **Unenforced-rule report:** rules with manual-only enforcement ranked by risk with a proposed guard; implement ≥ 3 (e.g., “no new module without module descriptor”, “no ledger-like row without owning Unit” detector, “docs claim `closed` only with a check id”).
5. **Amendment proposals (human decides):** (a) PROJECT_RULES FireFlow exception wording (economy/FF-track handouts may modify FF with human approval; SIM/TWN/SMDE handouts may not); (b) decisions registry: D6 resolved; (c) “closure rule” text. Deliver as a diff proposal, not an edit.
6. **CI/Brief:** contracts + registry verification in the fast tier; State Brief section “rules enforced n/N, unverified closures n, broken n”.

## 5. Deliverables
Rules registry + generator · import-contract config + results · closure verification + new checks · ≥ 3 guards · amendment proposals · State Brief section · tests · docs/registry/`PLAN_STATE.md` (`Handout history > H55` in SIM/TWN/SMDE READMEs where relevant).

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| P1 | Registry covers all rules in PROJECT_RULES, CONTRACT, HANDOVER, STR-01, money/outreach invariants, with enforcement type per rule |
| P2 | Import Linter installs offline with pinned version/licence recorded (or the gap is reported) |
| P3 | CONTRACT forbidden flows expressed as contracts; a deliberate violation in scratch breaks the contract (test) |
| P4 | Cycle/independence results reported; existing cycles listed with proposed fixes |
| P5 | Limits of import contracts documented; string/SQL static checks retained |
| P6 | Every closed S1/S2 item has a check id or an `UNVERIFIED CLOSURE` flag; count shown in State Brief |
| P7 | Top-10 unverified closures now have executable checks; results reported honestly (failures not hidden) |
| P8 | ≥ 3 new guards for convention-only rules, each with a failing-case test |
| P9 | Amendment proposals delivered as diffs; **no edit to PROJECT_RULES** |
| P10 | CI fast tier green; frozen files/`popula_dyn` outside `ext/` untouched; docs/registry updated |

## 7. Process & safety
Follow PROJECT_RULES/HANDOVER. New files only in frozen areas' vicinity. Adding the dependency needs your approval; pin and vendor the wheel. Do not weaken or delete existing checks. If a check reveals a real defect, report it prominently and fix only if in-scope and safe.

## 8. Risks & rollback
Contracts too strict → allow-list with justification and expiry. Registry rots → generated from a single curated file; CI fails if a rule lacks enforcement metadata. Rollback: additive; remove contract config.

## 9. Docs to update
New `rules_registry` doc, CONTRACT cross-links, HANDOVER, State Brief docs, registry/capability graph, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H55 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria P1–P10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Rules table summary (n by enforcement type/status) · Contract results · Cycle list
Closure verification table (item → check → result) · New guards · Amendment diffs (pasted)
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated · Decisions pending
```

### H55 — PASS (P7 outcomes PARTIAL for 4 probes) — 2026-12-10

Criteria: P1 MET (39 rules, `rules_registry.json`) · P2 MET (import-linter 2.17
BSD + grimp 3.20, Python 3.11.17, pin in `requirements-dev.txt`) · P3 MET
(4 forbidden contracts KEPT; scratch violation test breaks) · P4 MET (4 AST
SCC cycles listed in `rules_registry.md`; report-only) · P5 MET (limits
documented; static string/SQL guard restored) · P6 MET (43 closed S1/S2:
11 CHECKED, 32 `UNVERIFIED CLOSURE`, shown in State Brief `rules`) · P7
PARTIAL (executable probes for all 11 candidates; VERIFIED: INT-01/02/04,
FIN-01/02, DBT-02/03; PARTIAL honest: INT-06→H57 stamps, FIN-04 busy_timeout
kernel-side only, OPS-01 D1 open, REV-06 D2 open) · P8 MET (3 guards, each
with failing-case test) · P9 MET (diffs in `H55_amendment_proposals.md`;
PROJECT_RULES untouched) · P10 MET (CI 13/13 pass, freeze untouched).

Recon: Q1 39 rules inventoried with enforcement today (test 13, manual 15,
guard 4, import-contract 2, probe 5). Q2 lint-imports analysed 518 files /
2853 deps; `sys.path` mutation in 34 codebase files (reported, not fixed);
**cited `tests/test_integration_contract.py` was missing on disk** — restored.
Q3 51 DONE-marked register items, 43 at S1/S2 (incl. `(Closed` style);
evidence was mostly doc/test-count citations → flagged except top-11. Q4
wheel downloaded + installed pinned (see P2). Q5 State Brief = `SECTIONS`
probes in `state_brief.py`; added `sec_rules`.

Rules: 39 total — ENFORCED 19, PARTIAL 5, MANUAL 15, BROKEN 0.
Contracts: data_vault / model_discovery / SIM-ext / kernel forbidden sets
KEPT 4/4 in 2.2 s. One justified exception: ext `governance.actions` →
`modules.economy.pie_protocol` (CONTRACT §2 proposal path).
Cycles (report-only): kernel memory/persistence cluster (8 modules),
kernel contradiction_gate↔hypothesis_engine, 2 stock_analyser SCCs;
debate→`question_ops._pending` one-way edge documented (F12-13).

New guards: (1) closed-only-with-check detector; (2) simulator
`module.json` descriptor requirement (real tree clean); (3) owning-Unit
tag detector on economy.db — ratchet: 9 pre-existing untagged tables are
the baseline, CI fails only on new ones.

Amendment diffs: `H55_amendment_proposals.md` (A: PROJECT_RULES FF
exception SD-029; B: decisions.json D6 APPROVED 2026-11-14; C: closure
rule text). None applied.

Tests: new 21 (3 restored integration + 11 registry/contracts/guards +
7 closures); CI steps 12 → 13, all pass; doc parity 0 FAIL.
Deviations: layers/independence contracts not adopted — today's edges
(model_discovery→data_vault, kernel→argu_god) falsify the intended layering,
reported under P4 instead of forced; kernel→simulator forbid clause dropped
(Import Linter rejects ancestor-package forbids), noted in `.importlinter`.
Conflicts with PROJECT_RULES: none introduced; pre-existing PR-03/SD-029
wording conflict documented as proposal A.
New open items: 32 unverified closures (order by severity next);
cycle fixes (report-only here); Unit-tag baseline burn-down.
Docs updated: `rules_registry.md` (generated), CONTRACT cross-ref via
registry, `PLAN_STATE.md`, sim_twn README `Handout history > H55`,
BATCH4 handoff + HANDOVER status, State Brief `rules` section.
Decisions pending (human): proposals A/B/C above.
