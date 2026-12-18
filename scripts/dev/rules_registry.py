#!/usr/bin/env python3
"""H55 policy-as-code: rules registry validation + closure verification.

    conda run -n myenv python scripts/dev/rules_registry.py --check
    conda run -n myenv python scripts/dev/rules_registry.py --write-doc

Curated source: system_devpt_reports/sim_twn/rules_registry.json.
Generated doc:  system_devpt_reports/sim_twn/rules_registry.md (do not hand-edit).

Status derivation: manual -> MANUAL; probe -> PARTIAL (artifact present);
test/guard/import-contract -> ENFORCED when the artifact exists, else BROKEN.
Closed S1/S2 register items without a named check are flagged
UNVERIFIED CLOSURE (reported, not a check failure). Import contracts are run
with the pinned Import Linter (.importlinter); they cannot see HTTP/SQL
strings or dynamic imports — tests/test_integration_contract.py covers those.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "system_devpt_reports/sim_twn/rules_registry.json"
REGISTER = ROOT / "system_devpt_reports/03_loopholes_and_suggestions.md"
DOC_OUT = ROOT / "system_devpt_reports/sim_twn/rules_registry.md"
RULE_FIELDS = ("id", "text", "source", "cls", "severity", "enforcement", "artifact", "verify")
ENFORCEMENT = {"test", "guard", "import-contract", "probe", "manual"}
CLASSES = {"boundary", "data-integrity", "money", "outreach", "evidence-tier", "process", "doc"}
OWNER_COLS = {"unit_id", "owner_id", "owner_unit", "city_id"}


def load_registry(path: Path = REGISTRY) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def artifact_ok(rule: dict, root: Path = ROOT) -> bool:
    art = str(rule.get("artifact", ""))
    if art.startswith("closure_checks:"):
        return (root / "scripts/dev/closure_checks.py").exists()
    return bool(art) and (root / art).exists()


def derive_status(rule: dict, root: Path = ROOT) -> str:
    enf = rule.get("enforcement", "")
    if enf == "manual":
        return "MANUAL"
    if not artifact_ok(rule, root):
        return "BROKEN"
    return "PARTIAL" if enf == "probe" else "ENFORCED"


def validate(data: dict, root: Path = ROOT) -> list:
    problems, seen = [], set()
    for rule in data.get("rules", []):
        rid = rule.get("id", "?")
        for f in RULE_FIELDS:
            if not str(rule.get(f, "")).strip():
                problems.append(f"{rid}: missing field {f}")
        if rid in seen:
            problems.append(f"{rid}: duplicate rule id")
        seen.add(rid)
        if rule.get("enforcement") not in ENFORCEMENT:
            problems.append(f"{rid}: bad enforcement {rule.get('enforcement')!r}")
        if rule.get("cls") not in CLASSES:
            problems.append(f"{rid}: bad class {rule.get('cls')!r}")
        if rule.get("severity") not in ("S1", "S2", "S3"):
            problems.append(f"{rid}: bad severity {rule.get('severity')!r}")
        if derive_status(rule, root) == "BROKEN":
            problems.append(f"{rid}: artifact missing: {rule.get('artifact')}")
    for inv in data.get("invariants") or []:
        for f in ("machine", "target", "rules", "file"):
            if not inv.get(f):
                problems.append(f"invariant {inv.get('machine', '?')}: missing {f}")
        if inv.get("file") and not (root / inv["file"]).exists():
            problems.append(f"invariant {inv.get('machine')}: file missing {inv['file']}")
        for rid in inv.get("rules") or []:
            if rid not in seen:
                problems.append(f"invariant {inv.get('machine')}: unknown rule {rid}")
    for item, entry in (data.get("closures") or {}).items():
        if not str(entry.get("check_id", "")).strip() or not str(entry.get("probe", "")).strip():
            problems.append(f"{item}: closure entry needs check_id + probe")
    dep = data.get("dependency") or {}
    for f in ("package", "version", "licence"):
        if not dep.get(f):
            problems.append(f"dependency: missing {f}")
    return problems


# --- closure verification ----------------------------------------------------

def parse_done(text: str) -> list:
    out = []
    for m in re.finditer(r"\*\*([A-Z]+-\d+)\s*·\s*(S[123])\b(.*?)(?=\n\*\*[A-Z]+-\d+\s*·|\n## |\Z)", text, re.S):
        if "✅" in m.group(3) or "(Closed" in m.group(3):  # OPS-01 closed-note style
            out.append({"id": m.group(1), "severity": m.group(2)})
    return out


def closure_report(data: dict, root: Path = ROOT, register_text: str | None = None,
                   with_probes: bool = True) -> list:
    text = register_text if register_text is not None else REGISTER.read_text(encoding="utf-8")
    probes = {}
    if with_probes:
        try:
            sys.path.insert(0, str(root / "scripts" / "dev"))
            import closure_checks
            probes = closure_checks.run_all()
        except Exception:
            probes = {}
    rows = []
    for item in parse_done(text):
        if item["severity"] not in ("S1", "S2"):
            continue
        entry = (data.get("closures") or {}).get(item["id"])
        if entry:
            probe_name = entry.get("probe", "")
            res = probes.get(item["id"]) or {}
            # H71: a runner that produced nothing is RUNNER_FAILED (red),
            # never a silent "unavailable" that reads as neutral.
            if with_probes and not probes:
                status = "RUNNER_FAILED"
            else:
                status = res.get("status", "unavailable")
            rows.append({**item, "closure_status": "CHECKED", "check_id": entry.get("check_id"),
                         "probe": probe_name, "probe_status": status,
                         "evidence": res.get("evidence", entry.get("evidence", "")),
                         "evidence_count": res.get("evidence_count")})
        else:
            rows.append({**item, "closure_status": "UNVERIFIED CLOSURE",
                         "check_id": None, "probe": None, "probe_status": None,
                         "evidence": ""})
    return rows


# --- guards (convention-only rules made executable) --------------------------

def descriptor_violations(sim_root: Path, allowlist=()) -> list:
    bad = []
    allow = set(allowlist or ())
    if not sim_root.exists():
        return [f"simulator root missing: {sim_root}"]
    for d in sorted(sim_root.iterdir()):
        if not d.is_dir() or d.name == "__pycache__" or d.name in allow:
            continue
        if any(f.suffix == ".py" for f in d.rglob("*.py")) and not (d / "module.json").exists():
            bad.append(d.name)
    return bad


def admission_violations(root: Path = ROOT, data: dict | None = None) -> list:
    """H62/D13-C module-admission guard: modules added after the recorded
    baseline must carry a descriptor declaring topic/capability, stamps,
    units, an invariant (or explicit exemption), a job type when long-running,
    and a docs pointer; plus a rules-registry mention. Baseline modules are
    exempt (legacy), listed in guards.admission_baseline_modules."""
    data = data if data is not None else load_registry(root / "system_devpt_reports/sim_twn/rules_registry.json")
    guards = data.get("guards") or {}
    baseline = set(guards.get("admission_baseline_modules") or [])
    blob = json.dumps(data)
    problems = []
    mods_root = root / "codebase/modules"
    if not mods_root.exists():
        return [f"modules root missing: {mods_root}"]
    candidates = []  # (slug, descriptor_path)
    for d in sorted(mods_root.iterdir()):
        if not d.is_dir() or d.name == "__pycache__":
            continue
        if d.name == "simulators":
            for s in sorted(d.iterdir()):
                if s.is_dir() and s.name != "__pycache__" \
                        and f"simulators/{s.name}" not in baseline:
                    candidates.append((f"simulators/{s.name}", s / "module.json"))
            continue
        if d.name not in baseline:
            candidates.append((d.name, d / "module.json"))
    for slug, desc_path in candidates:
        tag = f"admission[{slug}]"
        if not desc_path.exists():
            problems.append(f"{tag}: missing descriptor module.json")
            continue
        try:
            desc = json.loads(desc_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{tag}: descriptor unreadable: {e}")
            continue
        if not (desc.get("topic") or desc.get("capabilities")):
            problems.append(f"{tag}: descriptor lacks topic/capabilities (capability entry)")
        if slug.split("/")[-1] not in blob and not desc.get("rules"):
            problems.append(f"{tag}: no rules-registry mention and no descriptor rules links")
        if desc.get("stamps") is not True:
            problems.append(f"{tag}: descriptor must declare stamps=true")
        if "units" not in desc:
            problems.append(f"{tag}: descriptor must declare units (list, may be empty)")
        if not (desc.get("invariant") or desc.get("invariant_exemption")):
            problems.append(f"{tag}: invariant or invariant_exemption required")
        if desc.get("long_jobs") and not desc.get("job_type"):
            problems.append(f"{tag}: long_jobs=true requires job_type")
        docs_ok = bool(desc.get("docs") and (root / str(desc["docs"])).exists()) or \
            bool((desc.get("task_source") or {}).get("file")
                 and (root / str(desc["task_source"]["file"])).exists())
        if not docs_ok:
            problems.append(f"{tag}: docs pointer missing/not on disk")
    return problems


REQUIRED_DESCRIPTOR_FIELDS = ("name", "purpose", "class", "mission_level",
                              "pillars", "entrypoints", "stores", "tests",
                              "owner", "last_verified", "docs")
_DESCRIPTOR_CLASSES = {"CORE", "SUPPORT-TOOL", "PARKED", "SEPARATE-VENTURE"}


def descriptor_gaps(desc: dict, root: Path = ROOT) -> list:
    """H69 mission-descriptor completeness gaps for one module descriptor."""
    gaps = []
    for f in REQUIRED_DESCRIPTOR_FIELDS:
        if not desc.get(f):
            gaps.append(f"missing {f}")
    if desc.get("class") and desc["class"] not in _DESCRIPTOR_CLASSES:
        gaps.append(f"class '{desc['class']}' not in {sorted(_DESCRIPTOR_CLASSES)}")
    if desc.get("docs") and not (root / str(desc["docs"])).exists():
        gaps.append("docs pointer not on disk")
    if desc.get("stamps") is not True:
        gaps.append("stamps not declared true")
    if not desc.get("units"):
        gaps.append("units undeclared (empty)")
    if not desc.get("invariant"):
        gaps.append("invariant (exemption only)" if desc.get("invariant_exemption")
                    else "invariant or exemption")
    return gaps


def grandfather_gaps(root: Path = ROOT, data: dict | None = None) -> dict:
    """H69: per-baseline-module descriptor gaps (shown, never failing CI).
    New (non-baseline) modules are gated by admission_violations instead."""
    data = data if data is not None else load_registry(root / "system_devpt_reports/sim_twn/rules_registry.json")
    baseline = (data.get("guards") or {}).get("admission_baseline_modules") or []
    out = {}
    for slug in baseline:
        path = root / "codebase/modules" / slug / "module.json"
        if not path.exists():
            out[slug] = ["missing descriptor"]
            continue
        try:
            desc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            out[slug] = [f"unreadable descriptor: {e}"]
            continue
        gaps = descriptor_gaps(desc, root)
        if gaps:
            out[slug] = gaps
    return out


def unit_detector(db_path: Path) -> list:
    """Ledger-like tables (economy.db) with no owning-Unit/city column."""
    if not Path(db_path).exists():
        return [f"economy.db missing: {db_path}"]
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        flagged = []
        for t in tables:
            if t == "units":
                continue
            cols = {r[1] for r in con.execute(f"PRAGMA table_info({t})")}
            if not (cols & OWNER_COLS):
                flagged.append(t)
        return sorted(flagged)
    finally:
        con.close()


# --- import cycles (AST SCC, package __init__ nodes excluded) ----------------

def _modname(f: Path) -> str | None:
    if f.name == "__init__.py":
        return None
    rel = f.relative_to(ROOT / "codebase").with_suffix("")
    return ".".join(rel.parts)


_GRAPH_CACHE: dict = {}


def _tree_fingerprint(roots) -> str:
    h = hashlib.sha256()
    for r in roots:
        base = Path(r) if Path(r).is_absolute() else ROOT / r
        if not base.exists():
            continue
        for f in sorted(base.rglob("*.py")):
            if "__pycache__" in f.parts:
                continue
            st = f.stat()
            h.update(f"{f}:{st.st_size}:{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


def build_graph(roots=("codebase/modules", "codebase/kernel", "codebase/agent_core/tools")) -> tuple:
    """AST import graph {module: {targets}} over roots (H62: extracted from
    find_cycles; mtime-cached — callers must not mutate the returned graph)."""
    key = repr(roots) + ":" + _tree_fingerprint(roots)
    if key in _GRAPH_CACHE:
        return _GRAPH_CACHE[key]
    mods, graph = {}, {}
    for r in roots:
        for f in (ROOT / r).rglob("*.py"):
            if "__pycache__" in f.parts:
                continue
            name = _modname(f)
            if name:
                mods[name] = f
                graph[name] = set()
    for name, f in mods.items():
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            targets = []
            if isinstance(n, ast.Import):
                targets = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                if n.level and n.module:
                    parts = name.split(".")[: -(n.level)] if n.level < len(name.split(".")) else []
                    targets = [".".join(parts + [n.module])] if parts else []
                elif n.module:
                    targets = [n.module]
            for t in targets:
                cand = t
                while cand and cand not in graph:
                    cand = cand.rsplit(".", 1)[0] if "." in cand else ""
                if cand and cand != name:
                    graph[name].add(cand)
    _GRAPH_CACHE.clear()
    _GRAPH_CACHE[key] = (mods, graph)
    return mods, graph


def _sccs(graph) -> list:
    index, low, onstack, stack, sccs, counter = {}, {}, set(), [], [], [0]

    def visit(start):
        work = [(start, iter(sorted(graph.get(start, []))))]
        index[start] = low[start] = counter[0]; counter[0] += 1
        stack.append(start); onstack.add(start)
        while work:
            node, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter[0]; counter[0] += 1
                    stack.append(w); onstack.add(w)
                    work.append((w, iter(sorted(graph.get(w, []))))); advanced = True; break
                if w in onstack:
                    low[node] = min(low[node], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                p = work[-1][0]; low[p] = min(low[p], low[node])
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop(); onstack.discard(w); comp.append(w)
                    if w == node:
                        break
                if len(comp) > 1:
                    sccs.append(sorted(comp))

    for v in sorted(graph):
        if v not in index:
            visit(v)
    return sorted(sccs)


def find_cycles(roots=("codebase/modules", "codebase/kernel", "codebase/agent_core/tools")) -> list:
    _mods, graph = build_graph(roots)
    return _sccs(graph)


def architecture_ratchet(data: dict, roots=("codebase/modules", "codebase/kernel",
                                           "codebase/agent_core/tools")) -> dict:
    """H62 cycle ratchet: fail on any NEW intra-SCC edge or new/grown SCC vs
    the registry baseline. Shrinking (edges/SCCs disappearing) is allowed and
    reported; record the shrink by updating architecture_baseline in the
    same change (see H62 §4.4)."""
    baseline = data.get("architecture_baseline") or {}
    _mods, graph = build_graph(roots)
    sccs = _sccs(graph)
    intra = sorted(f"{a}->{b}" for comp in sccs for a in comp
                   for b in graph.get(a, ()) if b in set(comp))
    base_sccs = [sorted(c) for c in baseline.get("sccs") or []]
    base_edges = set(baseline.get("intra_edges") or [])
    problems = []
    for c in sccs:
        if c not in base_sccs and not any(set(c) <= set(b) for b in base_sccs):
            problems.append(f"architecture ratchet: new/grown SCC {c}")
    for e in intra:
        if e not in base_edges:
            problems.append(f"architecture ratchet: new intra-SCC edge {e}")
    return {"problems": problems, "sccs": sccs, "intra_edges": intra,
            "shrunk_edges": sorted(base_edges - set(intra)),
            "baseline_sccs": len(base_sccs)}


def run_import_contracts(root: Path = ROOT) -> tuple:
    sibling = Path(sys.executable).parent / "lint-imports"
    exe = str(sibling) if sibling.exists() else shutil.which("lint-imports")
    if not exe:
        return 127, "lint-imports not found (install import-linter==2.17; see requirements-dev.txt)"
    cmd = [exe]
    env = dict(os.environ, PYTHONPATH=str(root / "codebase") +
               ((os.pathsep + os.environ["PYTHONPATH"]) if os.environ.get("PYTHONPATH") else ""))
    try:
        p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, env=env, timeout=300)
        tail = "\n".join(((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-8:])
        return p.returncode, tail
    except (OSError, subprocess.SubprocessError) as e:
        return 127, f"{type(e).__name__}: {e}"


# --- summary / check / doc ---------------------------------------------------

def summarize(data: dict, root: Path = ROOT, with_probes: bool = True,
              with_cycles: bool = True) -> dict:
    rules = [{**r, "status": derive_status(r, root)} for r in data.get("rules", [])]
    closures = closure_report(data, root, with_probes=with_probes)
    guards = data.get("guards") or {}
    desc_bad = descriptor_violations(root / "codebase/modules/simulators",
                                     guards.get("descriptor_allowlist"))
    unit_flagged = unit_detector(root / "data/economy.db")
    unit_new = sorted(set(unit_flagged) - set(guards.get("unit_baseline_tables") or []))
    return {
        "rules_total": len(rules),
        "rules_by_status": {s: sum(1 for r in rules if r["status"] == s)
                            for s in ("ENFORCED", "PARTIAL", "MANUAL", "BROKEN")},
        "rules_by_enforcement": {e: sum(1 for r in rules if r["enforcement"] == e)
                                 for e in sorted(ENFORCEMENT)},
        "rules": rules,
        "closures_s1_s2_total": len(closures),
        "closures_checked": sum(1 for c in closures if c["closure_status"] == "CHECKED"),
        "closures_unverified": [c["id"] for c in closures if c["closure_status"] != "CHECKED"],
        "closures": closures,
        "guard_descriptor_violations": desc_bad,
        "guard_unit_flagged": unit_flagged,
        "guard_unit_new": unit_new,
        "admission_violations": admission_violations(root, data),
        "grandfather_gaps": grandfather_gaps(root, data),
        "cycles": find_cycles() if with_cycles else [],
        "dependency": data.get("dependency") or {},
        "invariants": data.get("invariants") or [],
    }


def meta_guard(data: dict, root: Path = ROOT, run_collect: bool = True) -> list:
    """H61 meta-guard: every rule's enforcing artifact exists AND runs
    (tests collect in one pytest invocation; other .py artifacts compile;
    .json artifacts parse), and the rule index matches active+retired ids
    (a rule deleted without a retirement record drifts the index)."""
    problems = []
    active = [r.get("id", "?") for r in data.get("rules") or []]
    retired = data.get("retired_rules") or []
    retired_ids = []
    for ret in retired:
        rid = ret.get("id", "?")
        retired_ids.append(rid)
        for f in ("reason", "retired_at"):
            if not str(ret.get(f, "")).strip():
                problems.append(f"retired rule {rid}: missing {f}")
        if rid in active:
            problems.append(f"retired rule {rid}: still active")
    idx = data.get("rule_index")
    if idx is not None and sorted(idx) != sorted(active + retired_ids):
        problems.append(f"rule_index drift: index={sorted(idx)} active+retired="
                        f"{sorted(active + retired_ids)} (deletion needs retirement)")
    test_paths = []
    for r in data.get("rules") or []:
        # H71 non-vacuity (SD-043): every non-manual rule declares what its
        # enforcer examines (evidence_metric) and the minimum count that
        # must actually be examined (min_evidence). Deleting either fails.
        if r.get("enforcement") != "manual":
            if not str(r.get("evidence_metric", "")).strip():
                problems.append(f"{r.get('id')}: missing evidence_metric "
                                f"(H71 non-vacuity)")
            _me = r.get("min_evidence")
            if not isinstance(_me, int) or isinstance(_me, bool) or _me < 0:
                problems.append(f"{r.get('id')}: missing/invalid min_evidence "
                                f"(H71 non-vacuity)")
        art = str(r.get("artifact", ""))
        if art.startswith("closure_checks:"):
            continue
        p = root / art
        if not p.exists():
            problems.append(f"{r.get('id')}: meta-guard artifact missing {art}")
        elif art.startswith("tests/") and art.endswith(".py"):
            test_paths.append(art)
        elif art.endswith(".py"):
            try:
                compile(p.read_text(encoding="utf-8", errors="ignore"), str(p), "exec")
            except (SyntaxError, OSError) as e:
                problems.append(f"{r.get('id')}: artifact does not compile {art}: {e}")
        elif art.endswith(".json"):
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                problems.append(f"{r.get('id')}: artifact JSON invalid {art}: {e}")
    if run_collect and test_paths:
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q", *test_paths],
                cwd=root, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0:
                tail = ((proc.stdout or "") + (proc.stderr or "")).strip()[-400:]
                problems.append(f"meta-guard collect failed rc={proc.returncode}: {tail}")
        except (OSError, subprocess.SubprocessError) as e:
            problems.append(f"meta-guard collect failed: {type(e).__name__}: {e}")
    return problems


def check_all(root: Path = ROOT, run_imports: bool = True) -> dict:
    data = load_registry(root / "system_devpt_reports/sim_twn/rules_registry.json")
    problems = validate(data, root)
    summ = summarize(data, root, with_probes=True, with_cycles=True)
    if summ["guard_descriptor_violations"]:
        problems.append(f"descriptor guard: {summ['guard_descriptor_violations']}")
    if summ["guard_unit_new"]:
        problems.append(f"unit-tag guard new tables: {summ['guard_unit_new']}")
    if summ.get("admission_violations"):
        problems.append(f"module admission guard: {summ['admission_violations']}")
    rc, tail = (run_import_contracts(root) if run_imports else (0, "skipped"))
    summ["import_contracts_rc"] = rc
    summ["import_contracts_tail"] = tail
    if rc != 0:
        problems.append(f"import contracts rc={rc}: {tail[-300:]}")
    summ["architecture"] = architecture_ratchet(data)
    problems += summ["architecture"]["problems"]
    summ["meta_guard"] = meta_guard(data, root, run_collect=run_imports)
    problems += [m for m in summ["meta_guard"] if "artifact missing" not in m]
    summ["problems"] = problems
    return summ


def render_doc(summ: dict, data: dict) -> str:
    L = ["# Rules Registry (H55) — generated, do not hand-edit", "",
         f"> Curated source: `rules_registry.json` · generator: `scripts/dev/rules_registry.py --write-doc`",
         f"> Rules: {summ['rules_total']} · by status {summ['rules_by_status']} · "
         f"by enforcement {summ['rules_by_enforcement']}", "",
         "## Dependency", "",
         f"- Import Linter {summ['dependency'].get('version')} ({summ['dependency'].get('licence')}), "
         f"grimp {summ['dependency'].get('grimp_version')}; Python {summ['dependency'].get('python')}. "
         "Pin recorded in `requirements-dev.txt`.", "",
         "## Import contracts (Import Linter, `.importlinter`)", "",
         "4 forbidden contracts KEPT (see CI step). Exception, justified: SIM ext "
         "`governance.actions` may import `modules.economy.pie_protocol` (CONTRACT §2 "
         "proposal path); economy ledger writers, stock store and agent_core remain forbidden.",
         "Import contracts **cannot see**: HTTP/SQL strings, dynamic `__import__`/importlib, "
         "subprocess calls. `tests/test_integration_contract.py` (static string/SQL scan) is retained for those.", "",
         "## Rules", "", "| ID | Sev | Class | Enforcement | Status | Artifact |", "|---|---|---|---|---|---|"]
    for r in summ["rules"]:
        L.append(f"| {r['id']} | {r['severity']} | {r['cls']} | {r['enforcement']} | {r['status']} | `{r['artifact']}` |")
    L += ["", "## Closure verification (closed S1/S2 register items)", "",
          f"- S1/S2 closed total: {summ['closures_s1_s2_total']} · with named check: {summ['closures_checked']} · "
          f"UNVERIFIED CLOSURE: {len(summ['closures_unverified'])}", "",
          "| Item | Sev | Check | Probe status | Evidence |", "|---|---|---|---|---|"]
    for c in summ["closures"]:
        ev = str(c.get("evidence") or "").replace("|", "\\|")[:160]
        L.append(f"| {c['id']} | {c['severity']} | {c.get('check_id') or '**UNVERIFIED CLOSURE**'} | {c.get('probe_status') or '—'} | {ev} |")
    L += ["", "## Guards", "",
          f"- Module descriptor: violations {summ['guard_descriptor_violations'] or 'none'}.",
          f"- Owning-Unit tag detector (economy.db): flagged {summ['guard_unit_flagged']}; "
          f"new beyond baseline {summ['guard_unit_new'] or 'none'} (baseline = pre-H55 debt, ratchet only).",
          "- Closed-without-check detector: closure table above (UNVERIFIED rows).",
          f"- Module admission (H62): {summ.get('admission_violations') or 'clean'} — "
          "post-baseline modules need descriptor/stamps/units/invariant-or-exemption/job-type/docs.",
          f"- Architecture ratchet (H62): {summ.get('architecture', {}).get('problems') or 'clean'} — "
          f"baseline SCCs {summ.get('architecture', {}).get('baseline_sccs')}; new cycles/edges fail.",
          f"- Meta-guard (H61): {summ.get('meta_guard') or 'clean'} — artifacts exist, "
          "test artifacts collect, rule_index = active + retired (deletion needs retirement).", "",
          "## Stateful invariants (H56)", "",
          "| Machine | Target | Rules | File |", "|---|---|---|---|"]
    for inv in summ.get("invariants") or []:
        L.append(f"| {inv['machine']} | {inv['target']} | {', '.join(inv['rules'])} | `{inv['file']}` |")
    if not summ.get("invariants"):
        L.append("| — | none registered | — | — |")
    L += ["",
          "## Import cycles (AST SCC, package __init__ excluded; report only)", ""]
    if summ["cycles"]:
        for cyc in summ["cycles"]:
            L.append(f"- {' -> '.join(cyc)}")
    else:
        L.append("- none found")
    L += ["", "Known cycle of record: `modules.argu_god.engine.debate` imports "
          "`agent_core.tools.question_ops._pending` (F12-13); static SCC sees the "
          "one-way edge, the runtime blocker was import-order — reported, not refactored (H55 scope).",
          "Kernel SCCs above include the documented kernel/memory/persistence cluster; "
          "no cycle fix is in H55 scope (report-only per handout §3).", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="validate + guards + import contracts")
    ap.add_argument("--write-doc", action="store_true", help="regenerate rules_registry.md")
    ap.add_argument("--no-imports", action="store_true", help="skip lint-imports (tests/state brief)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.write_doc:
        data = load_registry()
        summ = summarize(data, with_probes=True, with_cycles=True)
        DOC_OUT.write_text(render_doc(summ, data), encoding="utf-8")
        print(f"doc -> {DOC_OUT}")
        return 0
    summ = check_all(run_imports=not a.no_imports)
    if a.json:
        print(json.dumps({k: summ[k] for k in
                          ("rules_total", "rules_by_status", "closures_s1_s2_total",
                           "closures_checked", "closures_unverified", "guard_descriptor_violations",
                           "guard_unit_new", "import_contracts_rc", "meta_guard",
                           "problems")}, indent=1))
    else:
        print(f"rules {summ['rules_total']} {summ['rules_by_status']} closures "
              f"{summ['closures_checked']}/{summ['closures_s1_s2_total']} checked, "
              f"{len(summ['closures_unverified'])} unverified; cycles {len(summ['cycles'])}; "
              f"import rc={summ['import_contracts_rc']}")
        for p in summ["problems"]:
            print("PROBLEM:", p)
    return 1 if summ["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
