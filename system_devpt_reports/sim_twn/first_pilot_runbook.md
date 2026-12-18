# First Pilot Runbook (H48)

Two ways to run pilot #1. Pick **one** per customer; both end in a single ledger
transaction and a kernel `payment_settled` event. Nothing here enables a timer
or a live mode.

Pre-flight for either variant: `python scripts/dev/state_brief.py` and read the
G1 readiness section. Do not start while `pilot_ready` is false unless the human
owner explicitly accepts each open item in writing.

## A. Platform variant (portal magic link)

| # | Who | Action | Record |
|---|---|---|---|
| 1 | agent | rank + draft, queue `outreach.send.first` | approval item id |
| 2 | **human approver** | approve the draft (agent keys are refused) | approver name + UTC time |
| 3 | human operator | send from the approved mailbox (`sink` only in rehearsal) | message id |
| 4 | human operator | record the reply as `interested` | reply timestamp |
| 5 | agent | create proposal + magic link | `proposal_id`, token never logged |
| 6 | customer | accept over HTTPS | `invoice_id` |
| 7 | human operator | assign named executors; keep margin ≥ 10% | capacity plan + margin |
| 8 | agent + human QC | deliver; run blind twins + gold + spot-check | QC report + SLA verdict |
| 9 | customer | download deliverable | download time |
| 10 | **human operator** | record bank/UPI payment against the invoice | payment reference |
| 11 | system | one ledger tx `portal:<proposal_id>` | tx id |
| 12 | poller | outbox → kernel event + `capital_flow` | event + signal id |

Rules: no escrow, no card data, no provider credentials. A refund is exercised
once per pilot batch when QC accuracy is below SLA (50% for 75–90%, 100% below
75%). Revoke the link if the customer withdraws.

## B. Manual-delivery variant (warm introduction, no portal)

Use when the pilot is human-led (SD-018).

| # | Who | Action | Record |
|---|---|---|---|
| 1 | human operator | warm intro; verbal/email scope agreed | email thread id |
| 2 | human operator | record the acceptance attestation (who, when, price) | attestation note |
| 3 | human operator | attach the deliverable manually to the agreed channel | file name + channel |
| 4 | agent + human QC | same QC gate as variant A | QC report + SLA verdict |
| 5 | **human operator** | issue a manual invoice (no portal, no escrow) | invoice number |
| 6 | **human operator** | record payment received | bank/UPI reference |
| 7 | system | one ledger tx; outbox → kernel event | tx id + event id |

No magic link is created; `proposals.status` is recorded as `accepted` from the
attestation.

**Which path is verified?** The **manual** variant plus the in-process
platform chain pass the H48 rehearsal. The cross-process links (FireFlow
outbox → PIE poller → kernel; scoped agent auth; money kill switch; restart
persistence) pass the H54 loopback run (26/26, ~2.2 s:
`python scripts/ops/rehearsal_boundary.py --root /tmp/pie_scratch_h54`).
Real provider webhooks and public network delivery remain unproven by design —
do not mark them ready. Everything else (capacity, QC, margin, single ledger tx, kernel
event) is identical, so the funnel and margin stay comparable.

### Recording the manual path (H52)

The recorder is the system of record even when you email from your own mailbox.
Every event is idempotent by `--key`; illegal order and agent-recorded money
are rejected. Record-only: nothing is sent or paid by these commands.

```bash
# 1. warm lead (provenance is required; erase later with lead-erase)
python -m modules.economy.pilot_cli lead-add --company "Acme" \
  --how-known "met at a supplier meetup" --provenance referral --role "ops lead"
# 2. evidence-only draft (how-known line + opt-out; no invented facts)
python -m modules.economy.pilot_cli draft --lead lead_x --offer "stock-count pilot"
# 3. after you send it yourself
python -m modules.economy.pilot_cli event --lead lead_x --type human_sent \
  --key lead_x:send1 --channel email --draft draft_x
# 4. replies, meetings, proposal, acceptance, delivery, invoice, payment
python -m modules.economy.pilot_cli event --lead lead_x --type payment_received \
  --key lead_x:pay1 --amount-paise 150000 --reason "UPI ref 123"
# 5. funnel with system/manual split + time_to_first_revenue
python -m modules.economy.pilot_cli funnel
# 6. post-pilot lesson (n = 1, HYPOTHESIS)
python -m modules.economy.pilot_cli learn --lead lead_x --offered "stock count" \
  --outcome won --lesson "warm intro worked" --repeat
```

