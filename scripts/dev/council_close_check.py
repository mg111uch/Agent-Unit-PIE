#!/usr/bin/env python3
"""Council close check: traceability, artifact probes, expected statuses,
combined-report open-actions heading, and changed-paths manifest diff.

    python scripts/dev/council_close_check.py --run-dir <run> \
        --synthesis <C_SYNTHESIS.md> [--combined <report.md>] \
        [--manifest FILE --manifest-paths a,b] [--allow-added SUBSTR] \
        [--expect AC-X=STATUS ...]

JSON report printed; exit 1 on any failed check.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "batch_authoring/H88_CANONICAL.md"
MAX_BUNDLE_BYTES = 200 * 1024


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _turn_init():
    return _load("council_turn_init_close", ROOT / "scripts/dev/council_turn_init.py")


def _packet_probe():
    return _load("packet_probe_close", ROOT / "scripts/dev/packet_probe.py")


def _resolve(path) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    cand = ROOT / p
    return cand if cand.exists() else p


_MECHANICAL = ("sha256", "rc=", "timestamp", "stamp", "count", "hash",
               "probe", "receipt", "size", "mtime")
_JUDGEMENT = ("threshold", "rule", "wording", "default", "flip", "active",
              "promotion", "evict", "retention", "approve", "waiver",
              "interpretation", "mechanism")


def classify_records(records: list) -> dict:
    """OPT-G03: split close records into mechanical RECEIPTS vs judgement
    IMP_QUEUE. Mixed records go to the queue (judgement wins); nothing
    auto-applies — the queue is PROPOSED rows for M/human triage."""
    receipts, queue = [], []
    for rec in records or []:
        if not isinstance(rec, dict):
            continue
        blob = json.dumps(rec, default=str).lower()
        if any(tok in blob for tok in _JUDGEMENT):
            queue.append({**rec, "queue": "IMP_QUEUE", "status": "PROPOSED"})
        elif any(tok in blob for tok in _MECHANICAL):
            receipts.append({**rec, "queue": "RECEIPTS"})
        else:
            queue.append({**rec, "queue": "IMP_QUEUE", "status": "PROPOSED",
                          "reason": "no mechanical token — judgement by default"})
    return {"receipts": receipts, "imp_queue": queue,
            "ok": not queue or all(r.get("status") == "PROPOSED" for r in queue)}


def _expect_token(raw: str) -> str:
    if "=" in raw:
        rid, status = raw.split("=", 1)
        return f"{rid.strip()}: {status.strip()}"
    return raw.strip()


def run_checks(run_dir: Path, synthesis: Path, combined: Path | None = None,
               manifest: Path | None = None,
               manifest_paths: list[Path] | None = None,
               allow_added: list[str] | None = None,
               expects: list[str] | None = None,
               require_stamp: bool = False) -> dict:
    """Run all close checks and return the JSON-serialisable report."""
    run_dir = _resolve(run_dir)
    synthesis = _resolve(synthesis)
    combined = _resolve(combined) if combined else None
    manifest = _resolve(manifest) if manifest else None
    manifest_paths = [_resolve(p) for p in (manifest_paths or [])]
    allow_added = allow_added or []
    expects = expects or []

    turn = _turn_init()
    probe_mod = _packet_probe()

    # (1) traceability
    trace = turn.check_traceability(run_dir)

    # (2) probe every filled *.md in run dir vs H88 canonical
    canonical_text = (CANONICAL.read_text(encoding="utf-8", errors="ignore")
                      if CANONICAL.exists() else None)
    canon = [{"_label": CANONICAL.name, "_text": canonical_text}] if canonical_text is not None else []
    probes: dict[str, dict] = {}
    probe_skipped: list[str] = []
    if run_dir.exists():
        for p in sorted(run_dir.glob("*.md")):
            if turn.is_blank(p):
                continue
            if "INPUT_PASS" in p.name and p.stat().st_size > MAX_BUNDLE_BYTES:
                probe_skipped.append(p.name)
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            try:
                res = probe_mod.probe_text(text, canon, ROOT)
            except Exception as exc:  # report failure, never crash the close check
                res = {"ok": False, "error": str(exc)}
            probes[p.name] = res
    probes_ok = canonical_text is not None and all(r.get("ok") for r in probes.values())

    # (3) expected status tokens appear in at least one artifact
    texts: list[tuple[str, str]] = []
    if run_dir.exists():
        for p in sorted(run_dir.glob("*.md")):
            if not turn.is_blank(p):
                texts.append((p.name, p.read_text(encoding="utf-8", errors="ignore")))
    if synthesis.exists():
        texts.append((str(synthesis), synthesis.read_text(encoding="utf-8", errors="ignore")))
    if combined and combined.exists():
        texts.append((str(combined), combined.read_text(encoding="utf-8", errors="ignore")))
    expectations = []
    for raw in expects:
        token = _expect_token(raw)
        found = [label for label, body in texts if token in body]
        expectations.append({"expect": raw, "token": token,
                             "ok": bool(found), "found_in": found})

    # (4) combined report must contain an "Open human actions" heading
    combined_result = None
    if combined is not None:
        exists = combined.exists()
        heading = False
        if exists:
            body = combined.read_text(encoding="utf-8", errors="ignore")
            heading = bool(re.search(r"(?im)^#{1,6}\s+.*Open human actions", body))
        combined_result = {"path": str(combined), "exists": exists,
                           "heading_found": heading,
                           "ok": exists and heading}

    # (5) changed-paths manifest diff; only allow_added substrings may appear
    manifest_result = None
    if manifest is not None:
        if not manifest.exists():
            manifest_result = {"ok": False, "exists": False, "error": "manifest missing"}
        else:
            stored = json.loads(manifest.read_text(encoding="utf-8"))
            targets = manifest_paths or [Path(p) for p in stored.get("paths", [])]
            now = turn.snapshot_manifest(targets)
            old = stored.get("files", {})
            added = sorted(set(now) - set(old))
            removed = sorted(set(old) - set(now))
            changed = sorted(k for k in set(now) & set(old) if now[k] != old[k])
            added_allowed = [p for p in added
                             if any(s in p for s in allow_added)]
            added_disallowed = [p for p in added if p not in added_allowed]
            manifest_result = {
                "ok": not (removed or changed or added_disallowed),
                "added": added, "added_allowed": added_allowed,
                "added_disallowed": added_disallowed,
                "removed": removed, "changed": changed}

    # (6) optional probe-stamp freshness gate (NOV-D02)
    stamp_result = None
    if require_stamp:
        try:
            stamp_mod = _load("probe_stamp_close",
                              ROOT / "scripts/dev/probe_stamp.py")
            stamp_result = stamp_mod.check_run(run_dir)
        except Exception as exc:
            stamp_result = {"ok": False, "error": str(exc)}

    synthesis_ok = synthesis.exists()
    ok = bool(trace.get("ok") and synthesis_ok and probes_ok
              and all(e["ok"] for e in expectations)
              and (combined_result is None or combined_result["ok"])
              and (manifest_result is None or manifest_result["ok"])
              and (stamp_result is None or stamp_result["ok"]))
    return {
        "ok": ok,
        "run_dir": str(run_dir),
        "synthesis": {"path": str(synthesis), "exists": synthesis_ok},
        "traceability": trace,
        "probes": probes,
        "probe_skipped": probe_skipped,
        "probes_ok": probes_ok,
        "canonical": str(CANONICAL),
        "canonical_exists": canonical_text is not None,
        "expectations": expectations,
        "combined": combined_result,
        "manifest": manifest_result,
        "stamp": stamp_result,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--synthesis", required=True)
    ap.add_argument("--combined")
    ap.add_argument("--manifest")
    ap.add_argument("--manifest-paths", default="")
    ap.add_argument("--allow-added", action="append", default=[],
                    help="substring allowed in added manifest paths (repeatable)")
    ap.add_argument("--expect", action="append", default=[],
                    help="AC-X=STATUS token expected in at least one artifact")
    ap.add_argument("--require-stamp", action="store_true",
                    help="fail unless .probe_stamp.json is fresh for every artifact")
    ap.add_argument("--classify-records",
                    help="OPT-G03: JSON list of close records to split into "
                         "RECEIPTS vs IMP_QUEUE (report-only, never gates)")
    a = ap.parse_args(argv)
    report = run_checks(
        Path(a.run_dir), Path(a.synthesis),
        combined=Path(a.combined) if a.combined else None,
        manifest=Path(a.manifest) if a.manifest else None,
        manifest_paths=[Path(p) for p in a.manifest_paths.split(",") if p.strip()],
        allow_added=a.allow_added, expects=a.expect,
        require_stamp=a.require_stamp)
    if a.classify_records:
        recs = json.loads(Path(a.classify_records).read_text(encoding="utf-8"))
        report["record_split"] = classify_records(recs)
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
