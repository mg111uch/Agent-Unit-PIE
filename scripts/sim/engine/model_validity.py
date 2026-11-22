"""H14 model-validity report.

    conda run -n myenv python scripts/sim/engine/model_validity.py
    conda run -n myenv python scripts/sim/engine/model_validity.py --n 256 --json

Writes `data/reports/model_validity.json` and
`system_devpt_reports/populaDyn_simu/ext/docs/unsourced_parameters.md`.
Sections: registry, range policy, reachability, welfare independence and
start attribution. Everything here is a scenario diagnostic; no number is an
observation or an anchor.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import packs, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    range_policy, reachability, start_attribution, welfare_independence)

OUT = ROOT / "data" / "reports" / "model_validity.json"
DOC_DIR = ROOT / "system_devpt_reports" / "populaDyn_simu" / "ext" / "docs"
DOC = DOC_DIR / "unsourced_parameters.md"


def build(n: int, horizon: int, seed: int) -> Dict[str, Any]:
    cfg = packs.build("urban")[0]
    meta = registry.report()
    policy = range_policy.attainability(cfg, n=n, seed=seed)
    policy["unsourced_variance"] = range_policy.unsourced_variance_share(
        cfg, n_base=max(16, n // 2), seed=seed + 4)
    return {
        "label": "MECHANISTIC_SCENARIO",
        "not_data": True,
        "registry": meta,
        "range_policy": policy,
        "reachability": reachability.audit(cfg, n=n, seed=seed),
        "welfare_independence": welfare_independence.analyse(horizon=horizon),
        "start_attribution": start_attribution.analyse(horizon=horizon),
    }


def write_doc(path: Path = DOC) -> Path:
    params = registry.parameters()
    meta = registry.report()
    lines = [
        "# Unsourced model parameters (H14)",
        "",
        f"{meta['unsourced']} of {meta['total']} parameters are `unsourced` "
        f"({meta['share_unsourced']:.0%}). A parameter becomes sourced only when "
        "a fetched document **and** its retrieval are recorded; no citation is "
        "invented here.",
        "",
        "Ask for each row: is there a defensible source for this range? If not, "
        "the 100x/1000x results rest on assumption. Ranges are the widened "
        "H03/H10 sweep envelope, not source-based bounds.",
        "",
    ]
    for kind in sorted({e.get("kind", "model") for e in params.values()}):
        rows = [(k, e) for k, e in sorted(params.items())
                if e.get("kind", "model") == kind]
        lines += [f"## {kind} ({len(rows)})", "",
                  "| parameter | unit | range | rationale |",
                  "|---|---|---|---|"]
        for name, e in rows:
            rng = e.get("range")
            rng = "—" if not rng else f"[{rng[0]:g}, {rng[1]:g}]"
            unit = str(e.get("unit") or "—").replace("|", "/")
            why = str(e.get("rationale") or "").replace("|", "/")
            lines.append(f"| `{name}` | {unit} | {rng} | {why} |")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=128)
    ap.add_argument("--horizon", type=int, default=50)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = build(args.n, args.horizon, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=float) + "\n")
    doc = write_doc()
    if args.json:
        print(json.dumps(report, indent=1, default=float))
    else:
        print(f"registry: {report['registry']['unsourced']}/"
              f"{report['registry']['total']} unsourced")
        print(range_policy.render(report["range_policy"]))
        print()
        print(reachability.render(report["reachability"]))
        print()
        print(welfare_independence.render(report["welfare_independence"]))
        print()
        print(start_attribution.render(report["start_attribution"]))
        print(f"\nwrote {out.relative_to(ROOT)} and {doc.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
