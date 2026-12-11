"""H62 admission guard: dummy non-conforming module fails, conforming passes."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import rules_registry as rr  # noqa: E402


def _data(extra_rules_text=""):
    return {"guards": {"admission_baseline_modules": []},
            "rules": [{"id": "X-01", "text": f"dummy {extra_rules_text}"}]}


def test_live_registry_admission_clean():
    assert rr.admission_violations(ROOT, rr.load_registry()) == []


def test_dummy_module_missing_everything_fails(tmp_path):
    d = tmp_path / "codebase/modules/newmod"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("")
    problems = rr.admission_violations(tmp_path, _data())
    assert any("newmod" in p and "descriptor" in p for p in problems), problems


def test_conforming_dummy_module_passes(tmp_path):
    d = tmp_path / "codebase/modules/newmod"
    d.mkdir(parents=True)
    (tmp_path / "README.md").write_text("# newmod\n")
    desc = {"topic": "newmod_topic", "stamps": True, "units": [],
            "invariant": "tests/test_newmod.py::test_invariant",
            "docs": "README.md"}
    (d / "module.json").write_text(json.dumps(desc))
    (d / "__init__.py").write_text("")
    assert rr.admission_violations(tmp_path, _data("newmod")) == []


def test_long_jobs_without_job_type_fails(tmp_path):
    d = tmp_path / "codebase/modules/newmod"
    d.mkdir(parents=True)
    (tmp_path / "README.md").write_text("# newmod\n")
    desc = {"topic": "t", "stamps": True, "units": [], "long_jobs": True,
            "invariant_exemption": "docs only", "docs": "README.md"}
    (d / "module.json").write_text(json.dumps(desc))
    problems = rr.admission_violations(tmp_path, _data("newmod"))
    assert any("job_type" in p for p in problems), problems


def test_new_simulator_without_descriptor_fails(tmp_path):
    d = tmp_path / "codebase/modules/simulators/newsim"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("")
    problems = rr.admission_violations(tmp_path, _data())
    assert any("simulators/newsim" in p for p in problems), problems


def test_baseline_module_exempt(tmp_path):
    d = tmp_path / "codebase/modules/legacymod"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("")
    data = {"guards": {"admission_baseline_modules": ["legacymod"]}, "rules": []}
    assert rr.admission_violations(tmp_path, data) == []
