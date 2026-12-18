"""H79 K3 catch-up saturation: ablation equality, leakage guard, registry.

Pre-registration hash ec5456695aaf9452586f48414c2ead86c3729cef9e03a4259624679d5a2232fb
was recorded before the engine edit (system_devpt_reports/sim_twn/H79_prereg_K3.md).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import productivity  # noqa: E402

REGISTRY = ROOT / "codebase/modules/simulators/popula_dyn/ext/params/registry.json"


def _param_fn(params):
    return lambda name, default=0.0: params.get(name, default)


def _model(**params):
    cfg = {"productivity": {"mechanisms": ["catch_up"],
                            "initial_log_tfp": 0.0}}
    return productivity.Productivity(cfg, _param_fn(params), 1, 1_000_000.0)


def test_registry_entry_is_derived_and_ablation_is_one():
    entries = json.loads(REGISTRY.read_text())["parameters"]
    row = entries["catch_up_saturation"]
    assert row["truth"] == "derived" and row["kind"] == "technology"
    # H79 held-out verdict FAILURE (preregistered G5 falsifier breached):
    # mechanism disabled by default; fitted kappa=0.523025 documented in the
    # handout report, 1.0 is both default and ablation.
    assert row["default"] == 1.0
    assert row["legacy_default"] == 1.0
    assert "0.523025" in row["default_rule"]
    assert 0.0 <= row["range"][0] <= row["default"] <= row["range"][1] <= 1.0


def test_ablation_reproduces_linear_arithmetic_bit_for_bit():
    """kappa=1 must equal the pre-mechanism `log_tfp + absorption*gap` path."""
    m = _model(catch_up_absorption=0.01, catch_up_saturation=1.0)
    expected = m.log_tfp.copy()
    frontier = m.frontier.copy()
    for _ in range(6):
        expected = expected + 0.01 * np.maximum(frontier - expected, 0.0)
        m.step(output=1.0)
        np.testing.assert_array_equal(m.log_tfp, expected)


def test_saturation_slows_catch_up_but_kappa_one_does_not():
    fast = _model(catch_up_absorption=0.01, catch_up_saturation=1.0)
    slow = _model(catch_up_absorption=0.01, catch_up_saturation=0.523025)
    for _ in range(10):
        fast.step(output=1.0)
        slow.step(output=1.0)
    assert (slow.log_tfp < fast.log_tfp).all()
    assert slow.log_tfp[0] > 0.0


def test_saturation_is_inert_without_the_catch_up_mechanism():
    cfg = {"productivity": {"mechanisms": ["learning_by_doing"],
                            "initial_log_tfp": 0.0}}
    a = productivity.Productivity(cfg, _param_fn({"learning_by_doing_rate": 0.1}), 1, 1e6)
    b = productivity.Productivity(cfg, _param_fn({"learning_by_doing_rate": 0.1,
                                                  "catch_up_saturation": 0.1}), 1, 1e6)
    for _ in range(4):
        a.step(output=1.1)
        b.step(output=1.1)
    np.testing.assert_array_equal(a.log_tfp, b.log_tfp)


def _fit_module():
    spec = importlib.util.spec_from_file_location(
        "fit_k3", ROOT / "scripts/sim/engine/fit_k3_saturation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fit_refuses_held_out_rows():
    mod = _fit_module()
    with pytest.raises(ValueError, match="held-out"):
        mod.fit([{"code": "HELD"}], held_out_codes={"HELD"})


def test_fit_uses_train_fold_only_and_stays_inside_the_unit_interval():
    mod = _fit_module()
    train, split = mod.split_panel()
    out = mod.fit(train, held_out_codes=split["test"])
    assert 0.0 < out["kappa"] < 1.0
    assert out["train_n"] == split["n_train"]
    assert not ({r["code"] for r in train} & set(split["test"]))
