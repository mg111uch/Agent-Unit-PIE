# PIE — Strategic Assessment (Architectural Strategist, Level B)

> **Date:** 2026-12-03 · **Information boundary:** documentation + architectural maps only (no source code). **Inputs:** `prompt_master.md`; `files_export_20261203-094636.txt` (HANDOVER, master README v2.1, 22 module/L1 docs, kernel usage manual, sim extension contract, doc-parity spec); my own prior doc set (2026-10-19).
> **Evidence labels (prompt_master §4.2):** `DOC` documented · `MAP` map-observed · `HIST` historical record · `INF` inferred · `ASM` assumed · `UNK` unknown · `PRO` proposed.
> **Freshness:** newest dated evidence 2026-12-03 (F-03 approvals closure), 2026-12-02 (doc-parity gate), 2026-11-28 (kernel usage re-verify, iteration-50 example). Oldest still-load-bearing statements: master README §13–14 (snapshot 2026-09-15/10-19 — **stale**, see D.4).

---

## A. Executive assessment

**State.** In ~6 weeks the project closed almost every P0/P1 item from my 2026-10-19 register `DOC`: live outbox→poller→kernel loop (test-mode), scoped agent identity, money control plane (`MONEY_MODE`, kill switch, daily cap, escrow-off default, legal sign-off gate), tax/reconciliation/audit chain, QC primitives, customer portal, approval inbox, CI, local backup + restore tooling, LLM budgets, GeM CSV import. A second, larger track appeared that my earlier docs did not cover: a **research engine** (TWN + SIM + SMDE, handouts H01–H33) with an aggregate bottleneck model, human-agent core, governance engine, a data vault (PWT/WDI/Eurostat/OWID), 217-country accounts, and stylized-fact gates `DOC`.

**Most important discoveries.**
1. **The binding constraint has moved from engineering to operations and traction.** Plumbing is largely closed; **no document records a send, reply, pilot or rupee** (REV-01 still open), no unattended revenue scheduler is documented, and `send` transport/compliance (REV-06) is still unverified `DOC`. Velocity went into infrastructure and the research engine (33 research handouts vs. zero documented customer interactions) `INF`.
2. **`kernel.db` suffered structural corruption and was rebuilt (~2026-11-28)** while the **off-machine encrypted backup is still unset** `DOC`. SQLite's own guidance says copying a live DB mid-transaction yields a corrupt copy and recommends the backup API / `VACUUM INTO` (§F-1). This is the highest-severity reliability fact in the corpus.
3. **FireFlow still has production-blocking security residuals**: JWT default-secret fallback, admin hardcoded to user id 1, no request logging/error tracking, Next.js pinned at 15.3.3 `DOC`. 15.3.3 is inside the affected range of CVE-2025-66478 (fixed in 15.3.6) *if* the app uses the App Router (§F-2; router type `UNK`). A public magic-link portal now exists, so exposure is real.
4. **The research engine is honest and has just shown its limits**: stylized-fact stamp **1/6**; only 10/109 parameters sourced; sourcing *removes* the 1000× result (hybrid ranges: 0.0%); materials series blocked; city output/infrastructure layer missing; GDP backcast MAPE 254% `DOC` (H18–H20). Its "100×/1000×" is an **economic-output multiple**, not the multidimensional composite the mission defines — the mission's measurement framework **does not yet exist** as an artifact `INF`.
5. **Strategic memory infrastructure is unusually good** (kernel as active log, capability graph of 67 capabilities, 202 distilled module facts, doc-parity gate) but its *discoverability* is degrading: doc-parity gate reports **0/16 PASS, 16 VERIFY** and several docs now contradict each other (§D.4) `DOC`.

**Biggest opportunities.** (i) Convert built infrastructure into first revenue through a small number of operational enablers (outreach transport, unattended runner, rehearsal harness, digest). (ii) Anchor the 1000× ambition to a measurable, guarded index using data the vault already holds. (iii) Make durability and security non-negotiable before real money or real customers touch the system.

**Most critical risks.** Data loss (corruption + no off-machine backup) · public-facing security residuals · compliance exposure at first outreach (DPDP core obligations effective **13 May 2027**; consent-manager rule live since 13 Nov 2026 — §F-5) · *infrastructure-over-traction* drift · research claims outrunning evidence · documentation drift degrading every advisory session.

