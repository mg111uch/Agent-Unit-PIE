# PIE Distributed Compute Engine (DCE) — Alpha 0.1

Status: **IMPLEMENTATION COMPLETE — HARDWARE VALIDATION PENDING**
(48 tests pass M-verified 2026-12-19 incl. coordinator suite + live
CLI smoke; DeepSeek hit free-tier limit during build, M verified.
No Pis attached in dev environment, no benchmark figures claimed.)

Code: `codebase/modules/distributed_compute_engine/` .
Handout: `legacy_project_docs/Distributed_ai_inference.md` (DCE-A01).
Completion report: `distributed_compute_engine/DCE_ALPHA_0_1_COMPLETION_REPORT.md`.

## What Alpha 0.1 is (and is not)

A laptop coordinator distributes bounded CPU jobs to two Raspberry Pi
workers over a private Tailscale network: authenticated registration →
heartbeat/resource reports → rule-based scheduling → leased execution →
result collection, with retry on lease expiry/failure. Exactly one
workload: `prime_count` (count primes ≤ limit, 2..1,000,000).

It is **infrastructure, not inference**: no LLM/model distribution, no
Android workers, no arbitrary code execution, no marketplace/payments
in this milestone (spec §3 exclusions). PIE Kernel stays the cognitive
plane (planning/decomposition); DCE is compute-resource registration,
scheduling, execution coordination, and result delivery only.

## Layout (implemented)

```
distributed_compute_engine/
├── coordinator/        laptop control plane (FastAPI + SQLite)
│   ├── api.py main.py config.py auth.py database.py models.py cli.py
│   └── services/registry.py scheduler.py jobs.py
├── node_agent/         Pi worker (Python stdlib ONLY)
│   └── main.py config.py client.py hardware_discovery.py
│       resource_monitor.py executor.py task_runner.py
├── workloads/prime_count.py
├── configs/pi01.example.json pi02.example.json
├── scripts/setup_coordinator.sh setup_worker.sh
├── deployment/systemd/pie-dce-worker.service
└── tests/  (worker: 35 passed; coordinator suite: see completion report)
```

## Run it (laptop coordinator)

```bash
cd codebase/modules/distributed_compute_engine
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-coordinator.txt   # fastapi + uvicorn only
export DCE_ADMIN_TOKEN=$(openssl rand -hex 32)   # store protected, never commit
export DCE_BIND_HOST=<tailscale-ip-of-laptop>    # NEVER 0.0.0.0/public (spec §8)
python -m coordinator.cli provision-node --node-id pie-dce-pi01 --token-output /path/to/pi01-node-token
python -m coordinator.cli provision-node --node-id pie-dce-pi02 --token-output /path/to/pi02-node-token
uvicorn coordinator.main:app --host $DCE_BIND_HOST --port 8787
```

Worker (each Pi, stdlib only — copy `node_agent/`, `workloads/`):

```bash
cp configs/pi01.example.json /etc/pie-dce/config.json   # fill coordinator_url + token file
sudo bash scripts/setup_worker.sh                       # dirs, perms, systemd unit
sudo systemctl enable --now pie-dce-worker
journalctl -u pie-dce-worker -f
```

## Security boundary (spec §17)

Private Tailscale network only; unique bearer token per worker (only
SHA-256 hashes in SQLite, plaintext written once at provisioning,
`0600`); admin token separate; workers execute ONLY the allowlisted
`prime_count` workload in a subprocess (no shell, no eval); bounded
inputs/timeouts; lease tokens hashed, never logged. Tailscale encrypts
transport — it does NOT make workers trustworthy with private data.
Alpha 0.1 must not process secrets/personal data.

## Tests

```bash
conda run -n myenv python -m pytest codebase/modules/distributed_compute_engine/tests/ -q
```

Worker suite (test_workloads + test_hardware_discovery): 35 passed
(M-verified 2026-12-19). Coordinator suite + integration: see
completion report acceptance matrix A01–A15.

## Hardware acceptance (spec §18)

Still REQUIRED before Alpha 0.1 can be declared complete: both Pis
provisioned + registered, targeted jobs on each, untargeted batch,
stale-worker exclusion, expired-lease retry, reconnect-after-restart —
with real measured numbers recorded, none fabricated.
