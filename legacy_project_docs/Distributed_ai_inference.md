The handout below is scoped as a first working increment of DCE. It establishes the coordinator–worker protocol and proves that real tasks can be distributed to both Raspberry Pis before adding mobile inference or a compute marketplace.

# DCE Alpha 0.1 — Coding-Agent Implementation Handout

**Handout ID:** DCE-A01\
**Project:** PIE — Distributed Compute Engine\
**Target:** Alpha 0.1\
**Implementation type:** Initial working prototype\
**Primary language:** Python\
**Coordinator:** PIE laptop\
**Workers:** Two Raspberry Pi 3B+ devices\
**Approval:** Human approval required before implementation

---

## 1. Mission

Implement the first operational foundation of the PIE Distributed Compute Engine (DCE).

DCE Alpha 0.1 must allow a laptop to coordinate two Raspberry Pi devices over a private network, distribute bounded CPU tasks to them, collect results, detect unavailable workers, and retry interrupted jobs.

The objective is to prove this complete cycle:

1. A worker joins the DCE network using an authenticated identity.
2. The worker reports its hardware and current resource availability.
3. The coordinator records the worker and its status.
4. A user submits a supported task to the coordinator.
5. An eligible worker claims and executes the task.
6. The worker sends its result back.
7. The coordinator records the result and exposes the job status.
8. Interrupted or expired jobs can be retried safely.

This is an infrastructure milestone, not an LLM inference milestone.

**Architectural boundary:** PIE Kernel owns cognition, planning, and task decomposition. DCE owns compute-resource registration, scheduling, execution coordination, and result delivery. DCE must not become another cognitive engine.

## 2. Available hardware and operating assumptions

Use this hardware as the initial deployment target.

| Device          | Known hardware                                   | Alpha 0.1 role                |
| --------------- | ------------------------------------------------ | ----------------------------- |
| PIE laptop      | Intel i3-1115G4, 4 logical CPUs, 8GB RAM, Ubuntu | Coordinator and control plane |
| Raspberry Pi 01 | Pi 3B+, 1GB RAM                                  | CPU worker                    |
| Raspberry Pi 02 | Pi 3B+, 1GB RAM                                  | CPU worker                    |
| Galaxy M31      | Android phone                                    | Deferred                      |
| Galaxy A12      | Android phone                                    | Deferred                      |
| ESP32 board     | Microcontroller                                  | Deferred                      |

The intended Pi operating system is Raspberry Pi OS Lite, preferably the 32-bit edition for this low-memory deployment. The implementation must detect the actual architecture at runtime rather than assuming `aarch64` or `armv7l`.

Do not hardcode the hardware profile. Each worker must report its actual CPU count, architecture, total memory, available memory, platform, and capabilities.

The laptop is a coordinator in this milestone. Do not make it compete with its own workers by running compute jobs locally.

## 3. Scope

### Included

- Python coordinator service on the laptop.
- SQLite persistence.
- Authenticated worker registration.
- Worker heartbeat and resource reporting.
- Worker polling and job claiming.
- A rule-based, capability-aware scheduler.
- One bounded CPU workload: `prime_count`.
- Result submission and status retrieval.
- Job leases, expiry detection, and retry handling.
- Worker configuration and service setup for both Raspberry Pis.
- Private-network deployment and basic monitoring.
- Automated unit and integration tests.
- Documentation and deployment instructions.

### Explicitly excluded

Do not implement the following in Alpha 0.1:

- LLM inference or model distribution.
- Android worker agents or mobile GPU inference.
- ESP32 integration.
- Pipeline parallelism or tensor parallelism.
- Distributed shared RAM.
- Distributed training.
- Arbitrary Python execution, shell execution, or user-supplied code on workers.
- Public worker registration or public Internet exposure.
- Marketplace, payments, cryptocurrency, or compute credits.
- Kubernetes, blockchain, or a complex distributed database.
- Machine-learning-based scheduling.

These are future DCE capabilities. Do not introduce their dependencies or abstractions unless a small, clearly justified interface is necessary for the current implementation.

## 4. Architecture

Maintain a strict separation between coordinator and worker responsibilities.

