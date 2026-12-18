# H81 — D2 Readiness Packet (counsel brief, sender set-up checklist, human-input form, warm-contact sheet)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 9 · 2nd (after H80) |
| **Class** | Revenue unblock — documents and forms generated from the existing policy/preflight (no new revenue machinery) · **Effort:** S–M |
| **Touches** | generated documents under the economy/pilot-kit area, `human_inputs` template UX, warm-lead intake sheet, readiness walk-through, scratch preflight re-run command, State Brief lines. **No sending, no live mode, no legal conclusions** |
| **Strategist refs** | SD-056 · D2 · H70 readiness · H42 policy · H75 pilot kit |
| **Needs from human** | review the generated packet; the *answers* themselves are yours |

## 1. Why now (evidence-labelled)
- Readiness: **6 MET / 2 NOT MET (off-machine, legal sign-off) / 6 UNKNOWN** (preflight + sender identity, delivery capacity, QC thresholds, refund policy, accepted risks) — `HIST`.
- Scratch preflight **failed 7 checks**: sender domain, SPF, DKIM, DMARC, unsubscribe path, reply mailbox, signature (postal identity) — i.e., **no sender configuration exists** — `HIST`.
- `outreach_policy.md/.json` list open legal questions for counsel; DPDP: consent-manager rule since 13 Nov 2026, core duties from **13 May 2027** — `DOC`/`EXT`.
- Offer packs and an 8-document pilot kit exist; funnel is 0 sent / ₹0; the remaining blockers are human inputs and counsel, not software — `HIST`.
- These items have stayed open for ~9 batches; the friction is likely *effort and unclear steps*, not disagreement — `INF`.

## 2. Recon questions
1. The exact preflight items, their pass conditions, and the command to re-run on scratch.
2. `outreach_policy.json` contents: channels, allowed provenance, retention, opt-out, DSAR, open legal questions (grouped).
3. `human_inputs.template.json` fields, validation, and how readiness flips each.
4. Warm-lead intake fields (H52) and how a spreadsheet/CSV could be imported safely (validation, provenance enum, consent note).
5. Which parts of the pilot kit mention D2 and what they currently say.
6. Where generated docs live and how freshness stamps are produced (H78) so the packet cannot go stale.

## 3. Scope
**In:** four generated documents/forms plus a walk-through (below), a one-command scratch preflight re-run, State Brief lines showing “steps remaining”.
**Out:** configuring DNS/mailboxes (human), sending, importing real contacts without your action, any legal conclusion, enabling live modes.

## 4. Design requirements
1. **Counsel brief (≤ 3 pages, generated from the policy files):** what the system does with personal/business-contact data; data flows; provenance types; retention and deletion; opt-out and complaint handling; caps; channels in scope/out; what is *not* done (no scraping, no purchased lists); **numbered open legal questions grouped by topic** (applicability of DPDP to business contacts, notice/consent for B2B cold email, sender identification, record-keeping, invoicing/tax treatment of the pilot, escrow off). End with “what we need from counsel” (go/no-go per channel; required wording changes). Include the DPDP dates as *stated by public sources, to be confirmed by counsel*. No conclusions.
2. **Sender set-up checklist (plain language):** one row per failed preflight item — what it is, why it matters, the typical steps (domain choice, mailbox, SPF/DKIM/DMARC records, unsubscribe path, reply mailbox, signature with postal address), how to verify (the preflight re-run), and who does it; provider-agnostic; includes a “minimum viable sender” path for a first small pilot.
3. **Human-input form v2:** plain-language prompts for sender identity, postal address line, delivery capacity/hours, QC promise, refund/dispute sentence, payment path, accepted-risk review, counsel contact; each field shows a clearly-labelled *example* (never prefilled), accepts “I can't answer this yet” (→ NEEDS-INPUT with reason), validates format, and updates readiness only when valid.
4. **Warm-contact intake sheet:** CSV/form matching H52 fields (role/business, how known, introducer, relationship strength, permission-to-contact note, provenance `referral/inbound/existing_relationship`, channel type); import is a **dry-run by default**, rejects rows without provenance/permission note, never contacts anyone.
5. **Readiness walk-through:** ordered list from today's 6/2/6 to all MET, with time estimates and dependencies (e.g., counsel before `live`, D1 before off-machine MET); generated from the live readiness state so it shrinks as steps complete.
6. **Preflight re-run:** one command that runs the scratch preflight and prints which of the 7 items now pass; live remains unknown until you run it.
7. **Freshness:** all documents carry generation stamps and are regenerated when policy/preflight/readiness inputs change (H78 mechanism).

## 5. Deliverables
Counsel brief · sender checklist · human-input form v2 · warm-contact sheet + dry-run importer · walk-through · preflight re-run command · State Brief lines · tests (scratch) · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 81-1 | Counsel brief generated from policy files; ≤ 3 pages; open questions numbered and grouped; contains no legal conclusions (review check) |
| 81-2 | Sender checklist covers all 7 preflight items with verify step and owner |
| 81-3 | Human-input form: examples labelled, never prefilled, “can't answer yet” supported; readiness flips only on valid input (tests both ways) |
| 81-4 | Warm-contact sheet + dry-run importer reject rows missing provenance/permission note; nothing contacted (tests) |
| 81-5 | Walk-through reflects live readiness and shrinks when a field is filled (test) |
| 81-6 | Preflight re-run command works on scratch; live DB checksum unchanged |
| 81-7 | Documents carry generation stamps and regenerate on input change (test) |
| 81-8 | `OUTREACH_MODE`/`MONEY_MODE` defaults unchanged; no tool can send; tests scratch-only (H65 guard) |
| 81-9 | State Brief shows steps remaining and which are human-only |
| 81-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Documents are drafts for your and counsel's review; they must not imply the system has sent or will send anything. Examples are labelled as examples. No real addresses or names beyond what you provide yourself.

