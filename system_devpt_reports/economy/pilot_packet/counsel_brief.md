<!-- generated-status: 2026-12-17 inputs-sha256:7794f47bba8c81d3 -->
# Counsel brief — pilot outreach (questions for review)

> Status: DRAFT for counsel review. This brief poses questions; it draws **no legal conclusions**. Nothing has been sent; the system stays in sink/manual mode until counsel answers (decision D2: `DECIDED-SINK-ONLY`).

## 1. What the system does with contact data

- Prospect research uses public business sources only (no scraping, no purchased lists). Source types recorded per prospect: manual, signal, udyam, gem, ondc, press, directory, marketplace.
- Drafts are built only from recorded evidence about that business; a human approval gate fires when price ≥ ₹10,000 or evidence confidence is low.
- Frequency caps: at most 1 message(s) per prospect per rolling 7 days in the draft layer; the preflight policy additionally records: daily=5 domain=2 prospect_days=7.
- Warm-contact pilots are recorded in a manual ledger (provenance: referral, inbound, existing_relationship; channels: email, phone, in_person, whatsapp, other). Human-only events (acceptance, payment) can only be recorded by a named human: accepted, payment_received.
- Every message in draft form carries an opt-out instruction; opt-out responses are classified first and suppress further contact.
- Nothing is sent by the software in its current mode: sending, if any, is done by a named human from an approved mailbox.

## 2. Retention and deletion today

- Warm leads can be erased: identifying fields are scrubbed and the lead marked erased; pseudonymous funnel events are kept so counts stay auditable.
- No fixed retention period is currently set for prospects, drafts or events — see question C1.
- Since H86 the mechanics exist without any period being decided: a generated data map of every store holding contact data, retention configured per data class with explicit PLACEHOLDER-FOR-COUNSEL periods (data/privacy_retention.json), a dry-run expiry report, and data-subject tooling (locate / export / erase) that redacts identifying fields, keeps hash-chained audit records verifiable, preserves suppression hashes so opt-out survives erasure, and takes a prior-state copy plus audit entry before any approved execution. Kernel-graph nodes, orchestrator job history, backups and the external FireFlow database cannot be erased by this tooling; the compliant alternatives (redaction records, aging-out, regeneration, manual external procedure) are listed in the data map.

## 3. Preflight state (scratch record)

- Passed: caps, suppression, warmup
- Failing: dkim, dmarc, reply_mailbox, sender_domain, signature_identity, spf, unsubscribe (no sender configuration exists yet; sender set-up is a human task).

## 4. Open legal questions (12)

### A. Applicability
1. Does the DPDP Act apply to business-contact data processed for B2B outreach, and which obligations (notice, consent, purpose limitation) attach to cold email to named individuals at companies?
2. What is the relevance of the consent-manager rule (noted in project docs as in force since 13 Nov 2026, with core duties from 13 May 2027 — public-source dates, to be confirmed) to a first manual pilot?
3. Does the distinction between personal data and business-contact data change any answer for sole proprietors or named role-holders (e.g. a named exports manager)?

### B. Sender identification
1. What sender identity and postal-address disclosure must outbound pilot mail carry?
2. Is a dedicated sending domain with SPF/DKIM/DMARC sufficient identification, or must a named individual sign?
3. What unsubscribe mechanism is required (link, mailbox, or both), and how quickly must opt-outs take effect?

### C. Records, retention, rights
1. What retention period should apply to prospect evidence, drafts, and pilot-ledger events? Today: leads can be erased (PII scrubbed, pseudonymous events kept); no fixed period is set.
2. How should access/erasure requests from contacted businesses be handled, and within what timeframe?
3. Which records must be kept to evidence opt-out and consent handling (suppression list, provenance per contact)?

### D. Commercial terms
1. How should pilot invoicing and tax treatment (GST on services) be handled for a first paid pilot?
2. What refund/dispute wording is acceptable for a fixed-scope pilot with an accuracy SLA?
3. Confirm: no escrow, no card data, payment only against a manual invoice — any change required?

## 5. What we need from counsel

- A go / no-go per channel (email, phone, in-person) for a small manual pilot.
- Required wording changes (sender identification, unsubscribe, signature).
- A retention period and request-handling timeframe to adopt.
- Confirmation of the DPDP dates noted here (consent-manager rule in force since 13 Nov 2026; core duties from 13 May 2027 — as stated in public sources, to be confirmed).

_Draft documentation only — nothing has been sent or contacted._
