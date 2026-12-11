"""H55 P7: executable checks for the top unverified closures.

Statuses are VERIFIED or PARTIAL (honest: external FF static probe, or a known
open decision). No probe may return UNVERIFIED for these eleven items.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT / "codebase"))

import closure_checks as cc  # noqa: E402

TOP11 = ["INT-01", "INT-02", "INT-04", "INT-06", "FIN-01", "FIN-02", "FIN-04",
         "OPS-01", "REV-06", "DBT-02", "DBT-03"]


def test_all_top11_probes_run_and_are_not_unverified():
    out = cc.run_all()
    for item in TOP11:
        assert item in out, item
        assert out[item]["status"] in ("VERIFIED", "PARTIAL"), (item, out[item])
        assert out[item]["evidence"], item
    assert set(TOP11) <= set(out)  # H61 added 15 more probes; TOP11 is a subset


def test_int01_cross_process_is_verified_from_h54_artifact():
    assert cc.int01_cross_process()["status"] == "VERIFIED"


def test_int06_verified_after_h57_stamp_completion():
    res = cc.int06_provenance()
    assert res["status"] == "VERIFIED"  # H57 closed the fiscal_runs stamp gap
    assert "provenance" in res["evidence"]


def test_ops01_partial_while_d1_open():
    res = cc.ops01_ops_story()
    assert "D1=" in res["evidence"]


def test_rev06_partial_by_design_while_d2_open():
    assert cc.rev06_outreach_gate()["status"] == "PARTIAL"


def test_dbt02_dbt03_behavioural():
    assert cc.dbt03_relation_vocab()["status"] == "VERIFIED"
    assert cc.dbt02_live_paths()["status"] in ("VERIFIED", "PARTIAL")


def test_fin04_verified_after_h61_busy_timeout_upgrade():
    res = cc.fin04_sqlite_durability()
    assert res["status"] == "VERIFIED"
    assert "ledger_busy_timeout': True" in res["evidence"]
    assert cc.int04_store_ownership()["status"] == "VERIFIED"