## 8. Risks & rollback
Over-simplified legal framing → questions only, “to be confirmed by counsel”. Form fatigue → minimal fields, “can't answer yet” path. Rollback: generated files removable.

## 9. Docs to update
Pilot kit, `first_pilot_runbook.md`, `outreach_policy` cross-links, readiness docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H81 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 81-1…81-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Counsel brief (page count + question list) · Checklist table (preflight item → step → owner)
Form v2 field list · Walk-through output (pasted) · Scratch preflight output · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated
```

### H81 — PASS — 2026-12-14

Criteria 81-1…81-10: 81-1 MET (counsel brief generated from code-constant policy facts + scratch preflight record; 630 words, within 3pp; 12 open questions grouped A–D numbered; no legal conclusions — banned-phrase scan in test; DPDP dates (consent-manager since 13 Nov 2026, core duties from 13 May 2027) stated as public-source/to-be-confirmed) · 81-2 MET (sender checklist: all 7 failed items with why/typical steps/verify-by-rerun/owner=human + minimum-viable-sender path) · 81-3 MET (form v2: labelled EXAMPLEs, shipped template verified empty-valued in test, NEEDS-INPUT sentinel supported and excluded from cleaned; readiness flips only via the cleaned filled file — both-ways test through the real _human_inputs mapping: valid flips sender/capacity/qc/refund, sentinel leaves qc UNKNOWN) · 81-4 MET (warm-contact CSV + importer: dry-run default rejects missing provenance and missing permission_note (2 rejected/1 valid in test, no DB written); non-dry records via pilot_ledger.record_lead only; nothing contacted) · 81-5 MET (walk-through generated from live readiness.compute(): 8 open steps listed with triage needs + estimates; shrinks when sender fields filled — tested) · 81-6 MET (scratch_preflight.py rerun executed in test: rc=0, live_unchanged=true, 7 fail/3 pass printed; live item stays UNKNOWN by design) · 81-7 MET (all 5 packet docs carry generated-status stamp with inputs-sha256; same inputs produce identical bytes, changed policy fact changes the hash, tested) · 81-8 MET (no OUTREACH/MONEY mode writes in packet module — source-scanned in test; docs state nothing sent; tests scratch-only) · 81-9 MET (Brief readiness summary: steps_remaining=8, human_only_steps=[sender_identity, delivery_capacity, qc_thresholds, refund_policy, accepted_risks]) · 81-10 MET (delta + full PASS 2026-12-14, full 729 passed/3 skipped after derived_regen fixed the stale as-built; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q6): Q1 scratch_preflight.py runs FireFlow outreach_preflight.js on a temp DB copy, verifies live logical hash unchanged, writes generated_reports/scratch_preflight.json and prints per-check status — the 7 fails are sender_domain/spf/dkim/dmarc (all blocked on sender_domain), unsubscribe, reply_mailbox, signature_identity; passes suppression/caps(daily=5 domain=2 prospect_days=7)/warmup(1,2,4,8,16). Q2 no outreach_policy file exists in-repo: policy facts live in code (outreach.CHANNELS email/phone/in_person/note, MAX_PER_7D=1, approval gate 10000/<0.4; pilot_ledger channels/provenance/erase_lead scrub; prospects.ALLOWED_SOURCES x8; classify_response opt-out-first) — brief generated from those constants, retention period and DSAR handling honestly absent, recorded as counsel questions C1–C3. Q3 template keys + _HUMAN_INPUT_MAP mapping known from H75; validation added in readiness_packet.validate_human_inputs (types, executors list, capacity bool-exclusion, unknown-key errors). Q4 H52 record_lead enums mirrored by importer (provenance referral/inbound/existing_relationship required, permission_note required by packet policy). Q5 pilot kit D2/D10/opt-out lines already in every offers sheet (H75) — packet cross-links rather than duplicates. Q6 packet home = system_devpt_reports/economy/pilot_packet/ via readiness_packet.generate() with H78-style stamps.

Counsel brief: 630 words; questions A1–A3 applicability, B1–B3 sender ID, C1–C3 records/retention/rights, D1–D3 commercial (invoicing/tax, refund wording, escrow-off confirmation). Checklist table: 7 FAIL rows + 3 pass rows, owner human on fails, verify = preflight rerun command. Form v2 field list = 10 template fields with prompts/examples/flip notes. Walk-through output: 8 steps (5 human-only, preflight probe, legal_signoff NOT_MET, off_machine_backup NOT_MET-D1). Scratch preflight output: rc=0 live_unchanged=true (record regenerated during test).

Tests: new test_h81_packet (9 tests) incl. real scratch-preflight execution; affected h48/h70/h75 suites green; delta+full PASS. Deviations: (1) no outreach_policy file exists to generate from (handout premise) — brief sourced from code constants + decisions.json D2 instead, recorded here; (2) first delta failed only on stale as-built (new module) → derived_regen → pass, full suite sole failure was the same as-built test. Conflicts with PROJECT_RULES.md: none. Open items: human answers (HA26 human_inputs via form v2, counsel session D2, sender DNS/mailbox setup, warm-contact list); D1 unchanged. Docs updated: pilot_packet/ (5 generated), first_pilot_runbook packet section, economy README packet note, Brief regen, PLAN_STATE.