```
                    PIE laptop
              ┌──────────────────────┐
              │     DCE Coordinator  │
              │                      │
              │  REST API            │
              │  Node Registry       │
              │  Resource Monitor    │
              │  Rule-based Scheduler│
              │  Job Manager         │
              │  SQLite Database    │
              └──────────┬───────────┘
                         │
                Private Tailscale network
                   ┌─────┴─────┐
                   │           │
             ┌─────▼────┐ ┌────▼─────┐
             │ Pi 01    │ │ Pi 02    │
             │ Node     │ │ Node     │
             │ Agent    │ │ Agent    │
             ├──────────┤ ├──────────┤
             │ Monitor  │ │ Monitor  │
             │ Poller   │ │ Poller   │
             │ Executor │ │ Executor │
             └──────────┘ └──────────┘
```

### Coordinator responsibilities

- Maintain the authoritative registry of approved nodes.
- Authenticate workers and administrative requests.
- Persist jobs and their state transitions.
- Determine whether a worker is eligible for a job.
- Lease jobs to workers.
- Detect expired leases.
- Apply retry rules.
- Store results and execution metadata.
- Expose job and node status through the API.

### Worker responsibilities

- Maintain its configured identity.
- Register with the coordinator.
- Periodically report resource information.
- Poll for eligible work.
- Execute only explicitly supported workload types.
- Return results or structured errors.
- Stop claiming work when its local resource conditions are unsuitable.

Workers must not communicate directly with one another in this milestone. All job coordination passes through the laptop.

## 5. Proposed project structure

Create the following structure inside:

`~/Hello/Agentic_Unit_PIE/distributed_compute_engine/`

```
distributed_compute_engine/
├── README.md
├── vision.md
├── architecture.md
├── roadmap.md
├── requirements-coordinator.txt
├── coordinator/
│   ├── __init__.py
│   ├── main.py
│   ├── api.py
│   ├── config.py
│   ├── auth.py
│   ├── database.py
│   ├── models.py
│   ├── cli.py
│   └── services/
│       ├── __init__.py
│       ├── registry.py
│       ├── scheduler.py
│       └── jobs.py
├── node_agent/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── client.py
│   ├── hardware_discovery.py
│   ├── resource_monitor.py
│   ├── executor.py
│   └── task_runner.py
├── workloads/
│   ├── __init__.py
│   └── prime_count.py
├── configs/
│   ├── pi01.example.json
│   └── pi02.example.json
├── scripts/
│   ├── setup_coordinator.sh
│   └── setup_worker.sh
├── deployment/
│   └── systemd/
│       └── pie-dce-worker.service
└── tests/
    ├── test_registry.py
    ├── test_scheduler.py
    ├── test_jobs.py
    ├── test_auth.py
    ├── test_workloads.py
    └── test_integration.py
```

This is a proposed initial layout, not a description of an existing codebase. Adjust names only where there is a clear implementation reason. Avoid creating empty modules for future features.

Keep the coordinator and worker packages independently runnable. The worker must not need the coordinator's Python dependencies.

## 6. Technology decisions

Use:

| Concern                   | Alpha 0.1 choice                                             |
| ------------------------- | ------------------------------------------------------------ |
| Language                  | Python                                                       |
| Coordinator HTTP API      | FastAPI                                                      |
| API server                | Uvicorn                                                      |
| Coordinator database      | SQLite                                                       |
| Worker HTTP client        | Python standard library (`urllib`)                           |
| Worker hardware discovery | Python standard library and Linux `/proc`                    |
| Worker execution          | Allowlisted Python workload handlers                         |
| Network                   | Private Tailscale network                                    |
| Node authentication       | Individual bearer tokens                                     |
| Job scheduling            | Rule-based, pull-based                                       |
| Tests                     | pytest for coordinator; standard testable workload functions |

Use Python 3.11 or later where available. Keep worker code compatible with the Python version installed on the Raspberry Pi OS image.

Do not install PyTorch, TensorFlow, NumPy, Docker, or model runtimes on the Raspberry Pis for this milestone.

Use `sqlite3` from the Python standard library. Do not introduce SQLAlchemy unless a concrete requirement demonstrates that it is necessary.

