"""Write and print the H11 LOO-vs-pool-size report.

    conda run -n myenv python scripts/sim/discovery/loo_pool_size.py
    conda run -n myenv python scripts/sim/discovery/loo_pool_size.py --repeats 200 --json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import loo_pool  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402


def render(payload: Dict[str, Any]) -> str:
    lines = [f"LOO ERROR vs POOL SIZE ({payload['repeats']} draws, "
             f"seed {payload['seed']})", ""]
    for field, entry in sorted(payload["fields"].items()):
        if entry.get("status") != "ok":
            lines.append(f"{field:30} rejected ({entry.get('reason')})")
            continue
        full = entry["full_pool"]
        lines.append(f"{field:30} donors {entry['donors']:2}  "
                     f"full LOO MAPE {full['mape']:.3f}  "
                     f"coverage {full['coverage']:.2f}")
        for point in entry["curve"]:
            tiers = " ".join(f"{t[-1]}:{v['mape']:.2f}"
                             for t, v in sorted(point["by_tier"].items()))
            lines.append(f"  n={point['size']:2}  MAPE "
                         f"{point['mape']:.3f} +/- {point['mape_sd']:.3f}"
                         f"   tiers {tiers or '--'}")
    lines += ["", payload["note"]]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default="")
    ap.add_argument("--repeats", type=int, default=loo_pool.REPEATS)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    store = VaultStore(args.root or None)
    payload = loo_pool.run(store, repeats=args.repeats)
    payload["generated_at"] = datetime.now(timezone.utc).isoformat()
    path = store.root / "loo_pool_report.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)
    print(json.dumps(payload, indent=1) if args.json else render(payload))
    print(f"\nwritten: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
