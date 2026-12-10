# Batch 1 Review & Decision-Ledger Update

> **Date:** 2026-12-06 · **Input:** `H40_H44_batch1_completion_report.md` (condensed; the verbatim per-handout §10 blocks were **not** supplied) · **Evidence boundary:** the report only. Everything below is `HIST` (agent-reported) unless I mark it `INF` (my inference) or `DER` (my arithmetic from reported numbers).

## 1. Verdict

**Continue, with correction.** Batch 1 delivered what code alone could deliver, honestly: five PARTIALs, zero FAILs, no live outreach, no real money, nothing deployed. The agent reported unfavourable facts as prominently as favourable ones, deferred rather than faked (H43 rehearsal, H41 Next patch, H40 off-machine), and found a real root cause. **But Batch 1 also revealed that the binding constraint is no longer code**: FireFlow is not deployed, the host cannot run the project's own test runner, `send` was never a real transport, the pipeline holds 20 prospects / 0 approvals / 0 sends, and a **public git remote tracks database blobs** (DUR-02). Batch 2 therefore prioritises *exposure containment, measured baseline, deployment readiness, executable pilot-readiness*, and *index coverage* — and I list human actions that no handout can substitute for (§8).

## 2. Verification against acceptance criteria

Strict reading: only **MET** counts; partial/deferred/unverifiable ≠ met.

| H | Reported | My strict read | Notes / evidence quality |
|---|---|---|---|
| H40 | 8/10 (A4 partial, A5 unsatisfied) | **8/10 consistent** | Root cause *confirmed with evidence* (live-WAL copy in `smoke_kernel.py`) — matched the handout's own stop-condition hypothesis. Drill omits kernel doctor + ledger audit (A4). `OFF_MACHINE: UNSATISFIED` is loud, as required (A5 explicitly allowed this). Not re-measured: kernel registry/doctor, CI |
| H41 | 7/10 (B6 partial; B7, B9 unverifiable) | **7/10 consistent** | **Risk:** legacy suites (drift 8, gateway 12, ledger 18, settlement 23, sensors 26) were **not re-run** after role migration, `updated_at` triggers on 63/67 tables and rate limiting. New bun tests 28/28 ≠ regression evidence. B6: portal rules “not applicable — no FF portal endpoints” → **my handout mislocated the portal** (it is PIE-side); its public-surface hardening is therefore **unverified** (see §4.3) |
| H42 | 10/10 within sink scope | **Accept** | Scope reduction was pre-authorised (“stop at sink without D2”). `send` = DB state flip confirmed. Preflight sample and audit-binding sample not supplied — request verbatim |
| H43 | “7/10” | **Reported 7 ≠ detail**: D3, D5, D9 partial + D6, D7, D8 deferred = 6 incomplete ⇒ **≤ 4/10 strictly met** | Runner/digest solid for a dry run (idempotent replay 1 ms, no duplicates). **Pilot rehearsal — the executable definition of “ready for a pilot” — does not exist yet.** Digest sample “in full” (required) not supplied |
| H44 | 9/10 (E9 CI not run) | **9/10 consistent** | Coverage **33.3 % (3/9 pillars)**, below my E1 target of ≥4 pillars → honest-reporting branch used correctly. `--check OK` regeneration byte-identical |

**Batch 1 exit gates (master §4):** X1 backup+drill ✅ / off-machine ⚠ explicit · X2 secure start/roles/logs ✅, Next patch ❌ pending · X3 sink loop ✅, live blocked ✅ · **X4 rehearsal ❌ (not run)** · X5 CCI baseline ✅ (33 % coverage).

**Reporting defects to fix in the template (process, not blame):** criteria counted inconsistently (H43); verbatim artifacts missing; “not re-measured” on kernel/CI/freeze left cross-batch facts unknown. → Template v2 (master §6) uses MET/PARTIAL/NOT MET per criterion, requires pasted artifacts, and Batch 2's H46 generates the measured facts automatically.

## 3. Calibration of my own Batch 1 predictions

