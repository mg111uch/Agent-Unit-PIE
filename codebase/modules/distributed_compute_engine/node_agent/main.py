"""Worker agent entry point: register, heartbeat, claim, execute, submit.

Single-threaded scheduler driven by ``time.monotonic``; one job at a time.
Recoverable network failures back off instead of spinning. The node token and
lease tokens are never logged.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time

from node_agent import hardware_discovery, resource_monitor
from node_agent.client import CoordinatorClient, CoordinatorError
from node_agent.config import ConfigError, load_config, read_token
from node_agent.executor import execute_job

LOG = logging.getLogger("pie-dce-worker")

REGISTER_ATTEMPTS = 5
MAX_BACKOFF_SECONDS = 30.0
LOOP_SLEEP_MAX = 5.0


class Worker:
    def __init__(self, config, token: str):
        self.config = config
        self.client = CoordinatorClient(config.coordinator_url, token)
        self.hardware = hardware_discovery.discover()
        self.running = True
        self.heartbeat_failures = 0

    # --- lifecycle -----------------------------------------------------
    def register(self) -> bool:
        payload = {
            "node_id": self.config.node_id,
            "platform": self.hardware["platform"],
            "architecture": self.hardware["architecture"],
            "cpu_cores": self.hardware["cpu_cores"],
            "ram_total_mb": self.hardware["ram_total_mb"],
            "ram_available_mb": self.hardware["ram_available_mb"],
            "capabilities": list(self.config.capabilities),
        }
        for attempt in range(REGISTER_ATTEMPTS):
            payload["ram_available_mb"] = resource_monitor.available_mb()
            try:
                response = self.client.register(payload)
                LOG.info("registered node %s (status=%s)", self.config.node_id, response.get("status", "unknown"))
                return True
            except CoordinatorError as exc:
                delay = min(2.0**attempt, MAX_BACKOFF_SECONDS)
                LOG.warning("registration attempt %d/%d failed: %s (retrying in %.0fs)",
                            attempt + 1, REGISTER_ATTEMPTS, exc, delay)
                if attempt + 1 < REGISTER_ATTEMPTS and self.running:
                    time.sleep(delay)
        return False

    def heartbeat(self) -> None:
        load = hardware_discovery.read_loadavg()
        payload = {"ram_available_mb": resource_monitor.available_mb(), "status": "ok"}
        if load is not None:
            payload["load_avg"] = list(load)
        try:
            self.client.heartbeat(payload)
            self.heartbeat_failures = 0
        except CoordinatorError as exc:
            self.heartbeat_failures += 1
            LOG.warning("heartbeat failed (%d): %s", self.heartbeat_failures, exc)

    def heartbeat_delay(self) -> float:
        base = self.config.heartbeat_seconds
        if not self.heartbeat_failures:
            return base
        return min(base * (2 ** min(self.heartbeat_failures, 4)), 120.0)

    def handle_job(self, job: dict) -> None:
        job_id = job.get("job_id")
        LOG.info("claimed job %s (task=%s)", job_id, job.get("task_type"))
        outcome = execute_job(job)
        if outcome["status"] == "completed":
            payload = {"lease_token": job.get("lease_token"), "status": "completed", "result": outcome["result"]}
        else:
            payload = {
                "lease_token": job.get("lease_token"),
                "status": "failed",
                "error_code": outcome.get("error_code", "WORKLOAD_ERROR"),
                "error_message": outcome.get("error_message", "workload failed"),
            }
        try:
            self.client.submit_result(job_id, payload)
            LOG.info("submitted result for job %s (%s)", job_id, payload["status"])
        except CoordinatorError as exc:
            LOG.warning("result submission for job %s failed: %s", job_id, exc)

    def poll_once(self) -> None:
        if resource_monitor.below_threshold(self.config.min_available_memory_mb):
            LOG.warning("available memory %d MB below threshold %d MB; not claiming",
                        resource_monitor.available_mb(), self.config.min_available_memory_mb)
            return
        try:
            response = self.client.claim()
        except CoordinatorError as exc:
            LOG.warning("claim failed: %s", exc)
            return
        job = response.get("job") if isinstance(response, dict) else None
        if isinstance(job, dict):
            self.handle_job(job)

    # --- main loop -----------------------------------------------------
    def run(self) -> int:
        if not self.register():
            LOG.error("registration failed after %d attempts; exiting", REGISTER_ATTEMPTS)
            return 1
        now = time.monotonic()
        next_heartbeat = now
        next_poll = now
        LOG.info("worker %s started (poll=%.1fs, heartbeat=%.1fs)",
                 self.config.node_id, self.config.poll_seconds, self.config.heartbeat_seconds)
        while self.running:
            now = time.monotonic()
            if now >= next_heartbeat:
                self.heartbeat()
                next_heartbeat = now + self.heartbeat_delay()
            if now >= next_poll:
                self.poll_once()
                next_poll = time.monotonic() + self.config.poll_seconds
            wake = min(next_heartbeat, next_poll) - time.monotonic()
            time.sleep(max(0.2, min(LOOP_SLEEP_MAX, wake)))
        LOG.info("worker %s stopped", self.config.node_id)
        return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="PIE DCE worker agent (Alpha 0.1).")
    parser.add_argument("--config", required=True, help="path to worker config JSON")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    try:
        config = load_config(args.config)
        token = read_token(config.node_token_file)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    worker = Worker(config, token)

    def _stop(signum, _frame):
        LOG.info("received signal %s; shutting down", signum)
        worker.running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    LOG.info("configuration: %s", config.summary())
    return worker.run()


if __name__ == "__main__":
    sys.exit(main())
