"""H74: expectation-pin early warning (pre-gate).

Tests pin literal counts/sets that legitimately change as the system
evolves (closure burndown tuples, brief section lists, partial-probe
sets, UNK/deprecated counts, twin coverage totals). Historically each
such change was discovered only by a failed delta run (H71/H72/H74:
3 reruns). This checker recomputes the LIVE values and diffs them
against the literals currently pinned in tests — in ~seconds, before
any pytest run. Wired into ci_local smoke as "expectation pins".

    conda run -n myenv python scripts/dev/expectation_pins.py [--check]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT))


def _live_burndown() -> tuple[int, int, int]:
    import closure_checks as cc
    out = cc.run_all()
    verified = sum(1 for v in out.values() if v.get("status") == "VERIFIED")
    partial = sum(1 for v in out.values() if v.get("status") == "PARTIAL")
    failed = sum(1 for v in out.values()
                 if v.get("status") in ("FAILED", "RUNNER_FAILED", "unavailable"))
    return verified, partial, failed


def _live_sections() -> set[str]:
    import state_brief as sb
    return {name for name, _ in sb.SECTIONS}


def _live_partial_subset(ids: list[str]) -> set[str]:
    import closure_checks as cc
    out = cc.run_all()
    return {c for c in ids if (out.get(c) or {}).get("status") == "PARTIAL"}


def _live_registry_counts():
    import yaml
    entries = yaml.safe_load(
        (ROOT / "codebase/kernel/capability_registry.yaml").read_text())
    unk = sum(1 for e in entries if e.get("mission_pillars") == ["UNK"])
    deprecated = sum(1 for e in entries if e.get("status") == "DEPRECATED")
    return unk, deprecated


def _live_twin_totals() -> tuple[int, int, int]:
    sys.path.insert(0, str(ROOT / "scripts/sim/twins"))
    import twin_coverage as tc
    table = tc.build_states(ROOT / "data/twins/series")["table"]
    return (table["total_observed"], table["total_placeholder"],
            table["total_missing"])


def _read(rel: str) -> str:
    p = ROOT / rel
    return p.read_text(encoding="utf-8", errors="ignore") if p.is_file() else ""


def check() -> list[dict]:
    """Each row: {pin, file, pinned, live, ok}. Missing regex = skip note."""
    rows = []

    def add(name, file, pinned, live):
        rows.append({"pin": name, "file": file, "pinned": pinned,
                     "live": live, "ok": pinned == live})

    # 1. burndown tuple (test_h71_nonvacuity)
    t = _read("tests/test_h71_nonvacuity.py")
    m = re.search(r'\(b\["verified"\], b\["partial"\], b\["failed"\]\) == '
                  r'\((\d+), (\d+), (\d+)\)', t)
    if m:
        add("burndown_verified_partial_failed", "tests/test_h71_nonvacuity.py",
            tuple(int(x) for x in m.groups()), _live_burndown())
    # 2. brief section names (test_h46_state_brief)
    t = _read("tests/test_h46_state_brief.py")
    m = re.search(r'names == \{([^}]*)\}', t, re.S)
    if m:
        add("brief_sections", "tests/test_h46_state_brief.py",
            set(re.findall(r'"([\w]+)"', m.group(1))), _live_sections())
    # 3. EXPECTED_PARTIAL subset (test_h61_burndown)
    t = _read("tests/test_h61_burndown.py")
    mset = re.search(r'EXPECTED_PARTIAL = \{([^}]*)\}', t)
    mlist = re.search(r'NEW15 = \[([^\]]*)\]', t, re.S)
    if mset and mlist:
        ids = re.findall(r'"([\w-]+)"', mlist.group(1))
        add("h61_partial_subset", "tests/test_h61_burndown.py",
            set(re.findall(r'"([\w-]+)"', mset.group(1))),
            _live_partial_subset(ids))
    # 4. UNK caps + deprecated counts (test_h72_pillars)
    t = _read("tests/test_h72_pillars.py")
    unk_live, dep_live = _live_registry_counts()
    m = re.search(r'len\(unk_caps\) == (\d+)', t)
    if m:
        add("unk_capabilities", "tests/test_h72_pillars.py", int(m.group(1)), unk_live)
    m = re.search(r'len\(deprecated\) == (\d+)', t)
    if m:
        add("deprecated_capabilities", "tests/test_h72_pillars.py",
            int(m.group(1)), dep_live)
    # 5. twin coverage totals (test_h74_twins)
    t = _read("tests/test_h74_twins.py")
    m = re.search(r'total_observed.*== \((\d+), (\d+), (\d+)\)', t, re.S)
    if m:
        add("twin_coverage_totals", "tests/test_h74_twins.py",
            tuple(int(x) for x in m.groups()), _live_twin_totals())
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="exit 1 on any pin mismatch (CI smoke step)")
    ap.parse_args(argv)
    rows = check()
    bad = [r for r in rows if not r["ok"]]
    for r in rows:
        mark = "ok " if r["ok"] else "BAD"
        print(f"[{mark}] {r['pin']}: pinned={r['pinned']} live={r['live']} ({r['file']})")
    print(f"expectation pins: {len(rows) - len(bad)}/{len(rows)} current")
    if bad:
        print("update the pinned literals (with a dated reason comment) "
              "or fix the drift — see H71/H72/H74 precedent")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