## 7. Node identity and authentication

Every worker must have a unique, provisioned identity:

- `pie-dce-pi01`
- `pie-dce-pi02`

The coordinator must support a local provisioning command:

```
python -m coordinator.cli provision-node \
  --node-id pie-dce-pi01 \
  --token-output /path/to/pi01-node-token
```

The command must:

1. Generate a cryptographically random token.
2. Store only its SHA-256 hash in SQLite.
3. Write the plaintext token to the specified file once.
4. Set restrictive file permissions (`0600`) where supported.
5. Refuse accidental replacement of an existing node identity unless an explicit rotation procedure is used.

Repeat for Pi 02.

The coordinator must authenticate administrative operations using `DCE_ADMIN_TOKEN`, supplied through a protected environment file. Worker operations must use the individual node token.

Authentication requirements:

- Never store plaintext node tokens in SQLite.
- Never print tokens in normal logs.
- Compare token hashes safely.
- Reject disabled or unknown nodes.
- Reject a request whose claimed node identity does not match the authenticated identity.
- Do not use a single shared token for both workers.

Tailscale provides the private network transport, but it does not replace application-level authentication.

## 8. Network requirements

Use the Tailscale network to connect the laptop and workers across Wi-Fi or mobile networks.

The coordinator must be configurable with:

- bind address;
- listening port;
- database path;
- administrator token;
- heartbeat timeout;
- job lease duration.

Default API port: `8787`.

For actual deployment, bind the API only to the laptop's Tailscale IP address. Do not bind it to `0.0.0.0` or expose it directly to the public Internet.

Use a configurable coordinator URL in each worker configuration. Do not hardcode a specific Tailscale IP or device name in source code.

The implementation must fail safely or issue a clear warning when configured for an unsafe public-facing bind address.

## 9. API contract

Implement versioned endpoints under `/v1`.

### Health

`GET /health`

Returns basic service availability without exposing credentials or sensitive configuration.

Example:

```
{
  "status": "ok",
  "service": "pie-dce-coordinator"
}
```

### Worker registration

`POST /v1/nodes/register`

Authenticated with the worker's node token.

Example request:

```
{
  "node_id": "pie-dce-pi01",
  "platform": "linux",
  "architecture": "armv7l",
  "cpu_cores": 4,
  "ram_total_mb": 1024,
  "ram_available_mb": 540,
  "capabilities": ["cpu_compute", "prime_count"]
}
```

The coordinator must validate the authenticated node identity, update its registry, and record its latest resource report.

Return the canonical node identity and registration status.

### Worker heartbeat

`POST /v1/nodes/heartbeat`

Authenticated with the worker token.

The body reports current available memory, CPU load when supported, and worker status. The coordinator updates the node's `last_seen_at` field.

Default heartbeat interval: **15 seconds**.

A node with no heartbeat for **45 seconds** should be considered stale and must not receive new jobs.

### Submit job

`POST /v1/jobs`

Authenticated with the administrator token.

Example request:

```
{
  "task_type": "prime_count",
  "params": {
    "limit": 100000
  },
  "priority": "normal",
  "required_capabilities": ["cpu_compute", "prime_count"],
  "required_memory_mb": 32,
  "timeout_seconds": 30,
  "max_attempts": 3,
  "target_node_id": null
}
```

`target_node_id` is optional. It permits diagnostic jobs to be directed to a particular worker. Normal jobs should leave it null.

Return a unique job ID and its initial status.

### Claim job

`POST /v1/worker/jobs/claim`

Authenticated with the worker token.

The coordinator must use the authenticated node's latest recorded hardware and availability information to decide whether it can claim a pending job.

Return either:

```
{
  "job": null
}
```

or:

```
{
  "job": {
    "job_id": "generated-id",
    "task_type": "prime_count",
    "params": {
      "limit": 100000
    },
    "timeout_seconds": 30,
    "lease_token": "temporary-secret"
  }
}
```

The lease token is temporary and must not be written to ordinary logs.

### Submit result

`POST /v1/worker/jobs/{job_id}/result`

Authenticated with the worker token.

Example success:

