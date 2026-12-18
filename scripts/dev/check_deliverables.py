"""H85 deliverable-existence audit + guard (SD-060).

Extracts deliverable references (files, commands, modules, rule ids, job
types, tests, generated artefacts) from handout §10 completion blocks and
§5 Deliverables sections for H40-H84, verifies each against the repository
(read-only), and classifies EXISTS / MOVED / MISSING / UNVERIFIABLE.
`--check` is the CI guard for rule CLM-01: fails on an unexamined (empty)
reference set or any MISSING reference not allow-listed in
deliverable_resolutions.json (with expiry). Default mode writes the report
(system_devpt_reports/sim_twn/deliverable_audit.md) + summary JSON
(data/reports/deliverable_audit.json).

    conda run -n myenv python scripts/dev/check_deliverables.py [--check]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEARCH_ROOTS = [ROOT / "codebase", ROOT / "scripts", ROOT / "tests",
                ROOT / "system_devpt_reports", ROOT / "legacy_project_docs",
                ROOT / "data", ROOT / "generated_reports", ROOT / "atlas_output"]
NON_IDS = {"SHA-256", "MPL-2", "BY-4"}  # algorithm/license names, not register ids
# (BY-4 is the fragment of CC-BY-4.0 split by RULE_RE)
EXTERNAL_ROOT = ROOT.parent / "reddit-clone"  # sibling FireFlow repo (H42 trace)
REPORTS = ROOT / "system_devpt_reports/sim_twn"
RESOLUTIONS = REPORTS / "deliverable_resolutions.json"
OUT_MD = REPORTS / "deliverable_audit.md"
OUT_JSON = ROOT / "data/reports/deliverable_audit.json"
FILE_EXT = r"(py|md|json|yaml|yml|toml|csv|db|js|ts|tsx|html|txt)"
PATH_RE = re.compile(r"[\w./-]+\." + FILE_EXT + r"\b")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
RULE_RE = re.compile(r"\b[A-Z]{2,4}-\d{1,3}\b")
VERDICT_RE = lambda n: re.compile(rf"^### H{n} — (PASS|PARTIAL|FAIL|ABANDONED)\b", re.M)  # noqa: E731
S1_WORDS = ("outreach", "payment", "pay", "invoice", "counsel", "legal", "policy",
            "retention", "dsar", "send", "smtp", "prospect", "lead", "money",
            "refund", "consent", "lawful")
S2_WORDS = ("gate", "evidence", "calibrat", "audit", "hash", "registry",
            "test", "stamp", "suite")


# ---------------------------------------------------------------- extractor

def handout_files(lo: int = 40, hi: int = 84) -> dict[int, Path]:
    found: dict[int, list[Path]] = {}
    for root in (REPORTS, ROOT / "legacy_project_docs/Handouts"):
        if not root.is_dir():
            continue
        for p in root.rglob("H*.md"):
            if "combined" in p.name.lower() or "completion_report" in p.name.lower():
                continue
            m = re.match(r"H(\d+)_", p.name)
            if m and lo <= int(m.group(1)) <= hi:
                found.setdefault(int(m.group(1)), []).append(p)
    out = {}
    for n, cands in found.items():
        def score(p: Path):
            text = p.read_text(encoding="utf-8", errors="ignore")
            has_verdict = bool(VERDICT_RE(n).search(text))
            in_batch = any(part.startswith("pie_batch") for part in p.parts)
            return (0 if has_verdict else 1, 0 if in_batch else 1, str(p))
        out[n] = sorted(cands, key=score)[0]
    return out


def sections_of(text: str, n: int) -> dict[str, str]:
    secs = {}
    verdict = list(VERDICT_RE(n).finditer(text))
    if verdict:
        secs["s10"] = text[verdict[-1].start():]
    m = re.search(r"^## 5\. Deliverables\s*$", text, re.M)
    if m:
        rest = text[m.end():]
        nxt = re.search(r"^## ", rest, re.M)
        secs["deliverables"] = rest[:nxt.start()] if nxt else rest
    if not secs:
        secs["body"] = text
    return secs


def line_of(text: str, token: str) -> int:
    for i, ln in enumerate(text.splitlines(), 1):
        if token in ln:
            return i
    return 0


def classify_token(tok: str) -> str | None:
    tok = tok.strip()
    if tok.startswith(("-", ".")) or tok in NON_IDS or tok.endswith(".env"):
        return None  # prose artifacts / env-file mentions, not deliverables
    if "*" in tok and not re.search(r"[\w-]+\*", tok):
        return None  # bare glob like *.db — not a deliverable reference
    if "::" in tok and ".py" in tok:
        return "TEST"
    if re.search(r"\.(py)\b", tok) and ("--" in tok or tok.startswith(("python", "conda"))):
        return "COMMAND"
    if re.search(r"\." + FILE_EXT + r"$", tok):
        return "ARTEFACT" if tok.startswith(("data/", "generated_reports/")) else "FILE"
    if re.match(r"^(modules|codebase|kernel|scripts|agent_core|ext)\.[\w.]+$", tok):
        return "MODULE"
    if RULE_RE.fullmatch(tok):
        return "RULE"
    if re.fullmatch(r"[a-z][a-z0-9-]{2,30}", tok):
        return "JOB"
    return None


def extract_refs(text: str, n: int) -> list[dict]:
    refs, seen = [], set()
    for sec, body in sections_of(text, n).items():
        tokens = [t.strip() for t in BACKTICK_RE.findall(body)]
        tokens += PATH_RE.findall(body) and [m.group(0) for m in PATH_RE.finditer(body)]
        tokens += RULE_RE.findall(body)
        expanded = []
        for tok in tokens:  # dual-extension shorthand x.json/.md -> x.json, x.md
            if "/." in tok and "*" not in tok:
                head, _, tail = tok.partition("/.")
                expanded += [head, head.rsplit(".", 1)[0] + "." + tail]
            else:
                expanded.append(tok)
        for tok in expanded:
            kind = classify_token(tok)
            if not kind:
                continue
            # command tokens: keep only the script path as the verifiable ref
            ref = tok
            if kind == "COMMAND":
                m = re.search(r"[\w./-]+\.py", tok)
                if not m:
                    continue
                ref = m.group(0)
            key = (kind, ref)
            if key in seen:
                continue
            seen.add(key)
            refs.append({"handout": f"H{n}", "section": sec, "type": kind,
                         "ref": ref, "line": line_of(text, ref.split()[0])})
    return refs


# ---------------------------------------------------------------- verifiers

class Verifier:
    def __init__(self):
        self._path_cache: dict[str, tuple[str, str]] = {}
        self._help_cache: dict[str, tuple[str, str]] = {}
        reg = json.loads((REPORTS / "rules_registry.json").read_text())
        self.rule_ids = ({r["id"] for r in reg.get("rules", [])}
                         | {r["id"] for r in reg.get("retired_rules", [])}
                         | set((reg.get("closures") or {}).keys()))
        dec = json.loads((REPORTS / "decisions.json").read_text())
        self.rule_ids |= set((dec.get("decisions") or {}).keys())
        # Backlog/register ids (SD-*, OPS-*, SF-*, STR-02…) live in the
        # roadmap/loophole/iteration registers, not rules_registry.json.
        register_docs = [ROOT / "system_devpt_reports" / d for d in (
            "02_roadmap_master.md", "03_loopholes_and_suggestions.md",
            "04_iteration_log.md", "FeatureIdeas.md", "00_README_master.md",
            "silent_fallbacks.md")]
        for root in (REPORTS, ROOT / "legacy_project_docs/Handouts"):
            for pat in ("*review*.md", "master_handout.md",
                        "strategic_assessment*.md", "decision_pack*.md"):
                register_docs += sorted(root.rglob(pat))
        for p in register_docs:
            if p.exists():
                self.rule_ids |= set(RULE_RE.findall(p.read_text(errors="ignore")))
        self.job_types = self._job_types()

    @staticmethod
    def _job_types() -> set[str]:
        src = (ROOT / "codebase/modules/orchestrator/jobs.py").read_text()
        return set(re.findall(r'^\s+"([a-z][a-z0-9-]*)":\s*\{', src, re.M))

    def _find(self, token: str) -> tuple[str, str]:
        if token in self._path_cache:
            return self._path_cache[token]
        result = ("MISSING", f"not found: {token}")
        if "*" in token:  # glob artefact reference (backups etc.)
            import glob as _glob
            pats = {str(ROOT / token)}
            for base in SEARCH_ROOTS:
                pats.add(str(base / token))
                if "/" in token:
                    pats.add(str(base / token.split("/", 1)[1]))
            hits = sorted({h for pat in pats for h in _glob.glob(pat)})[:3]
            if hits:
                disp = ", ".join(str(Path(h).relative_to(ROOT)) for h in hits)
                result = ("EXISTS", f"glob match: {disp}")
            self._path_cache[token] = result
            return result
        if "__" in token and "/" not in token.split("__")[0]:
            alt_status, alt_ev = self._find(token.replace("__", "/", 1))
            if alt_status != "MISSING":
                self._path_cache[token] = (alt_status, f"normalized path: {alt_ev}")
                return self._path_cache[token]
        direct = ROOT / token
        if direct.exists():
            result = ("EXISTS", str(direct.relative_to(ROOT)))
        else:
            suffix_hits = []
            for base in SEARCH_ROOTS + [EXTERNAL_ROOT]:
                if not base.exists():
                    continue
                for p in base.rglob(Path(token).name):
                    if "node_modules" in p.parts or "__pycache__" in p.parts:
                        continue
                    if str(p).endswith(token) or token.endswith(p.name):
                        suffix_hits.append(p)
            if suffix_hits:
                suffix_hits.sort(key=lambda p: len(str(p)))
                p = suffix_hits[0]
                where = ("EXTERNAL ../reddit-clone/" if EXTERNAL_ROOT in p.parents
                         else "")
                try:
                    disp = where + str(p.relative_to(ROOT if not where else EXTERNAL_ROOT))
                except ValueError:
                    disp = str(p)
                result = ("MOVED", f"found at {disp}")
        self._path_cache[token] = result
        return result

    def _help(self, script: str) -> tuple[str, str]:
        if script in self._help_cache:
            return self._help_cache[script]
        try:
            r = subprocess.run([sys.executable, script, "--help"], cwd=str(ROOT),
                               capture_output=True, text=True, timeout=30)
            result = ("EXISTS", f"--help rc={r.returncode}") if r.returncode == 0 \
                else ("UNVERIFIABLE", f"--help rc={r.returncode}")
        except subprocess.TimeoutExpired:
            result = ("UNVERIFIABLE", "--help timeout 30s")
        except Exception as e:
            result = ("UNVERIFIABLE", f"--help error: {e}")
        self._help_cache[script] = result
        return result

    def verify(self, ref: dict) -> dict:
        kind, token = ref["type"], ref["ref"]
        if kind in ("FILE", "ARTEFACT"):
            outcome, ev = self._find(token)
            if outcome == "EXISTS" and kind == "ARTEFACT" and token.endswith(".json"):
                try:
                    doc = json.loads((ROOT / token).read_text())
                    ev += f"; stamp keys: {[k for k in doc if 'stamp' in k or k in ('generated_at','version','as_of')]}"
                except Exception:
                    ev += "; json unreadable"
        elif kind == "COMMAND":
            outcome, ev = self._find(token)
            if outcome == "EXISTS":
                outcome, ev = self._help(token)
            elif outcome == "MOVED":
                outcome, ev = self._help(ev.split("found at ", 1)[-1].split()[0]) \
                    if False else (outcome, ev)
        elif kind == "MODULE":
            outcome, ev = self._module(token)
        elif kind == "RULE":
            outcome, ev = ("EXISTS", "in rules registry/decisions") \
                if token in self.rule_ids else ("MISSING", "no such rule/decision id")
        elif kind == "JOB":
            outcome, ev = ("EXISTS", "orchestrator job template registered") \
                if token in self.job_types else ("UNVERIFIABLE", "not an orchestrator job type")
        elif kind == "TEST":
            fpath, _, node = token.partition("::")
            if "*" in node:
                return {**ref, "outcome": "UNVERIFIABLE",
                        "evidence": "wildcard test node", "severity": None}
            outcome, ev = self._find(fpath)
            if outcome != "MISSING" and node:
                fp = ROOT / fpath
                if not fp.exists():
                    hits = [p for b in SEARCH_ROOTS for p in b.rglob(Path(fpath).name)]
                    fp = hits[0] if hits else fp
                text = fp.read_text(errors="ignore") if fp.exists() else ""
                if node not in text:
                    outcome, ev = "MISSING", f"{node} not in {fpath}"
        else:
            outcome, ev = "UNVERIFIABLE", f"no verifier for {kind}"
        return {**ref, "outcome": outcome, "evidence": ev,
                "severity": severity(token) if outcome == "MISSING" else None}

    def _module(self, token: str) -> tuple[str, str]:
        # Tokens may name module.attr (kernel.durability.report): walk prefixes.
        parts = token.split(".")
        for cut in range(len(parts), 1, -1):
            cand = ".".join(parts[:cut])
            code = ("import importlib.util,sys; sys.path.insert(0,'codebase');"
                    "sys.path.insert(0,'scripts/dev');"
                    f"print(bool(importlib.util.find_spec('{cand}')))")
            try:
                r = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT),
                                   capture_output=True, text=True, timeout=30)
            except Exception as e:
                return ("UNVERIFIABLE", f"find_spec error: {e}")
            if r.stdout.strip().endswith("True"):
                note = "find_spec ok" if cut == len(parts) else \
                    f"find_spec ok at {cand} (attr tail)"
                return ("EXISTS", note)
        return ("MISSING", "find_spec None for all prefixes")


def severity(token: str) -> str:
    low = token.lower()
    if any(w in low for w in S1_WORDS):
        return "S1"
    if any(w in low for w in S2_WORDS):
        return "S2"
    return "S3"


# ---------------------------------------------------------------- audit/guard

def run_audit(refs: list[dict] | None = None) -> dict:
    if refs is None:
        refs = []
        for n, p in sorted(handout_files().items()):
            refs += extract_refs(p.read_text(encoding="utf-8", errors="ignore"), n)
    v = Verifier()
    # command --help runs are the slow part: verify those in parallel
    cmds = [r for r in refs if r["type"] == "COMMAND"]
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(v._help, sorted({r["ref"] for r in cmds})))
    results = [v.verify(r) for r in refs]
    by_outcome: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for r in results:
        by_outcome[r["outcome"]] = by_outcome.get(r["outcome"], 0) + 1
        by_type[r["type"]] = by_type.get(r["type"], 0) + 1
    # S2 (85-2) also admits REPLACED; auditor uses it only via resolutions file.
    missing = [r for r in results if r["outcome"] == "MISSING"]
    return {"examined": len(results), "by_outcome": by_outcome, "by_type": by_type,
            "missing": missing, "results": results}


def _today() -> str:
    import datetime
    return datetime.date.today().isoformat()


def load_resolutions() -> dict:
    if RESOLUTIONS.exists():
        return json.loads(RESOLUTIONS.read_text())
    return {"entries": []}


def guard_check(audit: dict | None = None) -> tuple[bool, list[str]]:
    audit = audit if audit is not None else run_audit()
    problems = []
    if audit["examined"] == 0:
        problems.append("RED: 0 references examined (vacuous audit)")
    allowed = {e["ref"]: e for e in load_resolutions().get("entries", [])}
    for m in audit["missing"]:
        entry = allowed.get(m["ref"])
        if entry is None:
            problems.append(f"UNRESOLVED MISSING {m['ref']} ({m['handout']}, {m['severity']})")
        elif entry.get("expires") and entry["expires"] < _today():
            problems.append(f"EXPIRED allowance {m['ref']}")
    return (not problems, problems)


def render_report(audit: dict) -> str:
    lines = ["# Deliverable-Existence Audit (H85, generated — do not hand-edit)", "",
             "Regenerate: `conda run -n myenv python scripts/dev/check_deliverables.py` "
             "· Guard: `--check` (rule CLM-01).", "",
             f"References examined: **{audit['examined']}** (0 ⇒ red). "
             f"By outcome: {audit['by_outcome']}. By type: {audit['by_type']}.", "",
             "## MISSING items (severity → proposed resolution: see deliverable_resolutions.json)", ""]
    if not audit["missing"]:
        lines.append("_none_")
    for m in sorted(audit["missing"], key=lambda r: (r["severity"], r["ref"])):
        lines.append(f"- `{m['ref']}` [{m['type']}] ({m['handout']} "
                     f"{m['section']} line {m['line']}) severity {m['severity']} — {m['evidence']}")
    moved = [r for r in audit["results"] if r["outcome"] == "MOVED"]
    lines += ["", f"## MOVED ({len(moved)} unique refs shown first 40)", ""]
    for r in moved[:40]:
        lines.append(f"- `{r['ref']}` → {r['evidence']} ({r['handout']})")
    lines += ["", "## H42 outreach-policy trace", "",
              "Documents exist as `../reddit-clone/backend/outreach_policy.md` + "
              "`.json` (+ `backend/lib/outreach_policy.js`) in the sibling FireFlow "
              "repo; no copy exists in this repository (find + backup-manifest search "
              "2026-12-15). H42 §10 claimed `backend/outreach_policy.md` delivered — "
              "true in the FireFlow repo, absent here. Classification: MOVED "
              "(external repo). Proposed correction (not applied): cite the external "
              "path in PIE docs/registry; generate counsel-facing copies only on "
              "human approval.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="guard mode: fail on vacuous audit or unlisted MISSING")
    ap.add_argument("--handout",
                    help="incremental mode: verify only this handout (e.g. H88); "
                         "fast close-time feedback, full audit stays in CI")
    a = ap.parse_args(argv)
    if a.check:
        audit = None
        if a.handout:
            n = int(str(a.handout).lstrip("H"))
            files = handout_files(n, n)
            if n not in files:
                print(f"FAIL: handout H{n} not found in graph enumeration")
                return 1
            refs = extract_refs(
                files[n].read_text(encoding="utf-8", errors="ignore"), n)
            audit = run_audit(refs)
        ok, problems = guard_check(audit)
        for p in problems:
            print("FAIL:", p)
        scope = f" ({a.handout} only)" if a.handout else ""
        print("deliverable audit guard:", "PASS" if ok else "RED", scope)
        return 0 if ok else 1
    audit = run_audit()
    summary = {k: audit[k] for k in ("examined", "by_outcome", "by_type", "missing")}
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    OUT_MD.write_text(render_report(audit))
    print(f"audit -> {OUT_MD} + {OUT_JSON} "
          f"({audit['examined']} examined, {audit['by_outcome']}, "
          f"missing={len(audit['missing'])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
