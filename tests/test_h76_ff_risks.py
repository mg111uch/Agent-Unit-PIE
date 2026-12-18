"""H76/SEC-01: FireFlow accepted-risk register guard + Brief lines."""
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
from check_ff_accepted_risks import check, summary  # noqa: E402

REG = ROOT / "system_devpt_reports/sim_twn/fireflow_accepted_risks.json"
SNAP = ROOT / "system_devpt_reports/sim_twn/ff_audit_snapshot.json"


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_register_covers_every_advisory():
    reg, snap = _load(REG), _load(SNAP)
    assert check(reg, snap) == []
    s = summary(reg)
    assert s["entries"] == 49
    assert s["by_severity"]["critical"] == 1
    assert s["oldest_expiry"] == "2027-01-14"
    total = sum(len(v["packages"]) for v in snap["projects"].values())
    assert total == 49


def test_only_remaining_critical_is_prod_tar_major_blocked():
    reg = _load(REG)
    crit = [e for e in reg["entries"] if e["severity"] == "critical"]
    assert [(e["project"], e["package"], e["prod"]) for e in crit] == [
        ("backend", "tar", True)]
    assert "sqlite3@6.0.1" in crit[0]["reason"]
    fe_crit = [e for e in reg["entries"]
               if e["project"] == "frontend" and e["severity"] == "critical"]
    assert fe_crit == []


def test_next_postcss_registered_not_unaccounted():
    reg = _load(REG)
    got = {(e["project"], e["package"]) for e in reg["entries"]}
    assert ("frontend", "next") in got and ("frontend", "postcss") in got
    for e in reg["entries"]:
        if e["package"] in ("next", "postcss"):
            assert "Next 16" in e["reason"]


def test_guard_failing_cases():
    reg, snap = _load(REG), _load(SNAP)
    # uncovered advisory
    r2 = copy.deepcopy(reg)
    r2["entries"] = r2["entries"][:-1]
    errs = check(r2, snap)
    assert any("uncovered" in e for e in errs)
    # empty register is RED, never vacuous pass
    assert any("empty" in e for e in check({"entries": []}, snap))
    assert any("no packages" in e for e in check(reg, {"projects": {}}))
    # missing expiry / owner
    r3 = copy.deepcopy(reg)
    r3["entries"][0].pop("expiry")
    r3["entries"][1]["owner"] = ""
    errs = check(r3, snap)
    assert sum("missing" in e for e in errs) == 2
    # severity drift vs snapshot
    r4 = copy.deepcopy(reg)
    r4["entries"][0]["severity"] = "low" if r4["entries"][0]["severity"] != "low" else "high"
    assert any("severity" in e for e in check(r4, snap))


def test_guard_cli_passes_on_repo_files():
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts/dev/check_ff_accepted_risks.py"), "--check"],
        capture_output=True, text=True, cwd=str(ROOT))
    assert out.returncode == 0, out.stdout + out.stderr
    assert "49 entries examined" in out.stdout


def test_brief_shows_audit_and_risks():
    sys.path.insert(0, str(ROOT / "scripts/dev"))
    import state_brief  # noqa: WPS433
    sec = state_brief.sec_security()
    audit = sec["dependency_audit"]["value"]
    assert audit["backend"]["total"] == 26 and audit["frontend"]["total"] == 23
    assert audit["backend_before"]["total"] == 50
    risks = sec["ff_accepted_risks"]["value"]
    assert risks["entries"] == 49
    assert risks["prod_critical"] == ["backend:tar"]
    assert risks["oldest_expiry"] == "2027-01-14"
