#!/usr/bin/env python3
"""One-call UI round: skeleton -> exact edits -> node check -> smoke -> docs -> digest.

    python scripts/dev/ui_round.py --spec ui_round.json

Spec: {file, edits:[{old,new}], smoke_probes:[...], doc_patches:[{file,old,new}]?,
       threads?}. Steps run in order; the first failure stops with rc1 and a
summary naming the failed step (earlier edits are kept, reported honestly).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

from agent_core.tools.ast_ops import _skeleton_for  # noqa: E402
import round_close_doc  # noqa: E402
import round_digest  # noqa: E402

SERVER_SMOKE = ROOT / "scripts" / "dev" / "server_smoke.py"


def skeleton_text(file: Path) -> str:
    return "\n".join(_skeleton_for(str(file), file.name))


def apply_edits(file: Path, edits: list[dict]) -> str | None:
    text = file.read_text()
    planned = []
    for i, edit in enumerate(edits):
        old = str(edit.get("old", ""))
        count = text.count(old)
        if count != 1:
            return f"edits[{i}]: old string occurs {count}x (need exactly 1)"
        planned.append((old, str(edit.get("new", ""))))
    for old, new in planned:
        text = text.replace(old, new, 1)
    file.write_text(text)
    return None


def run_node_check(file: Path) -> tuple[bool, str]:
    proc = subprocess.run(["node", "--check", str(file)], capture_output=True, text=True)
    return proc.returncode == 0, (proc.stderr or proc.stdout)[-300:]


def run_smoke(probes: list[dict]) -> tuple[bool, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(probes, handle)
        name = handle.name
    try:
        proc = subprocess.run([sys.executable, str(SERVER_SMOKE), "--probes", name],
                              capture_output=True, text=True)
    finally:
        Path(name).unlink(missing_ok=True)
    return proc.returncode == 0, (proc.stdout or proc.stderr)[-400:]


def run_ui_round(spec: dict, digest_path: Path = round_digest.DIGEST_PATH) -> dict:
    steps = []
    file = Path(str(spec.get("file", "")))
    if not file.is_file():
        return {"ok": False, "failed": "skeleton", "steps": [],
                "error": f"file not found: {file}"}
    steps.append({"step": "skeleton", "status": "pass", "detail": skeleton_text(file)[:300]})

    error = apply_edits(file, spec.get("edits") or [])
    if error:
        return {"ok": False, "failed": "edits", "steps": steps, "error": error}
    steps.append({"step": "edits", "status": "pass", "detail": str(file)})

    if file.suffix == ".js":
        ok, detail = run_node_check(file)
        steps.append({"step": "node_check", "status": "pass" if ok else "fail", "detail": detail})
        if not ok:
            return {"ok": False, "failed": "node_check", "steps": steps}

    if spec.get("smoke_probes"):
        ok, detail = run_smoke(spec["smoke_probes"])
        steps.append({"step": "server_smoke", "status": "pass" if ok else "fail", "detail": detail})
        if not ok:
            return {"ok": False, "failed": "server_smoke", "steps": steps}

    if spec.get("doc_patches"):
        out = round_close_doc.close({"patches": spec["doc_patches"], "regen": []})
        steps.append({"step": "doc_patches", "status": "pass" if out["ok"] else "fail", "detail": out})
        if not out["ok"]:
            return {"ok": False, "failed": "doc_patches", "steps": steps}

    files = [str(file)] + [str(p.get("file")) for p in spec.get("doc_patches") or []]
    entry = round_digest.append_entry(digest_path, files, tests="ui_round ok",
                                      threads=str(spec.get("threads") or ""))
    steps.append({"step": "round_digest", "status": "pass", "detail": entry["ts"]})
    return {"ok": True, "steps": steps}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="One-call UI round pipeline.")
    parser.add_argument("--spec", required=True)
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text())
    except (OSError, ValueError) as exc:
        print(f"error: bad spec: {exc}", file=sys.stderr)
        return 2
    out = run_ui_round(spec)
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
