"""D_008: absent resources mode resolves to legacy; explicit modes preserved."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.resources import (  # noqa: E402
    EnergySystem, MaterialSystem)


def _params(name, default=None):
    return 1.0 if default is None else default


def _energy(config):
    return EnergySystem(config, _params, 1)


def _materials(config):
    return MaterialSystem(config, _params, 1)


def test_energy_empty_config_defaults_to_legacy():
    assert _energy({}).mode == "legacy"


def test_materials_empty_config_defaults_to_legacy():
    assert _materials({}).mode == "legacy"


def test_empty_resources_block_defaults_to_legacy():
    assert _energy({"resources": {}}).mode == "legacy"
    assert _materials({"resources": {}}).mode == "legacy"


def test_explicit_demand_mode_is_respected():
    assert _energy(
        {"resources": {"energy_mode": "demand"}}).mode == "demand"
    assert _materials(
        {"resources": {"materials_mode": "demand"}}).mode == "demand"


def test_explicit_legacy_mode_is_respected():
    assert _energy(
        {"resources": {"energy_mode": "legacy"}}).mode == "legacy"
    assert _materials(
        {"resources": {"materials_mode": "legacy"}}).mode == "legacy"


def test_partial_block_cross_key_resolution():
    # IMP-D59: shared normalize_mode default applies per-key independently.
    e = _energy({"resources": {"materials_mode": "demand"}})
    m = _materials({"resources": {"materials_mode": "demand"}})
    assert e.mode == "legacy" and m.mode == "demand"
    e2 = _energy({"resources": {"energy_mode": "demand"}})
    m2 = _materials({"resources": {"energy_mode": "demand"}})
    assert e2.mode == "demand" and m2.mode == "legacy"
    # empty-string mode behaves as absent (falsy -> default legacy)
    assert _energy({"resources": {"energy_mode": ""}}).mode == "legacy"
    assert _materials({"resources": {"materials_mode": ""}}).mode == "legacy"


def test_invalid_mode_raises():
    with pytest.raises(ValueError):
        _energy({"resources": {"energy_mode": "free_lunch"}})
    with pytest.raises(ValueError):
        _materials({"resources": {"materials_mode": "free_lunch"}})
