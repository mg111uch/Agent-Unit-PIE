"""H08: mechanism forms, synthetic recovery, validation, codegen, first link."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.store import VaultStore  # noqa: E402
from modules.model_discovery import (  # noqa: E402
    codegen, experiments, fit, mechanisms, validation_lab,
)
from modules.model_discovery.graph import RelationshipGraph  # noqa: E402
from modules.model_discovery.registry import ModelRegistry  # noqa: E402
from modules.simulators.popula_dyn.ext import forms  # noqa: E402


def _rows(n=12, noise=0.0, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.uniform(1.0, 10.0, n)
    z = rng.uniform(2.0, 8.0, n)
    y = 3.0 + 2.0 * x + 0.5 * z + rng.normal(0.0, noise, n)
    return [{"city_id": f"c{i}", "tier": ["tier_1", "tier_2", "tier_3"][i % 3],
             "target": float(y[i]), "features": [float(x[i]), float(z[i])]}
            for i in range(n)]


def _link():
    return fit.LinkSpec("test_link", "y", ("x", "z"), truth="derived")


def test_mechanisms_fit_predict_and_refuse_lagged():
    ds = fit.dataset_from_rows(_link(), _rows(n=20))
    params = mechanisms.fit_form("linear", ds.X, ds.y, tiers=ds.tiers,
                                 tier_effects=False, lam=1e-9)
    pred = mechanisms.predict_form("linear", ds.X, params, tiers=ds.tiers)
    assert fit.metrics(ds.y, pred)["mae"] < 1e-6
    with pytest.raises(mechanisms.NotApplicable):
        mechanisms.fit_form("lagged", ds.X, ds.y)
    with pytest.raises(mechanisms.NotApplicable):
        mechanisms.fit_form("log_log", [[-1.0, 2.0]], [1.0])


def test_stlsq_drops_irrelevant_terms_and_families_are_reported():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(80, 3))
    y = 2.0 + 3.0 * X[:, 0] - 1.0 * X[:, 2]
    fit_sparse = fit.stlsq(X, y, threshold=0.2)
    assert fit_sparse["active"] == [0, 2]
    report = fit.fit_link(fit.dataset_from_rows(_link(), _rows(n=12)))
    assert report["families"]["linear"] == "available"
    assert "random_forest" in report["families"]
    assert any(r["family"] == "system_dynamics_reference"
               for r in report["reference_candidates"])


def test_synthetic_recovery_power_law():
    report = experiments.synthetic_recovery()
    assert report["recovered"] is True
    assert report["form"] == "log_log"
    assert report["relative_errors"]["b1"] <= report["tolerance"]
    assert report["relative_errors"]["b2"] <= report["tolerance"] * 1.5
    assert report["fit_metrics"]["mape"] < 0.05
    assert report["bic_selected_form"] == "log_log"


def test_validation_lab_loco_and_thin_data_refusal():
    ds = fit.dataset_from_rows(_link(), _rows(n=20, noise=0.01))
    ok = validation_lab.loco(ds, "linear", min_cities=4)
    assert ok["status"] == "ok" and ok["mae"] is not None
    assert ok["n_cities"] == 20
    thin = fit.dataset_from_rows(_link(), _rows(n=2))
    refused = validation_lab.loco(thin, "linear", min_cities=4)
    assert refused["status"] == "refused" and "at least 4" in refused["reason"]
    noise = validation_lab.noise_sensitivity(ds, "linear", repeats=3, seed=1)
    assert noise["status"] == "ok" and noise["repeats"] == 3
    assert validation_lab.falsification_status(ds)["status"] == "not_applicable"


def test_codegen_is_deterministic_and_refuses_overwrite(tmp_path):
    kwargs = dict(link_id="test_link", form="linear",
                  params={"b0": 1.0, "b1": 2.0, "b2": 3.0},
                  features=("x", "z"),
                  metadata={"truth_tier": "derived", "source_rows": ["c0"],
                            "fit_error": {"in_sample_mae": 0.1},
                            "manifest_version": "v0.1.0",
                            "assumptions": ["test"]},
                  defaults={"x": 1.0, "z": 2.0},
                  generated_dir=tmp_path)
    first = codegen.emit(**kwargs)
    assert first["written"] and Path(first["path"]).is_file()
    content = Path(first["path"]).read_text()
    second = codegen.emit(**kwargs)
    assert second["written"] is False and second["identical"] is True
    assert Path(second["path"]).read_text() == content
    with pytest.raises(codegen.CodegenError):
        codegen.emit(**{**kwargs, "params": {"b0": 9.0, "b1": 2.0, "b2": 3.0}})
    assert codegen.next_version("test_link", tmp_path) == "v2"


def test_generated_module_and_forms_registry(tmp_path):
    out = codegen.emit("forms_link", "linear",
                       {"b0": 1.0, "b1": 2.0, "b2": 3.0},
                       features=("x", "z"), metadata={},
                       defaults={"z": 2.0}, generated_dir=tmp_path)
    module = codegen.load_generated(out["path"])
    assert float(module.apply(4.0, 2.0)) == 15.0
    name = "test_generated_forms_link"
    codegen.register_with_forms(name, out["path"], overwrite=True)
    assert name in forms.available()
    assert float(forms.apply(name, 4.0, z=2.0)) == 15.0


def _fit_links_module():
    spec = importlib.util.spec_from_file_location("fit_links_h08",
                                                  ROOT / "scripts" / "sim" / "discovery" / "fit_links.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_first_link_report_registers_candidate_without_promotion(tmp_path):
    store = VaultStore(ROOT / "data" / "vault")
    dataset = fit.load_dataset(store, fit.FIRST_LINK)
    assert dataset.coverage["cities_with_rows"] == 2
    assert dataset.coverage["missing"]["target"] >= 1

    report = fit.fit_link(dataset)
    report = validation_lab.select(report, dataset, min_cities=4)
    assert report["winner"] is not None
    assert report["validation_status"] == "exploratory_insufficient_cities"
    assert report["falsification"]["status"] == "not_applicable"

    module = _fit_links_module()
    result = module.run(store, fit.FIRST_LINK,
                        generated_dir=tmp_path / "generated",
                        discovery_root=tmp_path / "discovery")
    assert result["candidate_status"] == "candidate"
    registry = ModelRegistry(root=tmp_path / "discovery")
    assert registry.record("firms_per_1000", "v1")["status"] == "candidate"
    assert registry.current("firms_per_1000") is None
    graph = RelationshipGraph(root=tmp_path / "discovery")
    edges = graph.edges(target="firms_per_1000")
    assert edges and all(e["kind"] == "correlational" for e in edges)
    assert graph.node("firms_per_1000") is not None
    generated = list((tmp_path / "generated").glob("firms_per_1000_v1.py"))
    assert len(generated) == 1
    assert "HEADER" in generated[0].read_text()


def test_experiment_hooks_are_explicit():
    assert experiments.historical_backtest_hook(period=2020)["status"] == "hook_only"
    assert experiments.scenario_simulation_hook()["status"] == "hook_only"
    called = {}

    def engine(params):
        called.update(params)
        return {"population": 1.0}

    result = experiments.scenario_simulation_hook({"rate": 0.1}, engine=engine)
    assert result["status"] == "ok" and called == {"rate": 0.1}
