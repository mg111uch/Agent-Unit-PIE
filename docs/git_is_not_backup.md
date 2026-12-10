# Git is not a backup

**Status:** policy, H45 2026-12-06 · **Owner:** operator · **Related:** `DUR-02`, `D1`, `scripts/ops/backup.py`, `docs/durability_postmortem.md`

## Rule

Git tracks source and small reviewed artefacts. It is **not** a backup of live state.
A `git push` is not an off-machine copy, and a tracked `.db` file is a stale,
mid-transaction view — never restore one over a live store.

## What must be backed up off-machine

| Store / artefact | Path | Why |
|---|---|---|
| Kernel cognition + lineage | `data/kernel.db` (+ `-wal`/`-shm` via online API) | hypotheses, graph, simulation versions/runs |
| Economy pipeline | `data/economy.db` | prospects, approvals, inbox — third-party data |
| Planner | `data/planner.db` | operator planning |
| Agent sessions / audit | `data/logs/agent_sessions.db`, `agent_audit.db` | traceability, incident review |
| Embeddings | `data/chroma_db/` | expensive to rebuild |
| Country / city / market stores | `data/*.db` (gitignored) | model inputs |
| Vault manifest + fetch log | `data/vault/` | provenance |
| Config / secrets | `.env` (never committed) | restore needs a separate secret handoff |

## How

- Use the SQLite **online backup API** (`scripts/ops/backup.py`), never a file copy.
- Encrypt client-side before the copy leaves the machine.
- Record sha256, table-count sentinels and backup age; `doctor` / `healthcheck` must show
  `OFF_MACHINE: SATISFIED` only after a re-hash of the remote copy matches.
- Keep a restore drill on scratch paths; record duration and `quick_check`.
- Retention: daily for 14 days, weekly for 8 weeks, monthly for 12 months (adjust in
  `commit_guard`-style config, not hardcoded).

## Key custody

The encryption key/passphrase is stored **offline and separately** from the backup
(paper safe, hardware token, or password manager with a different trust boundary).
Never store the key in the repo, the same cloud account, or the same physical location
as the backup. Losing the key loses the backup; leaking it leaks every copy.

## Three D1 options

| Option | Pros | Cons |
|---|---|---|
| **1. Encrypted cloud object storage** (restic/rclone → S3/B2) | automated, off-site, verifiable, versioned | recurring cost; cloud trust (mitigated by client-side encryption) |
| **2. Encrypted external disk at a second location** | no recurring cost; simple custody | manual rotation; theft/loss; slower recovery |
| **3. Second machine over a private network** (WireGuard/SSH) | fast restore; no cloud; full control | second host to patch; network/key custody |

**Recommendation:** option 1 for the daily tier plus option 2 for the monthly cold tier.
Choose only after the human answers **D1**; wire the choice into `backup.py` then, not now.

## Anti-patterns

- Restoring a tracked `data/*.db` blob (stale, can be corrupt-by-construction).
- Deleting `-wal` / `-shm` sidecars of a live database.
- Treating a public Git remote as an off-machine backup.
- Storing the encryption key beside the backup.
