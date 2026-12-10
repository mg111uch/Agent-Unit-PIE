#!/usr/bin/env python3
"""Install the tracked pre-commit guard template into .git/hooks.

This is a plain file write — no git command is run. Run once per clone:

    conda run -n myenv python scripts/ops/install_commit_guard.py
    conda run -n myenv python scripts/ops/install_commit_guard.py --uninstall
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).with_name("pre-commit")
MARKER = "__PIE_COMMIT_GUARD_MARKER__"


def _hook(root: Path) -> Path:
    return root / ".git" / "hooks" / "pre-commit"


def install(root: Path = ROOT, force: bool = False) -> dict:
    hook = _hook(root)
    if not hook.parent.is_dir():
        return {"ok": False, "error": "no .git/hooks directory — this is not a git worktree"}
    if hook.exists() and MARKER not in hook.read_text(encoding="utf-8") and not force:
        return {"ok": False, "error": f"{hook} exists and is not the guard template; "
                                      "merge it manually, then use --force"}
    guard = Path(__file__).with_name("commit_guard.py").resolve()
    text = (TEMPLATE.read_text(encoding="utf-8")
            .replace("__PYTHON__", sys.executable)
            .replace("__GUARD__", str(guard)))
    hook.write_text(text, encoding="utf-8")
    hook.chmod(0o755)
    return {"ok": True, "hook": str(hook), "guard": str(guard)}


def uninstall(root: Path = ROOT) -> dict:
    hook = _hook(root)
    if not hook.exists() or MARKER not in hook.read_text(encoding="utf-8"):
        return {"ok": False, "error": "no guard hook to remove"}
    hook.unlink()
    return {"ok": True, "removed": str(hook)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="overwrite an existing foreign hook")
    ap.add_argument("--uninstall", action="store_true")
    a = ap.parse_args(argv)
    result = uninstall() if a.uninstall else install(force=a.force)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