The approvals page carries the same record-only form. Opt-out wins: after
`opt_out` no further contact events or drafts are accepted for that lead.

## What must be recorded (both variants)

- customer + exact scope, price, currency, invoice number, payment reference
- approver identity and time of every human gate
- QC report: duplicates, gold accuracy, spot-check sample, SLA verdict/refund
- executors (named) and the margin check result
- ledger tx id, outbox event id, kernel event/signal id
- one learning note: what the customer actually valued, what took longest

## Safety

- `OUTREACH_MODE=sink` and `MONEY_MODE=test` until D2/D3 are signed.
- Kill switch: `PIE_KILL_SWITCH=1` refuses send; `OUTREACH_MODE=disabled`
  refuses send; `MONEY_MODE=disabled` refuses money steps.
- Never use a real address or payment path in rehearsal; the harness refuses
  any non-scratch root.
- Agent keys cannot approve, send, record payment or revoke.
- If a link in the chain is broken, stop and report the exact step — do not
  mock it away.

## Before the pilot (H70, 2026-12-13)

1. Fill `data/economy/human_inputs.json` (copy
   `data/economy/human_inputs.template.json`): sender identity + postal
   line, named executors + capacity hours, QC promise, refund/dispute
   sentence, payment path, hosting choice, counsel contact, and set
   `accepted_risks_reviewed` only after actually reviewing the list.
   Readiness items flip only on well-formed values; the template itself
   flips nothing.
2. Check the State Brief `readiness` section: every open item states
   `needs` (exact probe or human input). `scratch_preflight` there is a
   scratch-copy result — the live preflight item flips only on a live
   `/api/outreach/preflight` run.
3. D2 legal sign-off remains the gate for any live outreach (sink-only
   until counsel sign-off is recorded in `decisions.json`).

## D2 readiness packet (2026-12-14)

Generated documents live in `system_devpt_reports/economy/pilot_packet/`
(counsel brief, sender setup checklist, human-input form v2, warm-contact
sheet, readiness walk-through), produced by
`modules.economy.readiness_packet.generate()` from live policy/readiness/
preflight state — regenerate after any of those inputs change; stamps carry
the inputs hash. Sequence: work the sender checklist → re-run
`conda run -n myenv python scripts/dev/scratch_preflight.py` → fill
`human_inputs.json` via the form (validate with
`readiness_packet.validate_human_inputs`) → counsel session (D2). Warm
contacts: import dry-run first via `readiness_packet.import_warm_csv`.

## Offer kit before the pilot (2026-12-14)

`modules.economy.offers` generates the human-facing kit from one source:
`pilot_kit_documents()` (offer sheet per SKU, sender/delivery checklists,
manual-invoice template, post-pilot learning form, pricing experiments),
`offer_pack(sku)` (outcome/scope/deadline/quote basis/QC/refund, all
`PROPOSED`), and `assemble_sku` for evidence-checked deliverables. Review
wording and price ranges before any use; QC/refund/capacity promises bind
only once `human_inputs.json` is filled (readiness flips only from there).
The kit states the pending-counsel (D2) note and manual-delivery (D10)
path, includes the opt-out line, and must never claim anything was sent.

## After the pilot

1. Re-run `python -m modules.economy.pilot_rehearsal --root <scratch> --publish`
   only if the pilot path changed.
2. Update `generated_reports/state_brief.md` and the funnel.
3. Capture the learning in the kernel; close the accepted-risk rows that changed.
