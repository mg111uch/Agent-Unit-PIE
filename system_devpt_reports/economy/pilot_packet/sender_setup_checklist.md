<!-- generated-status: 2026-12-17 inputs-sha256:7794f47bba8c81d3 -->
# Sender set-up checklist (plain language)

Verify any row by re-running the scratch preflight:
`conda run -n myenv python scripts/dev/scratch_preflight.py`
Live mail stays unconfigured until a human completes these rows; the scratch record never flips the live item.

| Preflight item | Status | Why it matters | Typical steps | Owner |
|---|---|---|---|---|
| dkim | FAIL | DKIM signs mail cryptographically so it cannot be altered in transit. | Enable DKIM signing in the mailbox provider and publish the DKIM TXT record. | human |
| dmarc | FAIL | DMARC ties SPF/DKIM alignment together and tells receivers what to do with failures. | Publish a DMARC record (start reporting-only, then enforce once mail flows). | human |
| reply_mailbox | FAIL | Replies and opt-outs must land somewhere monitored. | Create a monitored reply-to mailbox; check it before any pilot send. | human |
| sender_domain | FAIL | A sending domain you control; messages must not spoof another domain. | Choose a domain, create a mailbox on it, note it in human_inputs sender fields. | human |
| signature_identity | FAIL | Messages must identify who is sending, with a postal address. | Fill sender_identity + postal_address_line in human_inputs; use them in the signature block. | human |
| spf | FAIL | SPF record lets receivers verify mail is authorized for your domain. | Publish the provider's SPF TXT record for the sending domain. | human |
| unsubscribe | FAIL | Every message needs a working opt-out path. | Add an unsubscribe URL or monitored mailbox and reference it in each message. | human |
| caps | pass | See preflight evidence. | See preflight evidence. | human |
| suppression | pass | See preflight evidence. | See preflight evidence. | human |
| warmup | pass | See preflight evidence. | See preflight evidence. | human |

## Minimum viable sender (first small pilot)

1. One domain you control + one monitored mailbox on it.
2. SPF + DKIM published by the mailbox provider; DMARC record added.
3. Unsubscribe path + reply mailbox monitored daily during the pilot.
4. Signature shows the legal/operating name and postal address from human_inputs.
5. Re-run the scratch preflight; only then consider a tiny human-sent pilot.

_Nothing has been sent by this system; set-up is a human task._
