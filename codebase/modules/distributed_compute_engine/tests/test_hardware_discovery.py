"""Tests for hardware discovery, resource threshold and config loading."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ENGINE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE_ROOT))

from node_agent import hardware_discovery as hd  # noqa: E402
from node_agent import resource_monitor as rm  # noqa: E402
from node_agent.config import ConfigError, load_config, read_token  # noqa: E402

MEMINFO = """MemTotal:        1024000 kB
MemFree:          512000 kB
MemAvailable:     400000 kB
Buffers:           10000 kB
"""


def test_parse_meminfo_synthetic():
    assert hd.parse_meminfo(MEMINFO) == (1000, 390)


def test_parse_meminfo_missing_available():
    assert hd.parse_meminfo("MemTotal: 2048000 kB\n") == (2000, 0)


def test_parse_meminfo_garbage_degrades():
    assert hd.parse_meminfo("") == (0, 0)
    assert hd.parse_meminfo("MemTotal: not-a-number kB\nMemAvailable: ?") == (0, 0)


def test_read_meminfo_missing_path(tmp_path):
    assert hd.read_meminfo(str(tmp_path / "absent")) == (0, 0)


def test_parse_loadavg():
    assert hd.parse_loadavg("0.50 0.25 0.10 1/100 1234") == (0.5, 0.25, 0.1)
    assert hd.parse_loadavg("bad") is None


def test_discover_shape():
    info = hd.discover()
    for key in ("hostname", "platform", "architecture", "cpu_cores",
                "ram_total_mb", "ram_available_mb", "load_avg", "worker_version"):
        assert key in info
    assert info["cpu_cores"] >= 0
    assert info["ram_total_mb"] >= 0 and info["ram_available_mb"] >= 0


@pytest.mark.parametrize("available,expected", [(64, True), (127, True), (128, False), (512, False)])
def test_resource_threshold_decision(available, expected):
    assert rm.below_threshold(128, available=available) is expected


def test_resource_threshold_zero_disables():
    assert rm.below_threshold(0, available=0) is False


def _write_config(tmp_path: Path, token_path: Path, **overrides) -> Path:
    doc = {
        "node_id": "pie-dce-test",
        "coordinator_url": "http://127.0.0.1:8787",
        "node_token_file": str(token_path),
        "heartbeat_seconds": 15,
        "poll_seconds": 3,
        "max_concurrent_jobs": 1,
        "min_available_memory_mb": 128,
        "capabilities": ["cpu_compute", "prime_count"],
    }
    doc.update(overrides)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(doc))
    return path


def test_config_rejects_missing_token_file_without_leaking(tmp_path):
    cfg = _write_config(tmp_path, tmp_path / "absent-token")
    with pytest.raises(ConfigError) as excinfo:
        load_config(str(cfg))
    assert "node_token_file not found" in str(excinfo.value)
    assert "SECRET" not in str(excinfo.value)


def test_config_valid_and_summary_has_no_token(tmp_path):
    token = tmp_path / "node-token"
    token.write_text("super-secret-token-value\n")
    cfg = load_config(str(_write_config(tmp_path, token)))
    assert cfg.node_id == "pie-dce-test"
    assert cfg.max_concurrent_jobs == 1
    summary = json.dumps(cfg.summary())
    assert "super-secret-token-value" not in summary
    assert str(token) in summary


def test_read_token_empty_file(tmp_path):
    token = tmp_path / "node-token"
    token.write_text("   \n")
    with pytest.raises(ConfigError):
        read_token(str(token))