**Recommended direction.** *Operate, don't expand.* Next batch: durability → FireFlow hardening → outreach transport (sink-first, compliance-gated) → revenue operations runner + pilot rehearsal → Civilizational Capability Index v0. Hold new simulation mechanisms until the index exists and gate recovery is planned. Keep the Moonshot ladder locked; park standalone modules.

---

## B. Current-state architecture

```
REAL WORLD ── FireFlow (identity · tasks · escrow-off-by-default · ledger · tax · portal · approvals · sensors)
     │   gateway: proposal envelopes (scoped agent key) · receipts · OUTBOX → /api/pie/events → pie_poller → inbox.py → kernel bus   [DOC: live, test-mode]
     ▼
PIE  ├ agent_core (loop, 59 tools, 12 economic_* tools, tool-search, MCP, honesty gate, tier-2 router, audit, rate limits)
     ├ KERNEL (kernel.db) memory · lineage · validity · relation retriever · claim-strength ladder · bus · registry(67) · capability graph(F-04) · project_history(iterations/handouts/facts)
     ├ SIMULATION: popula_dyn (frozen core + urban pack) · ext/ research engine (bottleneck, humans, governance, gates) · [VSE, stock: standalone]
     ├ TWINS: Kanpur 3/10, Delhi 4/10 observed fields · company_twin.v1 · country_accounts.db (217 countries)
     ├ ECONOMY (economy.db): opportunity · prospects · templates(2) · outreach drafts · delivery/QC · portal · approvals · jobs
     └ DEV LOOP: research_development workflow · autonomy gate L0–L6 · eval harness · doc-parity gate · CI
```

**Existing feedback loops** `DOC`: (1) research/dev loop (live); (2) FireFlow→kernel event loop (live, test-mode); (3) twin→popula→finding loop (one slice); (4) stylized-fact gates → `model_gaps.json` failure ledger (live, honest); (5) iteration→kernel `project_history`→generated log (live).
**Not yet closed** `INF`: revenue loop against a real counterparty; governance engine → economy/FireFlow writes ("that is H16" — status `UNK`); strategist-recommendation outcome tracking (no decision-outcome ledger in the kernel yet beyond iteration logs); real sensor network; hierarchy retriever.

**Shared infrastructure & single points of failure** `INF`: one host (CPU-bound; training one at a time `DOC`); one operator; SQLite for kernel, economy, market, country accounts, run store, FireFlow, code_rag; local-only backups.

---

## C. Capability inventory

| Capability | Purpose | Documented state | Maturity | Evidence conf. | Known gaps |
|---|---|---|---|---|---|
| Kernel cognition (memory, lineage, validity, bus) | persistent cognition | broad, tested; smoke 14/15; registry 17/20/21/9 | High | High (README+usage 11-28) | corruption event; embedding cold-start silently degrades (FN 4/7); hierarchy retriever dormant |
| Capability knowledge graph (F-04) | system self-model | 67 caps / 101 nodes / 186 edges, hash parity in CI | Medium | Medium | no mission-pillar, strategic-value or evidence-confidence attributes; 21 DORMANT unresolved |
| Dev loop + autonomy gate + eval harness | self-development | live; 5/5 eval | High | High | measured self-improvement trend not reported |
| Agent runtime | tools/loop | mature; economic tools; honesty gate | High | High | system-prompt A/B HOLD (1,102 tok vs ≤1,024) |
| Debate/belief | epistemic validation | all DBT items closed | High | High | `_pending` circular dep blocks integration test |
| popula_dyn core + urban pack | policy lab | scale-invariant; one lever FALSIFICATION_PASSED | Medium | High | other levers HYPOTHESIS; agricultural lineage |
| Research engine (ext/) | theory sandbox for 100×/1000× | very rigorous, gates 1/6 | Medium (method) / Low (validity) | High | 99/109 params unsourced; backcast fails; welfare circular; no city output layer; materials blocked |
| SMDE data vault | sourced parameters | 4 fetchers, content validators, manifests | Medium | High | coverage 9.2%; materials/MRIO undecided |
| Digital twins | state estimate | Kanpur 3/10, Delhi 4/10 observed | Low–Medium | High | real feeds; VOI ranking; third-city test |
| Economy revenue loop | earn | complete in code; GeM CSV; QC; portal | High (code) / **Unknown (traction)** | High (code) / **Low (traction)** | no recorded revenue; 2 templates; no scheduler; transport `UNK` |
| Job agent | personal revenue experiment | built; packs pending manual submit | Medium | Medium | JOB-01…04 open; employer discovery |
| FireFlow execution core | enforcement | money plane, escrow-off default, tax, recon, audit chain | High | High | JWT/admin/logging residuals; Postgres path undecided; economic UIs API-only |
| FireFlow sensors | human sensing | anti-fraud ✅ | Medium | Medium | collusion tests (SEN-01) open; self-reported benchmarks |
| Frontend (viewer) | read-only UIs | approvals, portal, twin, paper, plugins | Medium | High | no frontend tests; economy panels absent |
| Atlas + doc parity | self-documentation | gate live | Medium | High | parity 0/16 PASS |
| Ops (CI, healthcheck, backup, secret scan, freeze guard) | reliability | CI live | Medium | High | **off-machine backup unset**; no monitoring/alerting doc |
| stock_analyser · VSE · control-works · content_planner | standalone domain modules | stock closed; VSE MVP complete; others undocumented here | n/a | Medium | no mission link; `content_planner` has no L1 doc (`UNK`) |

