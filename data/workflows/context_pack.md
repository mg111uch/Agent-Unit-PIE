# Context Pack Workflow

Contract graph: `data/workflows/context_pack.json`.

Purpose: an agent drafts a deterministic **Council Context Pack**; a human
reviews it and explicitly approves publishing. State persists in
`data/kernel.db` (`workflow_states`, key `context_pack:<pack_id>`), so a later
session can resume.

## States

| State | Meaning | Success tokens | Next |
|---|---|---|---|
| `start` | Preset + question bound | `entered` | `resolve` |
| `resolve` | Allowlisted manifest resolved | `manifest_ready` | `compose` |
| `compose` | Markdown built, draft written and hashed | `pack_built` | `human_approval` |
| `human_approval` | Human reviews preview/warnings | `approved`, `rejected` | `publish`, `done` |
| `publish` | Approved draft copied to `published/` | `published` | `done` |
| `done` | Terminal | `done` | — |

## Paths

- Draft: `pie_development_intelligence/agent_packets/context/drafts/<pack_id>.md`
- Published: `pie_development_intelligence/agent_packets/context/published/<pack_id>.md`
- The draft SHA-256 is recorded at `compose`; `publish` refuses a changed draft.

## CLI

```bash
# Agent-safe: build a draft and stop at the human gate
conda run -n myenv python scripts/dev/context_pack_sm.py draft \
  --preset batch10 --question "Plan the next handout batch"

# Inspect
conda run -n myenv python scripts/dev/context_pack_sm.py status --pack-id PIE-CTX-B10-XXXXXXXXXX
conda run -n myenv python scripts/dev/context_pack_sm.py list

# Human-only: approve and publish
conda run -n myenv python scripts/dev/context_pack_sm.py publish \
  --pack-id PIE-CTX-B10-XXXXXXXXXX --approved-by "human-owner" --confirm-publish

# Human-only: reject and close the run
conda run -n myenv python scripts/dev/context_pack_sm.py reject \
  --pack-id PIE-CTX-B10-XXXXXXXXXX --reason "superseded"
```

`draft` is write-safe: it only writes under `agent_packets/context/drafts/`.
`publish` requires both `--approved-by` and `--confirm-publish`; agents must
not run it without explicit human instruction. The Operator Console Context
view exposes the same gate through an explicit confirmation dialog.

## Operator Console

`/operator/#context` → build a preset → review warning/source list → **Approve
& publish**. The endpoint is `POST /api/operator/context-pack/publish` and
requires the normal operator auth, `approved_by`, `confirm: true` and the
reviewed `pack_id` (a changed corpus returns 409 — rebuild and review again).

## Validation

```bash
conda run -n myenv python scripts/dev/context_pack_sm.py validate
```
