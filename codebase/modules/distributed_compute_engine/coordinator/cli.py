"""Local coordinator administration CLI (§7)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional

from coordinator.auth import generate_token, write_token_file
from coordinator.config import load_config
from coordinator.database import init_db
from coordinator.models import NODE_ID_PATTERN
from coordinator.services.registry import (NodeExistsError, RegistryService)


def _db_path(args) -> str:
    return str(args.db or load_config().database_path)


def provision_node(args) -> int:
    node_id = str(args.node_id or "").strip()
    if not re.fullmatch(NODE_ID_PATTERN, node_id):
        print("error: invalid node-id", file=sys.stderr)
        return 2
    db_path = _db_path(args)
    init_db(db_path)
    registry = RegistryService(db_path)
    if registry.get_node(node_id) is not None:
        print(f"error: node {node_id!r} already exists; refusing to replace identity",
              file=sys.stderr)
        return 1

    token = generate_token()
    target = Path(args.token_output).expanduser()
    try:
        write_token_file(target, token)
    except FileExistsError:
        print(f"error: token output already exists: {target}; refusing to overwrite",
              file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: cannot write token output: {exc}", file=sys.stderr)
        return 1

    try:
        registry.provision_node(node_id, token=token)
    except NodeExistsError:
        try:
            target.unlink()
        except OSError:
            pass
        print(f"error: node {node_id!r} already exists; refusing to replace identity",
              file=sys.stderr)
        return 1
    except Exception as exc:
        try:
            target.unlink()
        except OSError:
            pass
        print(f"error: provisioning failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"node_id": node_id, "status": "provisioned",
                      "token_output": str(target)}, sort_keys=True))
    return 0


def init_database(args) -> int:
    db_path = _db_path(args)
    init_db(db_path)
    print(json.dumps({"database_path": db_path, "status": "initialized"},
                     sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PIE DCE coordinator CLI")
    parser.add_argument("--db", default=None,
                        help="SQLite path (default: DCE_DATABASE_PATH)")
    sub = parser.add_subparsers(dest="command", required=True)

    provision = sub.add_parser("provision-node",
                               help="create a node identity and one-time token")
    provision.add_argument("--node-id", required=True)
    provision.add_argument("--token-output", required=True)
    provision.set_defaults(func=provision_node)

    init = sub.add_parser("init-db", help="create/verify the SQLite schema")
    init.set_defaults(func=init_database)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