---

## D. Mission-gap analysis

### D.1 By mission level (prompt_master §2.3)

| Level | Verdict | Evidence |
|---|---|---|
| **A — Immediate execution** | **Weakest.** Enablers built, traction unrecorded. | REV-01 open; transport/compliance unverified; no unattended runner; 2 service templates |
| **B — Capability expansion** | Broad and honest; **validity-limited**. | gates 1/6; 10/109 sourced; twins 3–4/10 |
| **C — Civilizational ambition** | **Anchor missing.** | No pillar framework; engine measures output multiples only; space only an architecture diagram |

### D.2 By pillar of the 1000× framework (prompt_master §2.2) — *measurement readiness*

| Pillar | What exists `DOC` | Missing |
|---|---|---|
| Economic capacity | country_accounts (GDP, capital, investment, savings); growth-frontier gate passes | defined composite, baseline year, thresholds |
| Human productivity | PWT/WDI labour fields; human core (uncalibrated); welfare 9 dims (health/material circular w/ GDP) | indicator set (human capital, health, schooling), non-circular welfare |
| Scientific capability | internal hypothesis/claim ladder only | external measure (R&D intensity, researchers, publications); reproducibility metric |
| Technological capability | VSE (silicon simulator) — no consumer | measure of deployable technology capability |
| Industrial capacity | FireFlow industrial_b2b, supplier graph (lite); engine land/materials constraints | industrial output/capacity indicators; Indian ASI-type series |
| Energy & resources | energy constraint; G6 energy CAGR fails; **materials blocked** | global/national materials series (see F-4) |
| Infrastructure | city road km, budgets (observed, now mapped) | output/infrastructure layer (G2), access indicators |
| Civilizational resilience | none | methodology only; do not fabricate |
| Space capability | ARCHITECTURE.md target (technology graph → ISRU) | national baseline; methodology only |

### D.3 Complexity & sprawl (prompt_master §10) `INF`
~19 modules/plugins; 21 DORMANT registry entries awaiting review; five plugin UIs; standalone modules (stock, VSE, control-works, content_planner) with no integration path. **Recommendation:** classify every capability `CORE | SUPPORT-TOOL | PARKED | SEPARATE-VENTURE` in the capability graph (Batch 2) and stop new work on PARKED items.

### D.4 Documentation conflicts (protocol §4.2 — identify, interpret, resolve; no silent choice)