```
{
  "lease_token": "temporary-secret",
  "status": "completed",
  "result": {
    "limit": 100000,
    "prime_count": 9592,
    "elapsed_ms": 125
  }
}
```

Example failure:

```
{
  "lease_token": "temporary-secret",
  "status": "failed",
  "error_code": "WORKLOAD_ERROR",
  "error_message": "Bounded workload failed"
}
```

Validate that the authenticated node owns the active lease and that the lease token matches. Reject stale or unauthorized submissions.

### Administrative inspection

Implement authenticated endpoints to retrieve:

- registered nodes and their current status;
- job status by ID;
- a limited, paginated job history.

Do not expose node tokens, token hashes, or internal security data.

Use request and response models. Reject malformed payloads, unsupported task types, invalid priorities, and excessive numeric values.

## 10. Job lifecycle and persistence

Implement these job states:

```
PENDING
   │
   ▼
LEASED
   │
   ├── valid result ──► COMPLETED
   │
   ├── failure ───────► PENDING (when attempts remain)
   │
   └── lease expires ─► PENDING (when attempts remain)

PENDING / LEASED
   └── attempts exhausted ─► FAILED
```

At minimum, store:

**Nodes**

- node ID;
- token hash;
- platform and architecture;
- CPU count;
- total and available RAM;
- capabilities;
- enabled status;
- last-seen timestamp;
- creation and update timestamps.

**Jobs**

- job ID;
- task type and JSON parameters;
- required capabilities;
- required memory;
- priority;
- optional target node;
- status;
- attempt count and maximum attempts;
- assigned node;
- lease token hash;
- lease expiry;
- result JSON;
- last error;
- creation, update, and completion timestamps.

Use UTC timestamps consistently. Store structured data as JSON in SQLite.

Initialize the database idempotently. Enable SQLite foreign keys and WAL mode. Use transactions for job claiming and state transitions.

**Important concurrency requirement:** job claiming must be atomic. Two workers must never receive the same active lease. Use an appropriate transaction, such as `BEGIN IMMEDIATE`, and test concurrent claim attempts.

Default lease duration: **90 seconds**. A claim increments the attempt count. An expired lease is eligible for retry if attempts remain. Once attempts are exhausted, mark the job failed.

A worker should submit a failure result when execution fails. The coordinator, not the worker, decides whether the job is retried or permanently failed.

## 11. Initial scheduler

Implement a deterministic, rule-based scheduler.

A worker may claim a job only when all of the following are true:

1. Its node identity is provisioned and enabled.
2. Its latest heartbeat is within the configured timeout.
3. It has the required capabilities.
4. It meets the job's available-memory requirement.
5. It has no other active job in Alpha 0.1.
6. It matches `target_node_id` when the job specifies one.

The scheduler should process jobs in this order:

1. Higher priority first.
2. Older pending jobs first within the same priority.
3. Skip jobs incompatible with the requesting worker and continue searching for another eligible job.

Use the latest available-memory report, not total RAM, for resource eligibility.

Use a conservative minimum worker memory threshold, configurable with a default of **128MB available RAM**. A job's memory requirement must also be met.

Record which worker executed each job. Do not claim equal work distribution or optimal scheduling in this milestone. Basic eligibility and successful work distribution are the objective; balancing based on performance history can follow later.

## 12. Initial workload: `prime_count`

Implement exactly one workload type for the initial milestone:

`prime_count`

Input:

```
{
  "limit": 100000
}
```

The implementation counts prime numbers from 2 through the supplied limit and returns:

```
{
  "limit": 100000,
  "prime_count": 9592,
  "elapsed_ms": 125
}
```

The `limit` must be an integer within a clearly documented, enforced range. Use `2` through `1,000,000` as the initial supported range.

Requirements:

- Deterministic result.
- Bounded input.
- Measured execution time.
- Unit tests for known prime counts and boundary values.
- Clear structured error for invalid input.
- No arbitrary module names, function names, paths, commands, or code in a job payload.

Do not implement `eval`, `exec`, shell execution, dynamic imports from job data, or arbitrary file access.

Keep the workload registry explicit. New workload types must be added through reviewed code, not supplied by job submitters.

## 13. Worker agent

