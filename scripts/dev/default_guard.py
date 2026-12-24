#!/usr/bin/env python3
"""NOV-G03 static guard for mode-affecting default values.

Scans `codebase/modules/simulators/popula_dyn/ext/{resources,gates,anchoring}`
(or the whole ext tree if none of those directories exist), collects constant
string defaults on function params named `default`/`mode` and on
`.get("<key>", "<default>")` calls, then compares them with the pinned JSON.

    python scripts/dev/default_guard.py [--pins PATH] [--write-pins] [--json]

Exit 1 on any changed/new/removed default versus pins. `--write-pins` records
the current code as the new pin file and exits 0.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT_ROOT = ROOT / "codebase/modules/simulators/popula_dyn/ext"
DEFAULT_PINS = Path(__file__).resolve().with_name("default_guard_pins.json")
TARGET_DIRS = ("resources", "gates", "anchoring")
SCHEMA = "pie-default-guard/1"


def _rel_label(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def target_files(root: Path | str = EXT_ROOT) -> list[Path]:
    root = Path(root)
    dirs = [root / name for name in TARGET_DIRS if (root / name).is_dir()]
    if not dirs:
        dirs = [root]
    files = set()
    for base in dirs:
        if base.is_dir():
            files.update(p for p in base.rglob("*.py") if p.is_file())
    return sorted(files)


class _Collector(ast.NodeVisitor):
    def __init__(self, root: Path):
        self.root = root
        self.stack: list[str] = []
        self.entries: dict[str, dict] = {}

    def _rel(self, path: Path) -> str:
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()

    def _add(self, entry: dict) -> None:
        key = entry["symbol"]
        n = 2
        while key in self.entries:
            key = f"{entry['symbol']}#{n}"
            n += 1
        entry["key"] = key
        self.entries[key] = entry

    def _params(self, node, rel: str) -> None:
        pos = list(node.args.posonlyargs) + list(node.args.args)
        defaults = [None] * (len(pos) - len(node.args.defaults))
        defaults += list(node.args.defaults)
        pairs = list(zip(pos, defaults))
        pairs += list(zip(node.args.kwonlyargs, node.args.kw_defaults))
        for arg, default in pairs:
            if arg.arg not in ("default", "mode"):
                continue
            if not (isinstance(default, ast.Constant)
                    and isinstance(default.value, str)):
                continue
            func = ".".join(self.stack + [node.name])
            self._add({
                "file": rel,
                "symbol": f"{rel}::{func}({arg.arg})",
                "kind": "param",
                "name": arg.arg,
                "value": default.value,
            })

    def _function(self, node) -> None:
        rel = self._rel(Path(node._pie_file))
        self._params(node, rel)
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_FunctionDef(self, node):  # noqa: N802
        self._function(node)

    def visit_AsyncFunctionDef(self, node):  # noqa: N802
        self._function(node)

    def visit_Lambda(self, node):  # noqa: N802
        self.stack.append("<lambda>")
        self.generic_visit(node)
        self.stack.pop()

    def visit_Call(self, node):  # noqa: N802
        func = node.func
        if (isinstance(func, ast.Attribute) and func.attr == "get"
                and len(node.args) >= 2
                and all(isinstance(a, ast.Constant)
                        and isinstance(a.value, str)
                        for a in node.args[:2])):
            rel = self._rel(Path(node._pie_file))
            ctx = ".".join(self.stack) or "<module>"
            key, default = node.args[0].value, node.args[1].value
            self._add({
                "file": rel,
                "symbol": f"{rel}::{ctx}:get({key})",
                "kind": "get",
                "name": key,
                "value": default,
            })
        self.generic_visit(node)


def collect_defaults(root: Path | str = EXT_ROOT) -> tuple[dict, list, int]:
    root = Path(root)
    entries: dict[str, dict] = {}
    errors: list[dict] = []
    files = target_files(root)
    for path in files:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"),
                             filename=str(path))
        except (OSError, SyntaxError) as exc:
            errors.append({"file": _rel_label(path),
                           "error": f"{type(exc).__name__}: {exc}"})
            continue
        collector = _Collector(root)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.Lambda, ast.Call)):
                node._pie_file = path
        collector.visit(tree)
        entries.update(collector.entries)
    return entries, errors, len(files)


def _load_pins(path: Path | str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    defaults = data.get("defaults") if isinstance(data, dict) else {}
    return defaults if isinstance(defaults, dict) else {}


def write_pins(root: Path | str, pins_path: Path | str) -> dict:
    entries, errors, scanned = collect_defaults(root)
    doc = {
        "schema": SCHEMA,
        "root": _rel_label(Path(root)),
        "generated_by": "scripts/dev/default_guard.py",
        "defaults": entries,
    }
    out = Path(pins_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    return {"written": True, "pins": str(out), "defaults": len(entries),
            "scanned_files": scanned, "parse_errors": errors}


def compare_defaults(current: dict, pins: dict) -> list[dict]:
    diffs = []
    for key, pin in sorted(pins.items()):
        cur = current.get(key)
        if cur is None:
            diffs.append({"symbol": pin.get("symbol", key),
                          "file": pin.get("file", ""),
                          "old": pin.get("value"), "new": None,
                          "kind": pin.get("kind", ""),
                          "reason": "pinned default missing from code"})
        elif cur.get("value") != pin.get("value"):
            diffs.append({"symbol": cur.get("symbol", key),
                          "file": cur.get("file", ""),
                          "old": pin.get("value"),
                          "new": cur.get("value"),
                          "kind": cur.get("kind", ""),
                          "reason": "default changed"})
    for key, cur in sorted(current.items()):
        if key not in pins:
            diffs.append({"symbol": cur.get("symbol", key),
                          "file": cur.get("file", ""),
                          "old": None, "new": cur.get("value"),
                          "kind": cur.get("kind", ""),
                          "reason": "unrecorded default"})
    return diffs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(EXT_ROOT),
                    help="ext root to scan (default: pop dyn ext)")
    ap.add_argument("--pins", default=str(DEFAULT_PINS),
                    help="pinned defaults JSON")
    ap.add_argument("--write-pins", action="store_true",
                    help="record current code defaults into --pins")
    ap.add_argument("--json", action="store_true",
                    help="emit JSON (always JSON; accepted for symmetry)")
    a = ap.parse_args(argv)
    try:
        if a.write_pins:
            report = write_pins(a.root, a.pins)
            report["ok"] = not report["parse_errors"]
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0 if report["ok"] else 1
        current, errors, scanned = collect_defaults(a.root)
        pins = _load_pins(a.pins)
        diffs = compare_defaults(current, pins)
        report = {
            "ok": not diffs and not errors,
            "root": _rel_label(Path(a.root)),
            "pins": str(a.pins),
            "scanned_files": scanned,
            "defaults": len(current),
            "pinned": len(pins),
            "diffs": diffs,
            "parse_errors": errors,
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ok"] else 1
    except Exception as exc:
        print(json.dumps({"ok": False,
                          "error": f"{type(exc).__name__}: {exc}"},
                         indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