| # | Conflict | Interpretations | Proposed resolution |
|---|---|---|---|
| 1 | HANDOVER: FireFlow backend tests via `bun test` · FireFlow README: jest/`npm test` | runner migrated vs doc drift | coding agent states the real command in H41 recon; fix the stale doc |
| 2 | Master README §13–14 (“recommended next iteration”, 09-15 snapshot) vs closed markers elsewhere in the same file | un-refreshed snapshot | regenerate §13–14 from kernel facts (Batch 2, S6) |
| 3 | Dev loop “12-node” (kernel/HANDOVER) vs graph_editor catalogue “14 nodes/17 edges” | node count grew with subgraph additions | state node count from `workflow_engine` in generated doc |
| 4 | Economy runbook still shows shared `pie_operator` login while INT-02 is closed | runbook not updated | H43 updates runbook to scoped agent key |
| 5 | popula_dyn README has no pointer to `ext/` research engine; sim_twn README indexes it | discoverability gap | add pointer in H44/Batch 2 doc pass |
| 6 | digital_twins §6–7 say relation retriever dormant; kernel says active (KRN-02) | stale text | doc pass |
| 7 | FireFlow README §4 `[VERIFY FIN-08]` open vs §3.9 FIN-08 closed (DB triggers) | stale marker | doc pass |
| 8 | Kernel README lists `eco_sim→sim_eco_sim` as discovered; master says eco_sim has **no code** | registry text stale | doc pass |
| 9 | agent_runtime §7 “smoke 9/9 (2026-08-29)” vs kernel “14/15 (2026-11-28)” | stale | doc pass |
| 10 | `sim_twn/integration/CONTRACT.md` “proposed, awaiting approval” — content not supplied | pending human decision | D6 in master_handout; supply file next session |

---

## E. Architectural recommendations (scored)

**Weights (explicit, revisable):** Mission impact .10 · Economic value .15 · Capability unlock .12 · Strategic leverage .12 · Urgency .12 · Feasibility .10 · Integration fit .08 · Reliability impact .12 · Maintenance burden (10 = light) .04 · Evidence confidence .05. Scores 0–10 `PRO`.

| Rank | Candidate | Score | Class | Selected |
|---|---|---|---|---|
| 1 | S1 Durability + silent-degradation pack | **7.65** | critical risk reduction | **H40** |
| 2 | S3 Revenue ops runner + digest + pilot rehearsal | **7.62** | immediate revenue | **H43** |
| 3 | S2 FireFlow production hardening | **7.41** | critical risk reduction | **H41** |
| 4 | S4 Outreach transport + compliance gate | **7.15** | immediate revenue / compliance | **H42** |
| 5 | S6 Strategist brief + doc-parity remediation | 6.99 | foundational | Batch 2 (needs H40/H43 metrics) |
| 6 | S5 Civilizational Capability Index v0 | 6.97 | long-term mission anchor | **H44** (portfolio rule: tie within noise; only Level-C item) |
| 7 | S7 Offer productization (ICP + SKUs) | 6.62 | immediate revenue | Batch 2 (needs human decision D5) |
| 8 | S10 Twin real feeds + VOI ranking | 6.03 | capability | Batch 3 |
| 9 | S11 Capability-graph mission alignment + dormant review | 5.88 | foundational | Batch 2/3 |
| 10 | S8 Research-engine gate recovery | 5.80 | capability | Batch 3 (after H44) |
| 11 | S9 Materials data (UNEP-IRP GMFD) | 5.73 | capability | Batch 3 |
| 12 | S12 Governance→economy/FireFlow | 5.30 | integration | blocked on D6 |
| 13 | S14 Sensor anti-collusion | 5.27 | trust | before any sensor pilot |
| 14 | S13 Job module | 5.03 | personal revenue | opportunistic |

Component scores: `strategic_assessment` appendix is the scoring table in `master_handout.md` §3. **Conditions that change the ranking:** a real customer reply (promotes S7, S3); a corruption recurrence (promotes S1 further, may require Postgres/WAL redesign); counsel advice that outreach is blocked until May 2027 (demotes S4 to sink-only, promotes S7 inbound channels); data-source licence failure for H44 indicators (narrows pillar coverage, not the design).

**Alternatives considered (major):** (a) *Continue research-engine handouts* — rejected for now: evidence shows more mechanisms do not improve validity; gaps are data/units/gates. (b) *Migrate SQLite→Postgres immediately* — deferred: corruption root cause unknown; fix cause + backups first, decide with evidence (H40). (c) *Build a CRM/outreach platform* — rejected: reuse existing pipeline; add transport only. (d) *Defer index until more data* — rejected: index design is the missing target and is cheap with existing data.

---

## F. External research (accessed 2026-12-03)