Each Raspberry Pi runs a lightweight Python node agent.

The agent must:

1. Load its configuration.
2. Discover its hardware and current resource availability.
3. Register with the coordinator.
4. Send heartbeats every 15 seconds.
5. Poll for work approximately every 3 seconds.
6. Claim no more than one job at a time.
7. Validate the task type and parameters locally.
8. Execute the supported workload.
9. Submit success or failure.
10. Continue after recoverable network errors using bounded retry delays.

The worker must never assume that network connectivity is permanent. It should reconnect after temporary failures without crashing in a tight loop.

Use a child process with a fixed, allowlisted task runner and a subprocess timeout for workload execution. Do not invoke a shell. The task runner must validate the workload and its parameters independently.

Keep worker dependencies to the Python standard library.

### Resource discovery

Collect:

- hostname and configured node ID;
- OS/platform;
- machine architecture;
- CPU count;
- total RAM;
- available RAM;
- system load average where supported;
- worker version.

On Linux, read memory information from `/proc/meminfo` where available. Handle missing or unsupported information gracefully.

The agent should stop claiming new jobs when available memory falls below the configured safety threshold.

Do not claim that this threshold is a hard memory limit. Operating-system-level process limits or cgroups are outside Alpha 0.1 unless needed to prevent a demonstrated failure.

## 14. Example worker configuration

Create example configurations with placeholders. Never commit real tokens.

`configs/pi01.example.json`

```
{
  "node_id": "pie-dce-pi01",
  "coordinator_url": "http://TAILSCALE_COORDINATOR_IP:8787",
  "node_token_file": "/etc/pie-dce/node-token",
  "heartbeat_seconds": 15,
  "poll_seconds": 3,
  "max_concurrent_jobs": 1,
  "min_available_memory_mb": 128,
  "capabilities": [
    "cpu_compute",
    "prime_count"
  ]
}
```

Pi 02 uses the same configuration format with `node_id` set to `pie-dce-pi02` and its own token file.

The worker must check that its configuration file and token file are readable and report useful startup errors without printing the token.

## 15. Deployment

### Coordinator environment

Create a Python virtual environment and install only coordinator dependencies.

Suggested setup:

```
cd ~/Hello/Agentic_Unit_PIE/distributed_compute_engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-coordinator.txt
```

Create a protected environment file, for example:

`/etc/pie-dce/coordinator.env`

```
DCE_ADMIN_TOKEN=REPLACE_WITH_RANDOM_SECRET
DCE_BIND_HOST=TAILSCALE_COORDINATOR_IP
DCE_PORT=8787
DCE_DATABASE_PATH=/var/lib/pie-dce/dce.db
```

Ensure the environment file is accessible only to the service account or administrator.

The application must initialize its database on startup. The actual Uvicorn launch command must match the implemented package entry point. Document it in the README.

### Worker environment

On each Raspberry Pi, create a dedicated directory such as:

`/opt/pie-dce`

Create a Python virtual environment if the implementation requires one; the worker should have no third-party dependencies.

The setup script must:

- create required directories;
- install or copy the worker package;
- install the node configuration;
- set restrictive token/config permissions;
- configure a systemd service;
- enable restart on failure;
- provide commands to inspect logs and service status.

Do not store models or large datasets on the Pi SD cards.

Use systemd/journald or another bounded logging approach. Avoid unbounded log files on the 8GB SD cards.

Suggested service name:

`pie-dce-worker.service`

Provide clear commands for starting, stopping, restarting, and inspecting the worker.

## 16. Error handling and observability

Implement structured logs with:

- timestamp;
- component;
- node ID, where applicable;
- job ID, where applicable;
- event;
- result or error code.

Never log authentication tokens or lease tokens.

Handle at least:

- coordinator unreachable;
- invalid node token;
- disabled node;
- stale heartbeat;
- invalid workload payload;
- worker resource shortage;
- job execution timeout;
- job lease expiration;
- duplicate or stale result submission;
- SQLite transaction or database errors.

Expose enough status information to diagnose failures without exposing secrets.

A worker being offline must not corrupt job records or prevent another worker from claiming eligible work.

## 17. Security requirements

