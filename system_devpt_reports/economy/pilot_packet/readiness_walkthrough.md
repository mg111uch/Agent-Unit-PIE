<!-- generated-status: 2026-12-17 inputs-sha256:7794f47bba8c81d3 -->
# Readiness walk-through (generated from live readiness)

- [human-only] **sender_identity** (UNKNOWN): human_inputs.json: sender_identity AND postal_address_line (both non-empty) — est. ~30-60 min (domain/mailbox setup dominates)
- [human-only] **delivery_capacity** (UNKNOWN): human_inputs.json: delivery_executors (named people) AND capacity_hours — est. ~15 min
- [human-only] **qc_thresholds** (UNKNOWN): human_inputs.json: qc_promise (QC SLA sentence) — est. ~10 min
- [human-only] **refund_policy** (UNKNOWN): human_inputs.json: refund_dispute_sentence — est. ~10 min
- [human-only] **accepted_risks** (UNKNOWN): human_inputs.json: accepted_risks_reviewed=true after explicit human review — est. ~20 min review
- [probe] **outreach_preflight** (UNKNOWN): live FireFlow /api/outreach/preflight run; the H70 scratch preflight deliberately does NOT flip this item — est. ~10 min re-run after sender setup
- [decision] **legal_signoff** (NOT_MET): D2: counsel/CA sign-off recorded in decisions.json (sink-only outreach until then) — est. one counsel session (D2); blocks live
- [probe] **rehearsal_inprocess** (NOT_MET): run pilot rehearsal; result <=7d old (data/rehearsal/last_result.json) — est. agent-run probe
- [decision] **off_machine_backup** (NOT_MET): D1: provision the approved off-machine target (external disk + encrypted cloud); backup manifest must record off_machine=true — est. D1 provisioning (human)