| # | Question | Source & finding | Adopt / adapt / reject | Cost / risk |
|---|---|---|---|---|
| F-1 | How do SQLite databases get corrupted; how to back up safely? | sqlite.org “How To Corrupt An SQLite Database File”: a backup copy made mid-transaction can mix old/new content; best practice is the **backup API** (or `VACUUM INTO`); rogue file-descriptor writes, journal/WAL file moves, and locking violations also corrupt. | **Adopt** as H40 design basis (no raw file copies of live DBs; audit every process touching the DBs, incl. plugin kill paths) | Low |
| F-2 | Is Next.js 15.3.3 safe? | Next.js advisory CVE-2025-66478 (3 Dec 2025, CVSS 10.0, RSC deserialization RCE): affects 15.x/16.x **App Router**; Pages Router & 14.x stable not affected; fixed in **15.3.6** (and 15.0.5/15.1.9/15.2.6/15.4.8/15.5.7/16.0.7); “no workaround”; rotate secrets after patching. | **Adopt**: H41 establishes router type, upgrades, rotates secrets | Low |
| F-3 | How should a multidimensional composite avoid hiding failures? | OECD/JRC *Handbook on Constructing Composite Indicators* (Nardo et al., 2005/2008): aggregation is a distinct design step; geometric aggregation gives partial compensability; where goals must not trade off (e.g., sustainability), a non-compensatory approach is recommended; robustness requires uncertainty/sensitivity analysis. UNDP's HDI uses a geometric mean (since 2010). | **Adopt/adapt** for H44: geometric composite + independent guardrails + weight-uncertainty analysis | Low |
| F-4 | What data can unblock the *materials* gap (H19 “blocked”)? | UNEP IRP **Global Material Flows Database**: 1970–2024, 200+ countries, extraction, trade, footprints, publicly accessible. **EXIOBASE** newest releases (3.9+, 3.10.1 Mar 2026) carry a customized **non-commercial** derivative licence and are tens of GB; v3.8-era releases are CC-BY-SA; REX3 (v3.8-based) is CC BY 4.0. | **Adopt** IRP GMFD first (Batch 3); **defer MRIO**; **reject** EXIOBASE ≥3.9 unless licensed (commercial intent) | Low (GMFD) / High (licence) |
| F-5 | When do India's DPDP obligations bite? | DPDP Rules 2025 notified 13/14 Nov 2025; Rules 1,2,17–21 immediate; **Rule 4 (consent managers) from 13 Nov 2026**; core fiduciary obligations (notice, consent, security, retention, etc.) **13 May 2027**; SPDI Rules 2011 remain until then. | **Adopt**: build outreach/data handling to the 2027 standard now (H42); counsel review before live sending | Medium |

*Not researched (deliberately):* payment aggregator/escrow regulation and GST/TDS specifics — remain counsel/CA gates `UNK`; the project has already encoded a human sign-off gate.

---

## G. Prioritized roadmap & readiness gates

| Horizon | Items | Readiness gate to enter |
|---|---|---|
| **Immediate (Batch 1)** | H40 durability · H41 FF hardening · H42 outreach transport · H43 revenue runner/rehearsal · H44 CCI v0 | human approval of each handout |
| **Near term (Batch 2)** | strategist brief + doc parity; offer productization (ICP+SKUs); capability-graph mission alignment; MRIO/materials decision memo; first real pilot operations (human-led) | Batch 1 PASS; D5 answered |
| **Near term (Batch 3)** | twin real feeds + VOI; research-engine gate recovery (backcast, G2); materials ingestion; governance→economy (if D6 approved) | CCI v0 baseline exists; gate-recovery plan approved |
| **Medium** | recurring SKUs; second city generality; sensor pilot (after SEN-01); Postgres decision with evidence; hierarchy retriever (only if a consumer exists) | G1 first paid pilot |
| **Long** | calibrated national twin; industrial capability graph; technology graph | CCI ≥ 3 pillars covered; gates ≥ 3/6 |
| **Mission horizon** | space/lunar capability measurement & modelling | ⛔ locked until medium-term gates met |

**Scenarios (prompt §11):**