Alpha 0.1 is a private, trusted-device prototype, not a public compute marketplace.

Mandatory safeguards:

- Keep the coordinator on the private Tailscale network.
- Use a unique token per worker.
- Protect token files with restrictive permissions.
- Store only token hashes in SQLite.
- Authenticate administrative job submission and inspection.
- Validate every request.
- Restrict workers to the explicit workload allowlist.
- Bound workload input sizes and execution time.
- Restrict result payload size.
- Never execute job-supplied code or shell commands.
- Do not expose a worker's filesystem or general-purpose command interface.
- Do not expose the coordinator to the public Internet.

Document the security boundary accurately: Tailscale encrypts network transport, but it does not make a worker trustworthy with sensitive prompts or computation. Alpha 0.1 must not process private user data or secrets on community or otherwise untrusted workers.

## 18. Testing requirements

Write automated tests before treating the milestone as complete.

### Unit tests

Test:

- hardware discovery parsing;
- resource threshold decisions;
- node registration and authentication;
- invalid and disabled credentials;
- workload validation and known prime counts;
- scheduler capability matching;
- memory eligibility;
- target-node matching;
- job state transitions;
- attempt limits;
- expired lease handling;
- rejection of stale results.

### Integration tests

Test the coordinator API and database together:

1. Provision two nodes.
2. Register both nodes.
3. Send heartbeats.
4. Submit a job.
5. Claim it with an eligible node.
6. Submit its result.
7. Retrieve the completed job.
8. Verify a second claim cannot obtain the same active lease.
9. Simulate an expired lease and verify retry behavior.
10. Verify an ineligible node cannot claim the job.

Use a controllable clock or injectable timestamps for lease-expiry tests. Do not make tests depend on real 90-second waits.

### Hardware acceptance test

Run the actual agents on Pi 01 and Pi 02.

The following must be demonstrated:

- both nodes appear in the coordinator registry;
- hardware and available-memory reports are updated;
- one targeted job completes on Pi 01;
- one targeted job completes on Pi 02;
- a batch of untargeted jobs can be claimed by eligible workers;
- results are stored and retrievable;
- stopping a worker makes it stale after the configured timeout;
- an expired job can be retried;
- restarting a worker reconnects it without manual database repair.

Record actual throughput, execution duration, available memory, CPU load, and failure behavior. Do not fabricate benchmark results.

## 19. Acceptance criteria

Alpha 0.1 is complete only when all of the following are true:

| ID  | Acceptance criterion                                                 |
| --- | -------------------------------------------------------------------- |
| A01 | Coordinator starts on the laptop and initializes SQLite.             |
| A02 | Both Raspberry Pi nodes can be provisioned with distinct identities. |
| A03 | Both workers authenticate and register successfully.                 |
| A04 | The coordinator stores current hardware and resource reports.        |
| A05 | Stale workers are excluded from new job claims.                      |
| A06 | The coordinator accepts a valid bounded CPU job.                     |
| A07 | Workers claim only jobs they are eligible to execute.                |
| A08 | Both Pis successfully execute at least one targeted job.             |
| A09 | Results are validated, persisted, and retrievable.                   |
| A10 | Concurrent claims cannot produce duplicate active leases.            |
| A11 | Failed or expired jobs follow the configured retry policy.           |
| A12 | Workers reconnect after temporary coordinator/network failure.       |
| A13 | Invalid credentials and unsupported workloads are rejected.          |
| A14 | No job can execute arbitrary user-supplied code or commands.         |
| A15 | Automated tests pass and deployment instructions are reproducible.   |

A passing unit-test suite alone is insufficient. The hardware acceptance test must be completed.

## 20. Implementation sequence

Implement in these stages. Do not skip directly to hardware deployment.

**Stage 1 — Project foundation**

Create the project structure, configuration handling, dependency file, logging, SQLite initialization, and documentation skeleton.

**Stage 2 — Registry and security**

Implement node provisioning, token hashing, authentication, registration, heartbeat, and node inspection.

**Stage 3 — Job system**

Implement job submission, persistence, explicit state transitions, leases, atomic claiming, result submission, and retries.

**Stage 4 — Scheduler and workload**

