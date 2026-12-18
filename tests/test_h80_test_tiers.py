"""H80: regression-coverage policy — detector, staleness, restoration."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import check_test_tiers as tiers  # noqa: E402

RESTORED = ["test_h28_demography.py", "test_harness_efficiency.py",
            "test_h32_extensions.py", "test_h26_calibration.py",
            "test_h31_core_v2.py", "test_h24_cities.py"]


def test_restored_six_in_tests_and_slow_marked():
    for name in RESTORED:
        p = ROOT / "tests" / name
        assert p.is_file(), name
        assert not (ROOT / "legacy_project_docs/tests" / name).exists(), name
        assert "pytestmark = pytest.mark.slow" in p.read_text(encoding="utf-8")


def test_restored_file_collects_under_slow():
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q",
         "tests/test_h26_calibration.py", "-m", "slow"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stdout[-500:] + out.stderr[-500:]
    assert "test_h26_calibration.py: 6" in out.stdout


def test_detector_passes_on_real_tree():
    assert tiers.check() == []
    assert tiers.demoted_but_live() == []


def test_detector_negative_control_dummy_live_import(tmp_path):
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "test_dummy_live.py").write_text(
        "from modules.simulators.popula_dyn.ext import aggregate\n\n\n"
        "def test_dummy():\n    assert aggregate is not None\n")
    regs = tiers.load_retirements()
    assert tiers.demoted_but_live(legacy, regs) == ["test_dummy_live.py"]
    empty_regs = tmp_path / "empty.json"
    empty_regs.write_text(json.dumps({"entries": []}))
    errors = tiers.check(legacy_dir=legacy, retirements_path=empty_regs,
                         slow_record={"generated_at": datetime.now(timezone.utc).isoformat()})
    assert any("test_dummy_live.py" in e for e in errors)


def test_retirements_register_complete():
    regs = tiers.load_retirements()
    assert len(regs) == 34
    for name, e in regs.items():
        assert (tiers.LEGACY_DIR / name).is_file(), name
        for f in tiers.REQUIRED_FIELDS:
            assert str(e.get(f) or "").strip(), (name, f)


def test_slow_staleness_red_and_ok():
    now = datetime.now(timezone.utc)
    old = (now - timedelta(days=30)).isoformat()
    fresh = (now - timedelta(days=1)).isoformat()
    assert tiers.slow_status({"generated_at": old}, now=now) == "RED-stale"
    assert tiers.slow_status({"generated_at": fresh}, now=now) == "ok"
    assert tiers.slow_status(None, now=now) == "RED-never-run"
    assert tiers.slow_status({}, now=now) == "RED-never-run"


def test_brief_slow_tier_status_mirrors_guard():
    import state_brief
    now = datetime.now(timezone.utc)
    old = (now - timedelta(days=30)).isoformat()
    st = state_brief._slow_tier_status(
        record={"generated_at": old, "counts": {"passed": 1}}, now=now)
    assert st["status"] == "RED-stale" and st["counts"] == {"passed": 1}
    # record=None means "load from disk" (fresh record above -> ok);
    # an explicit empty record is the never-run case.
    st2 = state_brief._slow_tier_status(record={}, now=now)
    assert st2["status"] == "RED-never-run"
    brief = state_brief.sec_tests()
    assert brief["slow_tier"]["value"]["status"] == "ok"


def test_no_test_deleted_assert_counts_sane():
    # Restoration added only the pytestmark lines (mv preserved content);
    # every restored file still carries real assertions.
    for name in RESTORED:
        text = (ROOT / "tests" / name).read_text(encoding="utf-8")
        assert text.count("assert ") >= 5, name
        assert text.count("def test_") >= 5, name
