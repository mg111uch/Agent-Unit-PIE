#!/usr/bin/env python3
"""H54 cross-process rehearsal: real PIE + FireFlow loopback on scratch data.

Answers the H48 caveat: the in-process rehearsal stubs the outbox/poller chain
and the money plane. This harness starts both services as separate processes,
uses a scoped agent key (not operator login), and proves:

    agent auth · outbox row · poller pull/ack · ff_inbox apply · kernel marker
    + capital_flow signal · idempotent replay · malformed event ignored
    · scope violation · money kill switch · FireFlow down/restart (no loss)
    · teardown (no processes/ports left)

Scratch only: refuses any root that is not a disposable temp directory whose
name contains "scratch". `MONEY_MODE=test`, `OUTREACH_MODE=sink`, no providers.

    conda run -n myenv python scripts/ops/rehearsal_boundary.py \
        --root /tmp/pie_scratch_h54 --json --publish
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import rehearsal_map, rehearsal_support as rs  # noqa: E402

TIMEOUT = 40.0
AGENT_KEY = "h54-scratch-agent-key"
READONLY_KEY = "h54-scratch-readonly-key"
EVENT_ID = "payment_settled:h54-cross-1"
EVENT2_ID = "payment_settled:h54-cross-2"
PAYLOAD = {"tx_id": "h54-cross-1", "actual_revenue": 1500.0,
           "actual_cost": 500.0, "profit": 1000.0, "unit": "contract:h54"}


# ------------------------------------------------------------------ helpers
def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _free_port(start: int = 8870) -> int:
    for port in range(start, start + 80):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port in the rehearsal range")


def _http(method: str, url: str, body: Optional[dict] = None,
          headers: Optional[dict] = None) -> Tuple[int, Dict[str, Any]]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except ValueError:
            return e.code, {"raw": raw[:160].decode("utf-8", "replace")}
    except Exception as e:  # noqa: BLE001 - unreachable must be visible
        return 0, {"error": f"{type(e).__name__}: {e}"}


def _wait_ready(base: str, timeout: float = TIMEOUT,
                path: str = "/api/health") -> Tuple[bool, str]:
    start, last = time.monotonic(), "no response"
    while time.monotonic() - start < timeout:
        status, body = _http("GET", f"{base}{path}")
        last = f"status={status} ready={body.get('ready')} state={body.get('status')}"
        if body.get("ready") is True or body.get("status") == "ok":
            return True, last
        time.sleep(0.15)
    return False, last


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def _pie_env(root: Path, port: int, ff_base: str) -> Dict[str, str]:
    return {**os.environ, "PIE_DATA_ROOT": str(root / "data"),
            "AGENT_PORT": str(port), "AGENT_SKIP_AUTH": "true",
            "PIE_ENV_NO_PROMPT": "1", "MONEY_MODE": "test",
            "OUTREACH_MODE": "sink", "FIREFLOW_URL": ff_base,
            "PIE_AGENT_KEY": AGENT_KEY}


def _ff_env(root: Path, port: int) -> Dict[str, str]:
    return {**os.environ, "NODE_ENV": "test", "PORT": str(port),
            "FLOW_TEST_DB": str(root / "ff.db"), "MONEY_MODE": "test",
            "OUTREACH_MODE": "sink", "PIE_AGENT_KEY": AGENT_KEY,
            "PIE_TEST_READONLY_KEY": READONLY_KEY,
            "JWT_SECRET": "scratch-only-not-a-secret"}


def _start(cmd: List[str], cwd: Path, env: Dict[str, str]):
    return subprocess.Popen(cmd, cwd=str(cwd), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _stop(proc) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def _sqlite(path: Path, query: str, args: tuple = ()) -> List[tuple]:
    if not path.is_file():
        return []
    con = sqlite3.connect(str(path))
    try:
        return con.execute(query, args).fetchall()
    finally:
        con.close()


def _poller(root: Path, ff_base: str, *extra: str) -> Dict[str, Any]:
    env = _pie_env(root, 0, ff_base)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/kernel/pie_poller.py"), *extra],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=60)
    text = (proc.stdout or "").strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except ValueError:
        pass
    return {"ok": False, "error": (proc.stderr or proc.stdout or "no output")[-300:]}


# ------------------------------------------------------------------ checks
def run(root: Path, ff_cmd: str = "node server.js") -> Dict[str, Any]:
    rs.assert_scratch(root)
    (root / "data").mkdir(parents=True, exist_ok=True)
    checks: List[Dict[str, Any]] = []

    def check(name: str, fn) -> Any:
        try:
            value = fn()
            if value is True:
                checks.append({"name": name, "ok": True, "detail": "ok"})
            elif isinstance(value, tuple):
                ok, detail = value
                checks.append({"name": name, "ok": bool(ok), "detail": detail})
            elif isinstance(value, str):
                checks.append({"name": name, "ok": True, "detail": value})
            else:
                checks.append({"name": name, "ok": bool(value),
                               "detail": json.dumps(value, default=str)[:300]})
            return value
        except AssertionError as e:
            checks.append({"name": name, "ok": False, "detail": str(e)})
        except Exception as e:  # noqa: BLE001 - a crash is a failed check
            checks.append({"name": name, "ok": False,
                           "detail": f"{type(e).__name__}: {e}"})
        return None

    ff_port, pie_port = _free_port(), _free_port(8780)
    ff_base, pie_base = f"http://127.0.0.1:{ff_port}", f"http://127.0.0.1:{pie_port}"
    ff_proc = pie_proc = None
    started = _now()
    t0 = time.perf_counter()
    try:
        ff_proc = _start(ff_cmd.split(), ROOT.parent / "reddit-clone/backend",
                         _ff_env(root, ff_port))
        check("ff_health_ready", lambda: _wait_ready(ff_base))
        pie_proc = _start([sys.executable, str(ROOT / "codebase/server.py")],
                          ROOT / "codebase", _pie_env(root, pie_port, ff_base))
        check("pie_health_ready", lambda: _wait_ready(pie_base, path="/api/status"))

        check("agent_bad_key_403", lambda: (
            _http("GET", f"{ff_base}/api/pie/events",
                  headers={"X-Agent-Api-Key": "wrong"})[0] == 403, "wrong key -> 403"))
        check("agent_good_key_events_ok", lambda: (
            _http("GET", f"{ff_base}/api/pie/events",
                  headers={"X-Agent-Api-Key": AGENT_KEY})[0] == 200, "scoped key -> 200"))
        check("scope_violation_readonly_key", lambda: (
            _http("POST", f"{ff_base}/api/pie/propose", {},
                  {"X-Agent-Api-Key": READONLY_KEY})[0] == 403, "readonly -> 403"))

        check("test_emit_outbox_row", lambda: (
            _http("POST", f"{ff_base}/api/pie/events/test-emit",
                  {"event_type": "payment_settled", "payload": PAYLOAD,
                   "id": EVENT_ID}, {"X-Agent-Api-Key": AGENT_KEY})[1]
            .get("stored") is True, "outbox row stored"))
        check("outbox_pending_one", lambda: (
            _http("GET", f"{ff_base}/api/pie/events",
                  headers={"X-Agent-Api-Key": AGENT_KEY})[1].get("count") == 1,
            "exactly one pending"))
        polled = check("poller_applies_event", lambda: _poller(root, ff_base, "--once"))
        check("poller_reported_applied", lambda: (
            (polled or {}).get("applied") == 1, str((polled or {}).get("applied"))))
        check("outbox_drained", lambda: (
            _http("GET", f"{ff_base}/api/pie/events",
                  headers={"X-Agent-Api-Key": AGENT_KEY})[1].get("count") == 0,
            "no pending left"))
        econ = root / "data/economy.db"
        kernel = root / "data/kernel.db"
        check("inbox_row_applied", lambda: (
            bool(_sqlite(econ, "SELECT state FROM ff_inbox WHERE event_id=?",
                         (EVENT_ID,))), "ff_inbox has the event"))
        check("inbox_state_applied", lambda: (
            _sqlite(econ, "SELECT state FROM ff_inbox WHERE event_id=?",
                    (EVENT_ID,))[0][0] == "applied", "state=applied"))
        check("kernel_marker_written", lambda: (
            bool(_sqlite(kernel, "SELECT 1 FROM generic_memory WHERE memory_id=?"
                                " AND memory_type='external_events'",
                         (EVENT_ID,))), "external_events marker"))
        check("capital_flow_signal_written", lambda: (
            bool(_sqlite(kernel, "SELECT 1 FROM generic_memory"
                                " WHERE data_json LIKE '%capital_flow%'")),
            "capital_flow signal row"))

        before = len(_sqlite(kernel, "SELECT memory_id FROM generic_memory"))
        replayed = check("poller_replay_idempotent", lambda: _poller(
            root, ff_base, "--replay", EVENT_ID))
        after = len(_sqlite(kernel, "SELECT memory_id FROM generic_memory"))
        check("replay_added_zero_rows", lambda: (before == after,
            f"kernel rows {before}->{after}"))

        bad_id = "task_verified:h54-malformed"
        _http("POST", f"{ff_base}/api/pie/events/test-emit",
              {"event_type": "not_a_known_type", "payload": {},
               "id": bad_id}, {"X-Agent-Api-Key": AGENT_KEY})
        check("malformed_event_ignored", lambda: (
            (lambda: (_poller(root, ff_base, "--once"),
                      _sqlite(econ, "SELECT state FROM ff_inbox WHERE event_id=?",
                              (bad_id,))[0][0]))()[1] == "ignored",
            "unknown type -> ignored, not crashed"))

        check("money_check_before_ok", lambda: (
            _http("POST", f"{ff_base}/api/pie/events/test-money-check",
                  {"amount_paise": 100}, {"X-Agent-Api-Key": AGENT_KEY})[1]
            .get("code") == "OK", "money gate open"))
        _http("POST", f"{ff_base}/api/pie/events/test-kill-switch", {"on": True},
              {"X-Agent-Api-Key": AGENT_KEY})
        check("kill_switch_blocks_money", lambda: (
            _http("POST", f"{ff_base}/api/pie/events/test-money-check",
                  {"amount_paise": 100}, {"X-Agent-Api-Key": AGENT_KEY})[1]
            .get("code") == "MONEY_KILL_SWITCH", "kill switch blocks"))
        _http("POST", f"{ff_base}/api/pie/events/test-kill-switch",
              {"on": False}, {"X-Agent-Api-Key": AGENT_KEY})

        _http("POST", f"{ff_base}/api/pie/events/test-emit",
              {"event_type": "payment_settled", "payload": {**PAYLOAD,
               "tx_id": "h54-cross-2"}, "id": EVENT2_ID},
              {"X-Agent-Api-Key": AGENT_KEY})
        _stop(ff_proc)
        ff_proc = None
        check("ff_down_poller_fails_cleanly", lambda: (
            _poller(root, ff_base, "--once").get("ok") is False,
            "transport failure reported, not hidden"))
        ff_proc = _start(ff_cmd.split(), ROOT.parent / "reddit-clone/backend",
                         _ff_env(root, ff_port))
        check("ff_restart_ready", lambda: _wait_ready(ff_base))
        check("outbox_survived_restart", lambda: (
            _http("GET", f"{ff_base}/api/pie/events",
                  headers={"X-Agent-Api-Key": AGENT_KEY})[1].get("count") == 1,
            "pending event not lost"))
        polled2 = check("poller_after_restart", lambda: _poller(root, ff_base, "--once"))
        check("restart_applied_once", lambda: (
            (polled2 or {}).get("applied") in (0, 1)
            and _sqlite(econ, "SELECT state FROM ff_inbox WHERE event_id=?",
                        (EVENT2_ID,))[0][0] == "applied",
            f"applied={str((polled2 or {}).get('applied'))}"))
        check("restart_no_duplicate_marker", lambda: (
            len(_sqlite(kernel, "SELECT 1 FROM generic_memory WHERE memory_id=?"
                                " AND memory_type='external_events'",
                        (EVENT2_ID,))) == 1, "exactly one marker"))
    finally:
        _stop(ff_proc)
        _stop(pie_proc)
        time.sleep(0.3)
        check("teardown_ports_closed", lambda: (
            not _port_open(ff_port) and not _port_open(pie_port),
            "both ports closed"))

    boundary = rehearsal_map.map()
    result = {
        "schema": "cross_process_rehearsal/1", "started_at": started,
        "finished_at": _now(), "scratch_root": str(root),
        "runtime_s": round(time.perf_counter() - t0, 2),
        "checks": checks,
        "summary": {"checks": len(checks),
                    "passed": sum(1 for c in checks if c["ok"]),
                    "steps_passed": sum(1 for c in checks if c["ok"]),
                    "boundary": boundary["summary"]},
        "boundary": boundary,
    }
    result["ok"] = all(c["ok"] for c in checks)
    out = root / "data" / "rehearsal"
    out.mkdir(parents=True, exist_ok=True)
    (out / "cross_process_result.json").write_text(json.dumps(result, indent=1))
    (out / "boundary_map.json").write_text(json.dumps(boundary, indent=1))
    return result


def render(result: Dict[str, Any]) -> str:
    lines = [f"# Cross-process rehearsal — {'PASS' if result['ok'] else 'FAIL'}",
             "", f"- scratch root: `{result['scratch_root']}`",
             f"- runtime: {result['runtime_s']}s"]
    b = result["summary"]["boundary"]
    lines.append(f"- in-process map: {b['cross_process']}/{b['steps']} steps "
                 f"cross-process, {b['stubbed']} stubbed")
    lines += ["", "| Check | OK | Detail |", "|---|---|---|"]
    for c in result["checks"]:
        lines.append(f"| {c['name']} | {c['ok']} | {c['detail']} |")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="H54 cross-process rehearsal")
    ap.add_argument("--root", required=True)
    ap.add_argument("--ff-cmd", default="node server.js")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not rs.is_scratch(root):
        print(f"REFUSED: {root} is not an explicit scratch directory")
        return 2
    result = run(root, a.ff_cmd)
    if a.publish:
        dest = ROOT / "system_devpt_reports" / "sim_twn"
        (dest / "cross_process_result.json").write_text(json.dumps(result, indent=1))
        (dest / "boundary_map.json").write_text(json.dumps(result["boundary"], indent=1))
    print(json.dumps(result, indent=1) if a.json else render(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