| Prediction | Outcome | Lesson |
|---|---|---|
| Corruption likely from live-file copy / multi-writer (H40 stop condition) | **Confirmed** (live-WAL copy; backup tooling innocent) | External SQLite guidance was apt; keep citing primary docs |
| `send` may be only a state change (REV-06 open) | **Confirmed** | Verify “shipped” claims in the docs by asking, not assuming |
| Public portal lives in FireFlow (H41 B6) | **Wrong** — portal is PIE-side | My docs-only view mis-attributed ownership; handouts now begin with ownership recon |
| H44 would cover ≥ 4 pillars from existing vault | **Missed** (3) | Existing data covers economic/human/energy-type pillars only; need new fetches (H49) |
| FireFlow could be exercised end-to-end on host | **Wrong** (no Node/npm; undeployed) | Environment recon must precede any “rehearsal” handout (H47 now first) |

## 4. New facts and their implications

1. **DUR-02 (public remote tracks DB blobs) — `HIST`, severity S1.** Unknown: remote visibility, which blobs (kernel/economy DBs may hold prospect company data, job-search/resume-derived data, project history), whether secrets ever entered history. *Implication:* treat anything ever pushed as already exposed; **making the remote private is a one-minute human action that should precede all agent work** (HA1). History rewrite is high-blast-radius because **lineage identifiers depend on git SHAs** (`sim@commit`, `ch@contenthash`, handout/commit references, frozen manifests) `INF` → H45 analyses options before anything destructive.
2. **Nothing is deployed; host has bun but no Node/npm** `HIST`. Project's real runner is jest (D7 resolved) but is unrunnable here. *Implication:* legacy-suite regression unverified (§2) and the Next 15.3.3→15.3.6 patch (App Router confirmed — in the affected range per CVE-2025-66478 guidance) cannot be applied → **H47**.
3. **`send` was a state flip; suppression was draft-time only** `HIST` → every historical “contacted” status (if any) was not real contact. Funnel reality: **20 prospects, 20 researched, 0 approvals, 0 runs, ₹0** `HIST`. *Implication:* revenue progress now depends on *human approvals + decisions D2/D3/D5 + a deployment/hosting decision*, not more code.
4. **Index reality check `DER` (arithmetic only; baseline 1990→2023, 3 of 9 pillars, equal weights):** IND composite 2.446 ⇒ **2.75 %/yr**; WLD 1.692 ⇒ **1.61 %/yr**. Weight sensitivity is wide (p05/p50/p95 = 1.671/2.462/3.721 — presumably IND), so even this partial composite is not robust.

| Horizon | CAGR for 100× | CAGR for **1000×** | 1000× ÷ observed IND pace |
|---|---|---|---|
| 25 y | 20.2 % | 31.8 % | 11.6× |
| 50 y | 9.7 % | **14.8 %** | 5.4× |
| 100 y | 4.7 % | 7.2 % | 2.6× |
| 200 y | 2.3 % | 3.5 % | 1.3× |

At the *observed* IND composite pace, 100× takes ~170 years and 1000× ~255 years (WLD: ~289 / ~433). `DER`, not a forecast; sensitive to pillar coverage and baseline year. **Strategic consequence:** “1000×” as a 50-year composite target demands ~5× India's observed pace — the mission needs an explicit definition of *what* is 1000× and *over what horizon* (**D9**) before it steers any engineering.
5. **Freeze-guard drift `HIST`:** two `digital_twins` changes dated 2026-12-03 (SIM-03) differ from the 2026-11-08 manifest; status **VERIFY**; CI **not run**. *Implication:* baseline of guards is unknown → H46.
6. **Silent-fallback register: 15 entries, 8 open** (SF-06/07/08/09/12/14/15 + embedding availability) `HIST`. Embedding availability remained listed as open.
7. **H44 delivered 6 of 9 pillars as `UNAVAILABLE` “for lack of inputs, not code”** — i.e., the next gain is *data ingestion* (WDI/OWID-type fetches the framework already supports) → H49.

## 5. Decision-ledger update