Implement capability/memory eligibility and the bounded `prime_count` workload. Add unit and integration tests.

**Stage 5 — Worker agent**

Implement configuration, hardware discovery, registration, heartbeat, polling, task execution, result reporting, and reconnection behavior.

**Stage 6 — Laptop and Pi deployment**

Run the coordinator on the laptop, configure both Pis, deploy the worker services, and run the hardware acceptance tests.

**Stage 7 — Stabilization and handover**

Fix demonstrated defects, measure resource overhead, update all documentation, and produce the completion report.

Do not add Android support or additional workload types during these stages.

## 21. Documentation deliverables

Update or create:

- `README.md` — installation, configuration, launch, operation, troubleshooting.
- `vision.md` — DCE's role within PIE and the longer-term direction.
- `architecture.md` — actual implemented architecture, API, data model, and trust boundaries.
- `roadmap.md` — deferred capabilities and dependencies.

Clearly label implemented behavior, tested behavior, assumptions, limitations, and future ideas.

Do not document proposed capabilities as though they already exist.

## 22. Future compatibility boundaries

Do not implement these features now, but avoid architectural choices that unnecessarily prevent them:

- Android resource-reporting agents;
- native Android inference runtime adapters;
- additional CPU/GPU runtimes;
- independent image, embedding, simulation, and data-processing workloads;
- local-cluster model pipeline experiments;
- trusted private compute networks;
- worker reputation and contribution accounting;
- internal PIE Compute Credits;
- a decentralized compute marketplace.

Future runtimes should sit behind a defined execution interface. The scheduler should depend on workload requirements and node capabilities, not on a specific inference framework.

Do not design Alpha 0.1 around the assumption that memory can be pooled across devices.

## 23. Coding-agent operating instructions

1. Inspect the existing PIE project structure and documentation before creating files. Do not overwrite existing work without checking it.
2. This handout is the implementation specification; the existing PIE architecture and governance documents remain authoritative where they do not conflict with this handout's Alpha scope.
3. Do not claim to have tested hardware that is not connected and available.
4. Do not invent benchmark results, operating-system state, network addresses, or device capabilities.
5. Keep the implementation small and understandable. Prefer working end-to-end functionality over speculative abstractions.
6. Do not silently expand the scope. Record useful ideas for later phases.
7. Add tests alongside implementation.
8. Keep secrets out of source control and logs.
9. Run formatting, tests, and static checks that are available in the project. Report any checks that could not be run.
10. If an important conflict or missing prerequisite prevents safe implementation, document it with evidence and a proposed resolution rather than silently inventing a decision.

The human owner approves implementation scope and any material architectural deviation.

## 24. Required completion report

At the end, produce a report named:

`DCE_ALPHA_0_1_COMPLETION_REPORT.md`

It must include:

1. **Implementation summary** — what was actually built.
2. **Files created or modified** — with a concise purpose for each.
3. **Architecture implemented** — actual component interactions and API endpoints.
4. **Database** — actual tables, important constraints, and state transitions.
5. **Security** — authentication, token storage, network binding, and limitations.
6. **Tests** — commands run, pass/fail counts, and failures.
7. **Hardware tests** — device identity, OS/architecture, results, and measurements; clearly distinguish untested devices.
8. **Resource usage** — coordinator and worker CPU/RAM overhead where measured.
9. **Known issues** — defects, limitations, and unresolved risks.
10. **Deviations** — every departure from this handout, with reasons.
11. **Acceptance matrix** — A01–A15 marked PASS, FAIL, or NOT TESTED with evidence.
12. **Recommended next step** — the smallest evidence-supported DCE improvement after Alpha 0.1.

Do not declare Alpha 0.1 complete if hardware acceptance criteria remain untested. Use **IMPLEMENTATION COMPLETE — HARDWARE VALIDATION PENDING** when the code and automated tests are complete but the physical deployment has not been verified.

---

**End of handout — DCE-A01**

The important boundary is that Alpha 0.1 proves **reliable distributed task execution**, not distributed LLM inference. Once both Pis can register, receive work, return results, and recover from interruption, the next milestone can add measured workload selection and then evaluate Android as a separate worker class.