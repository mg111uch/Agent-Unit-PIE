# DCE architecture — as implemented (Alpha 0.1)

Source of truth for contracts: handout DCE-A01
(`legacy_project_docs/Distributed_ai_inference.md`) §§7–13.
This doc records what the code does; deviations go in the completion
report, not silently here.

## Components

Coordinator (laptop, FastAPI): REST API `/v1`, node registry,
rule-based scheduler, job manager (leases/retries), SQLite (WAL,
foreign keys on). Workers (Pi 3B+, stdlib Python): node agent =
hardware discovery + resource monitor + poller + subprocess executor.
Workers never talk to each other; all coordination via coordinator.
Laptop does NOT execute jobs itself in Alpha (coordinator-only).

## API contract (`/v1`, spec §9)

| Endpoint | Auth | Behaviour |
|---|---|---|
| GET /health | none | {status:ok, service:pie-dce-coordinator} |
| POST /v1/nodes/register | node token | upsert node + resource report |
| POST /v1/nodes/heartbeat | node token | update last_seen_at (15s cadence; stale >45s) |
| POST /v1/jobs | admin token | submit prime_count job → job_id |
| POST /v1/worker/jobs/claim | node token | atomic lease if eligible, else {job:null} |
| POST /v1/worker/jobs/{id}/result | node token + lease | validate owner/token, complete or fail→retry policy |
| GET /v1/nodes, /v1/jobs/{id}, /v1/jobs?limit&offset | admin | inspection, paginated; no token/hash fields exposed |

## Job lifecycle (spec §10)

PENDING → LEASED → COMPLETED | failure/expire → PENDING (attempts left)
| attempts exhausted → FAILED. Claim = `BEGIN IMMEDIATE` transaction
(duplicate active leases impossible — concurrency-tested). Lease 90s
default; claim increments attempts; coordinator (not worker) decides
retry. Clock injectable for expiry tests (no real 90s waits).

## Scheduler (spec §11, deterministic rules)

Eligible iff: enabled+provisioned · heartbeat fresh · capabilities ⊇
required · ram_available ≥ max(job requirement, 128MB floor) · no other
active job (Alpha concurrency = 1) · target_node_id match if set.
Order: priority desc, then oldest pending; skip incompatible, keep
searching. Latest available-memory report is used, never total RAM.

## Persistence

SQLite via stdlib `sqlite3` (no SQLAlchemy). Nodes: id, token_hash,
platform/arch, cpu, RAM total/avail, capabilities JSON, enabled,
last_seen, timestamps. Jobs: id, task_type, params JSON, required
caps/memory, priority, target, status, attempts/max, assigned node,
lease_token_hash, lease_expiry, result JSON, last_error, timestamps.
All UTC. Idempotent init.

## Security (spec §§7,17)

Per-node random tokens (SHA-256 at rest, `hmac.compare_digest`,
plaintext once to 0600 file, rotation = explicit reprovision);
separate `DCE_ADMIN_TOKEN`; identity-claim match enforced; bind to
Tailscale IP only (loud warning on public bind); workload allowlist
with bounded inputs (prime limit 2..1e6), subprocess runner without
shell, independent re-validation in child; tokens/lease tokens never
logged. No PyTorch/TF/NumPy/Docker on Pis.

## Trust boundary

Alpha 0.1 = private trusted-device prototype. Tailscale ≠ trust:
workers must not receive private user data/secrets. No public
registration, no Internet exposure, no arbitrary code paths.
