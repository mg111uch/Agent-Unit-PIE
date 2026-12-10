#!/usr/bin/env python3
"""Commit / CI containment guard (H45).

Blocks a commit (or a CI checkout) when a file is:
  * a SQLite database, WAL/SHM sidecar, archive or key/cert file (deny rules)
  * above `max_bytes` or `max_loc`
  * a credential file, or contains a secret pattern from `secret_scan.py`

`allow` entries suppress only deny/size/LOC rules, never a secret hit.
`--baseline` is a temporary list of already-tracked paths pending untracking;
it also suppresses only deny/size/LOC rules.

    conda run -n myenv python scripts/ops/commit_guard.py            # staged
    conda run -n myenv python scripts/ops/commit_guard.py --tracked \
        --baseline scripts/ops/commit_guard_baseline.json            # CI
    conda run -n myenv python scripts/ops/commit_guard.py --files a.py b.json

Set PIE_COMMIT_GUARD=0 to bypass deliberately (local hook only).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("commit_guard.json")
BYPS_ENV = "PIE_COMMIT_GUARD"
MAX_BYTES_ENV = "PIE_COMMIT_GUARD_MAX_BYTES"
MAX_LOC_ENV = "PIE_COMMIT_GUARD_MAX_LOC"

# Extensions that are binary/opaque: never run the text secret scan on them.
BINARY_SUFFIXES = {
    ".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm",
    ".sqlite-wal", ".sqlite-shm",
    ".zip", ".tar", ".gz", ".tgz", ".7z", ".rar",
    ".p12", ".pfx", ".jks", ".keystore", ".kdbx",
    ".xlsx", ".xls", ".pdf", ".png", ".jpg", ".jpeg", ".gif",
    ".whl", ".so", ".pyc", ".bin", ".parquet", ".pkl", ".npy", ".npz",
}


def load_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    max_bytes = int(os.environ.get(MAX_BYTES_ENV, cfg.get("max_bytes", 262144)))
    max_loc = int(os.environ.get(MAX_LOC_ENV, cfg.get("max_loc", 500)))
    if max_bytes < 1 or max_loc < 1:
        raise ValueError("max_bytes and max_loc must be positive integers")
    return {
        "max_bytes": max_bytes,
        "max_loc": max_loc,
        "exclude": cfg.get("exclude", []),
        "allow": cfg.get("allow", []),
        "deny_suffixes": cfg.get("deny_suffixes", []),
        "deny_names": cfg.get("deny_names", []),
        "deny_paths": cfg.get("deny_paths", []),
        "secret_scan": bool(cfg.get("secret_scan", True)),
    }


def _matches(path: str, patterns) -> bool:
    parts = Path(path).parts
    for pattern in patterns or []:
        cleaned = str(pattern).rstrip("/")
        if fnmatch.fnmatch(path, cleaned) or any(fnmatch.fnmatch(p, cleaned) for p in parts):
            return True
    return False


def _allow_reason(path: str, entries) -> str:
    for entry in entries or []:
        pattern, reason = (entry["path"], entry.get("reason", "allowlisted")) \
            if isinstance(entry, dict) else (entry, "allowlisted")
        if _matches(path, [pattern]):
            return reason
    return ""


def _deny_rule(path: str, cfg: dict) -> str:
    suffix = Path(path).suffix.lower()
    if suffix in {s.lower() for s in cfg["deny_suffixes"]}:
        return f"denied suffix {suffix}"
    if _matches(path, cfg["deny_paths"]):
        return "denied path"
    if _matches(path, cfg["deny_names"]):
        return "denied filename"
    return ""


def _secret_hits(full: Path, root: Path) -> list:
    try:
        import secret_scan
    except ImportError:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import secret_scan
    return secret_scan.scan(full, root)


def check_files(paths, cfg: dict, root: Path = ROOT, baseline=None, check_loc: bool = True):
    """Pure checker: return (checked, violations, skipped) without calling git."""
    baseline = set(baseline or ())
    checked, violations, skipped = [], [], []
    for raw in paths:
        path = str(raw).replace(os.sep, "/")
        if _matches(path, cfg["exclude"]):
            skipped.append((path, "excluded"))
            continue
        allow_reason = _allow_reason(path, cfg["allow"])
        base_hit = path in baseline
        if allow_reason:
            skipped.append((path, f"allowed: {allow_reason}"))
        elif base_hit:
            skipped.append((path, "baseline: pending untracking"))
        full = root / path
        if not full.is_file():
            continue
        size = full.stat().st_size
        why, rule = [], ""
        if not allow_reason and not base_hit:
            rule = _deny_rule(path, cfg)
            if rule:
                why.append(rule)
            if size > cfg["max_bytes"]:
                why.append(f"{size} B > {cfg['max_bytes']} B")
                rule = rule or "size"
        loc = 0
        if size <= cfg["max_bytes"]:
            raw_bytes = full.read_bytes()
            if b"\0" not in raw_bytes[:8192]:
                loc = len(raw_bytes.decode("utf-8", errors="replace").splitlines())
                if check_loc and not allow_reason and not base_hit and loc > cfg["max_loc"]:
                    why.append(f"{loc} LOC > {cfg['max_loc']} LOC")
                    rule = rule or "loc"
        if cfg["secret_scan"] and Path(path).suffix.lower() not in BINARY_SUFFIXES:
            for hit in _secret_hits(full, root):
                # Report kind and line only — never the matched value.
                why.append(f"secret:{hit['kind']} at line {hit['line']}")
                rule = "secret"
        checked.append(path)
        if why:
            violations.append({"path": path, "size": size, "loc": loc,
                               "rule": rule, "why": "; ".join(why)})
    return checked, violations, skipped


def _git_paths(args) -> list:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace").strip()
                           or "git command failed")
    return [x.decode("utf-8", "surrogateescape") for x in proc.stdout.split(b"\0") if x]


def staged_files() -> list:
    return _git_paths(["diff", "--cached", "--name-only", "--diff-filter=ACM", "-z"])


def tracked_files() -> list:
    return _git_paths(["ls-files", "-z"])


def load_baseline(path) -> set:
    if not path:
        return set()
    p = Path(path)
    if not p.is_file():
        return set()
    data = json.loads(p.read_text(encoding="utf-8"))
    return set(data.get("paths", data) if isinstance(data, dict) else data)


def write_baseline(path: Path, paths) -> int:
    doc = {
        "_help": ("Temporary H45 containment baseline: already-tracked paths "
                  "pending index-only untracking. Shrink this file only."),
        "paths": sorted(set(paths)),
    }
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return len(doc["paths"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--files", nargs="*", help="check explicit paths instead of staged files")
    ap.add_argument("--tracked", action="store_true", help="check every tracked file (CI)")
    ap.add_argument("--baseline", type=Path, help="tracked paths exempt from deny/size/LOC")
    ap.add_argument("--update-baseline", type=Path, help="write current tracked violations")
    ap.add_argument("--config", type=Path, default=CONFIG)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    if os.environ.get(BYPS_ENV) == "0":
        print("commit guard bypassed by " + BYPS_ENV + "=0")
        return 0
    try:
        cfg = load_config(a.config)
        if a.update_baseline:
            _, violations, _ = check_files(tracked_files(), cfg, a.root, check_loc=False)
            secrets = [v for v in violations if v["rule"] == "secret"]
            paths = [v["path"] for v in violations if v["rule"] != "secret"]
            count = write_baseline(a.update_baseline, paths)
            for v in secrets:
                print(f"  BLOCK {v['path']}: {v['why']}", file=sys.stderr)
            print(f"commit guard: baseline wrote {count} path(s)")
            return 1 if secrets else 0
        paths = a.files if a.files is not None else (
            tracked_files() if a.tracked else staged_files())
        checked, violations, skipped = check_files(
            paths, cfg, a.root, baseline=load_baseline(a.baseline),
            check_loc=not a.tracked)
    except Exception as exc:
        print(f"commit guard error: {exc}", file=sys.stderr)
        return 2
    mode = "tracked" if a.tracked else ("explicit" if a.files is not None else "staged")
    print(f"commit guard [{mode}]: {len(checked)} checked, "
          f"{len(violations)} blocked, {len(skipped)} skipped "
          f"(max {cfg['max_bytes']} B / {cfg['max_loc']} LOC)")
    for v in violations:
        print(f"  BLOCK {v['path']}: {v['why']}")
    if violations:
        print("Commit blocked. Remove the artefact, shrink the file, adjust "
              "commit_guard.json, or add an allow entry with a reason.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