| ID | Status after review | Evidence / note |
|---|---|---|
| SD-001 | **Confirmed** | plumbing closed; focus moved to operations/durability |
| SD-002 (H40) | **Partially implemented; hypothesis confirmed** | A5/D1 open; new SD-013 (DUR-02) |
| SD-003 (H41) | **Partially implemented** | secrets were literal defaults (fixed); Next patch + legacy regression pending → SD-016 |
| SD-004 (H42) | **Implemented to sink scope; hypothesis confirmed** | `LIVE_MODE: BLOCKED (D2)` |
| SD-005 (H43) | **Partially implemented** | runner/digest ✅; rehearsal deferred → H48 |
| SD-006 (H44) | **Partially implemented** | coverage 33 %; raises D9; follow-up H49 |
| SD-007 (freeze new SIM mechanisms) | **Pending** (D8 unused; no mechanism work occurred) | keep |
| SD-008…SD-012 | unchanged / pending | SD-011 (strategist brief) now **H46** |
| **SD-013** | **NEW** — contain public-remote exposure before further pushes (H45) | DUR-02 |
| **SD-014** | **NEW** — completion-report template v2 (tri-state criteria, pasted artifacts) | §2 |
| **SD-015** | **NEW** — generate a deterministic Measured State Brief; stop relying on hand-assembled facts (H46) | §2, §4.5 |
| **SD-016** | **NEW** — insert a *Deployment-Readiness Gate* (toolchain parity, legacy regression, Next patch, PIE-portal hardening, scratch recipe) before any pilot rehearsal (H47) | §4.2 |
| **SD-017** | **NEW** — define the 1000× target (composite? horizon? pillar?) before it steers work (**D9**) | §4.4 |
| **SD-018** | **NEW (PRO)** — pilot #1 may be **warm-introduction, human-led** (email + CSV deliverable + manual invoice) while the platform matures; it needs neither the portal nor live outreach mode. Consult counsel on the outreach policy first (D2); no automation of contact | §4.3 |

## 6. Re-scored candidates (weights unchanged; `PRO`)

| Rank | Candidate | Score | Disposition |
|---|---|---|---|
| 1 | U3 Pilot rehearsal completion on scratch FireFlow | 7.41 | **H48** (after H47) |
| 2 | U4 Measured State Brief + baseline restoration | 7.23 | **H46** |
| 3 | U1 DUR-02 public-remote exposure containment | 6.81 | **H45 — runs first** (urgency/containment ≠ score rank) |
| 4 | U2 Deployment-readiness gate (incl. PIE-portal hardening, ex-U5 6.51) | 6.60 | **H47** |
| 5 | U6 CCI coverage expansion + guardrails + licences | 6.56 | **H49** (parallel) |
| 6 | U7 Offer productization | 6.38 | Batch 3 (needs D5 and a pilot path) |
| 7–12 | twin real feeds 5.91 · capability-graph alignment 5.88 · research gate recovery 5.68 · materials data 5.61 · governance→economy 5.18 | | Batch 3+ (gated by D6/D8/CCI) |

**Order of execution:** H45 → H46 → H47 → H48; **H49 parallel**. Order follows dependency and time-criticality, not raw score.

## 7. What would change this plan
A real customer reply → promote offer productization and the warm-pilot path. Evidence that remote blobs contain secrets/third-party personal data → escalate H45 to immediate destructive-option analysis (still human-approved). Inability to install Node → H47 shifts to declaring bun as the supported runner and re-baselining suites. Counsel advising against cold outreach before May 2027 → stay sink-only and lean on warm/inbound channels.

## 8. Human actions no handout can do (ordered)

| # | Action | Why |
|---|---|---|
| **HA1** | **Before H45:** confirm the git remote's visibility; if public, **make it private now**; list every remote/mirror | exposure continues until stopped; zero engineering needed |
| HA2 | Answer **D1** with a concrete off-machine option (the “repo-as-backup” premise failed) | A5 unsatisfied; corruption already happened once |
| HA3 | Decide **D9** (what “1000×” means and over what horizon) using the table in §4.4 | steers Level C work and CCI design |
| HA4 | Start **D2** (counsel/CA contact, domain) and **D3** (runner host, schedule, ₹ cap); accept or edit **D5** default ICP/SKUs | each blocks a revenue path |
| HA5 | **Exercise approvals**: review the 20 prospects / 3 drafts in sink mode (0 approvals so far) | first real data on message quality; costs minutes |
| HA6 | Supply **PROJECT_RULES.md**, **sim_twn/integration/CONTRACT.md**, and the verbatim §10 blocks of H41–H44 (security checklist, preflight sample, digest sample, pillar table) | I have not seen them; blocks verification |
| HA7 | Decide **D8** (freeze new research-engine mechanisms) | still pending |
| HA8 | Decide **D10**: hosting for the first real pilot (none yet / local+tunnel / small host) — needed before Batch 3 | FireFlow undeployed |
