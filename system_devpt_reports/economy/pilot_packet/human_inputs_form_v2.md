<!-- generated-status: 2026-12-17 inputs-sha256:7794f47bba8c81d3 -->
# Human-input form v2

Copy `data/economy/human_inputs.template.json` to `data/economy/human_inputs.json` and fill each field. Examples below are labelled EXAMPLE and are never prefilled values. If you can't answer a field yet, write `NEEDS-INPUT: <what you need>` — readiness stays UNKNOWN for that field and nothing flips until a real value validates.

## Sender identity (`sender_identity`)
- Asked: The legal or operating name shown to prospects in every message.
- Format: text
- Readiness effect: sender_identity readiness (with postal_address_line)
- EXAMPLE (replace with yours): Acme Exports Pvt Ltd

## Postal address line (`postal_address_line`)
- Asked: Postal address line used in outreach signatures.
- Format: text
- Readiness effect: sender_identity readiness (with sender_identity)
- EXAMPLE (replace): 12 Industrial Estate Road, Kanpur 208022

## Delivery executors (`delivery_executors`)
- Asked: Named people who deliver pilots (a list of names).
- Format: executors
- Readiness effect: delivery_capacity readiness (with capacity_hours)
- EXAMPLE (replace): ["Your Name", "Second Person"]

## Delivery capacity (`capacity_hours`)
- Asked: Capacity for pilot work, e.g. a number of hours or a weekly pattern.
- Format: capacity
- Readiness effect: delivery_capacity readiness (with delivery_executors)
- EXAMPLE (replace): 10h/week for pilot work

## QC promise (`qc_promise`)
- Asked: One sentence promising how deliverables are quality-checked.
- Format: text
- Readiness effect: qc_thresholds readiness
- EXAMPLE (replace): every row checked twice, 48h turnaround target

## Refund / dispute sentence (`refund_dispute_sentence`)
- Asked: One sentence stating the refund/dispute rule you offer.
- Format: text
- Readiness effect: refund_policy readiness
- EXAMPLE (replace): 50% refund if accuracy falls below the agreed bar

## Payment path (`payment_path`)
- Asked: How a pilot gets paid (recorded for completeness; flips nothing).
- Format: text
- Readiness effect: recorded only
- EXAMPLE (replace): UPI invoice from the business account

## Hosting choice (`hosting_choice`)
- Asked: manual (human-sent, no hosting) or platform, e.g. 'manual'.
- Format: text
- Readiness effect: hosting readiness (via hosting_mode)
- EXAMPLE (replace): manual

## Counsel contact (`counsel_contact`)
- Asked: Counsel/CA booked for the D2 review (recorded; sign-off flips only via decisions.json).
- Format: text
- Readiness effect: recorded only
- EXAMPLE (replace): counsel name + booking reference

## Accepted-risk review (`accepted_risks_reviewed`)
- Asked: Set true ONLY after a human has reviewed the accepted-risks list.
- Format: bool
- Readiness effect: accepted_risks readiness
- EXAMPLE (replace): true