| | Conservative | **Balanced (recommended)** | Aggressive |
|---|---|---|---|
| Scope | H40+H41 only; revenue stays manual | Batch 1 as proposed | Batch 1 + research gate recovery + productization in parallel |
| Time to first-pilot readiness | slowest | ~Batch 1 + 1 | fastest on paper |
| Risks | traction delayed again | moderate; single host/operator load | operator overload, host CPU contention, unreviewed money/outreach paths |
| Reversibility | high | high | medium |
| Alignment | Level A weak | A/B/C balanced | B-heavy |

---

## H. Questions & unknowns

**Answerable by the coding agent (recon built into handouts):** real FireFlow test command (bun vs jest) · Next.js router type · what `send` does today · kernel.db PRAGMAs and every process opening it · current funnel numbers · count of CCI-indicator coverage in existing vault snapshots · whether H16 (governance→economy write) shipped · what `content_planner` is.
**Requiring the human operator:** D1 backup target & key custody · D2 sender domain + counsel review · D3 where the runner lives + daily LLM budget · D4 weighting assumption for CCI · D5 ICP + 3 SKUs · D6 approve/reject `integration/CONTRACT.md` · D7 execution mode · D8 research-engine freeze.
**Docs not supplied:** `PROJECT_RULES.md`, `PLAN_STATE.md`, `05_implementation_plan.md`, module `roadmap.md`/`status.md` — handouts defer to them and require conflicts to be reported.

---

## I. Strategic decision ledger (all `PENDING` human approval)

| ID | Date | Problem → Recommendation | Evidence | Alternatives | Score | Impl. | Supersedes |
|---|---|---|---|---|---|---|---|
| SD-001 | 12-03 | “Next iteration” of 10-19 (loop proof → money safety → revenue sprint) → mark largely implemented; shift focus to durability, hardening, operations | DOC closures (§A) | keep old plan | — | — | 10-19 master §14 |
| SD-002 | 12-03 | Corruption + no off-machine backup → H40 | usage.md, HANDOVER, F-1 | Postgres now | 7.65 | — | — |
| SD-003 | 12-03 | FF security residuals → H41 | FF README, F-2 | defer until live | 7.41 | — | — |
| SD-004 | 12-03 | Unverified send/compliance → H42 (sink-first) | REV-06 open, F-5 | build CRM platform | 7.15 | — | — |
| SD-005 | 12-03 | No unattended revenue ops → H43 | agent_runtime §8 | manual only | 7.62 | — | — |
| SD-006 | 12-03 | 1000× lacks measurable anchor → H44 | prompt §2.2, H03/H20, F-3 | wait for data | 6.97 | — | — |
| SD-007 | 12-03 | Research engine validity gap → **no new SIM mechanism handouts** until CCI v0 + gate-recovery plan | H18–H20 | continue mechanisms | — | — | (extends 10-19 “small parallel slice”) |
| SD-008 | 12-03 | Sprawl → classify capabilities; park VSE/stock/control-works; identify content_planner | §D.3 | status quo | 5.88 | — | — |
| SD-009 | 12-03 | Materials blocked → UNEP-IRP GMFD first, MRIO deferred, no EXIOBASE ≥3.9 without licence | F-4 | EXIOBASE now | 5.73 | — | — |
| SD-010 | 12-03 | Handout numbering continues at **H40** (H01–H33 exist; 35 `handout_log` nodes) | sim_twn README, usage.md | restart at H01 | — | — | — |
| SD-011 | 12-03 | Strategist brief generator after H40/H43 | S6 | before | 6.99 | — | — |
| SD-012 | 12-03 | Build outreach/data handling to DPDP 2027 standard now | F-5 | wait | — | — | — |

---

## J. Next strategic actions (ordered)

1. **You:** review and approve/modify H40–H44 (`master_handout.md` §5); answer D1–D4 and D7.
2. **Coding agent:** execute H40 → H41 → H42 → H43 (H44 can run in parallel if the host allows); append completion reports.
3. **You (in parallel, human-led):** choose ICP + 3 SKUs (D5); line up counsel for the outreach policy (D2); do the three pending job-pack submissions.
4. **Return combined completion reports** → I produce Batch 2 (H45–H49), re-score, update the decision ledger, and retire/supersede entries explicitly.
5. **Standing rule:** no new research-engine mechanism or new module until the first paid pilot is recorded or the human explicitly overrides.
