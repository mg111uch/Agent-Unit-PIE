"""H18 parameter-sourcing report.

    conda run -n myenv python scripts/sim/sourcing/h18_sourcing_report.py
    conda run -n myenv python scripts/sim/sourcing/h18_sourcing_report.py --offline

Fetches the public datasets (or verifies the manifest snapshots offline),
derives observed ranges, updates the registry provenance, then measures
all-widened versus hybrid attainability, a one-at-a-time tornado and the
materials-recycling verdict. Writes `data/reports/h18_sourcing.json`.

Everything is a MECHANISTIC_SCENARIO. Blocked sources are reported; no value
is filled from memory.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import eurostat, owid, pwt, world_bank  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext import registry, scenarios  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import sourcing  # noqa: E402

OUT = ROOT / "data" / "reports" / "h18_sourcing.json"
CONFIG = ROOT / "codebase/modules/simulators/popula_dyn/ext/params/model_city.json"
DEFAULT_STAGING = "/tmp/opencode/vault_fetch"


def _fetch_all(store: VaultStore, staging: str, offline: bool):
    results = {}
    results[pwt.SPEC.source_id] = pwt.fetch(store, staging, offline=offline)
    for code in world_bank.INDICATORS:
        result = world_bank.fetch(store, staging, code, offline=offline)
        results[result["source_id"]] = result
    results[eurostat.SPEC.source_id] = eurostat.fetch(
        store, staging, offline=offline)
    results.update(owid.fetch(store, staging, offline=offline))
    return results


def _parse(store: VaultStore, fetched, source_id: str, result) -> dict:
    if not result.get("path"):
        raise FileNotFoundError(f"{source_id}: no manifest snapshot")
    path = Path(result["path"])
    if source_id == pwt.SPEC.source_id:
        return pwt.load(path)
    if source_id == eurostat.SPEC.source_id:
        return eurostat.parse(path)
    if source_id == owid.CRUDE_BIRTH.source_id:
        return owid.parse(path, "Birth rate")
    if source_id.startswith("wdi_"):
        return world_bank.parse(path)
    raise KeyError(f"no parser for {source_id}")


def _extra(store: VaultStore, fetched) -> dict:
    lcoe = fetched[owid.LCOE.source_id]
    capacity = fetched[owid.SOLAR_CAPACITY.source_id]
    if not (lcoe.get("path") and capacity.get("path")):
        return {}
    return {owid.LCOE.source_id: owid.world_pair(lcoe["path"],
                                                capacity["path"])}


def run(args) -> dict:
    store = VaultStore()
    fetched = _fetch_all(store, args.staging, args.offline)
    blocked_sources = {sid: res.get("error") or res.get("status")
                       for sid, res in fetched.items()
                       if not res.get("path")}
    parsed = {}
    for sid, result in fetched.items():
        if result.get("path") and sid not in (
                owid.LCOE.source_id, owid.SOLAR_CAPACITY.source_id):
            try:
                parsed[sid] = _parse(store, fetched, sid, result)
            except Exception as exc:  # blocked at parse time, not memory
                blocked_sources[sid] = f"parse failed: {exc}"
    extras = _extra(store, fetched)
    if extras:
        parsed[owid.LCOE.source_id] = {"ok": True}

    sources = sourcing.load_sources()
    available = {name: item for name, item in sources["parameters"].items()
                 if item["source_id"] in parsed}
    blocked_parameters = dict(sources.get("blocked") or {})
    for name, item in sources["parameters"].items():
        if name not in available:
            blocked_parameters[name] = (
                f"source {item['source_id']} unavailable at fetch time")
    ranges = sourcing.derive_ranges(parsed, extras, {**sources,
                                                    "parameters": available})

    manifest = store.manifest()
    changed = ({} if args.no_registry
               else sourcing.apply_to_registry(ranges, manifest))
    meta = registry.report()
    if args.no_registry:
        meta = {**meta, "sourced": len(ranges),
                "unsourced": meta["total"] - len(ranges),
                "share_unsourced": round(
                    1.0 - len(ranges) / meta["total"], 4)}

    config = scenarios.load_config(CONFIG)
    sourcing_map = {name: item["source_range"] for name, item in ranges.items()}
    rank = sourcing.rank(config, n_base=args.n_base, seed=args.seed)
    attr = sourcing.attainability(config, sourcing_map, n=args.n,
                                  seed=args.seed + 1)
    torn = sourcing.tornado(config, sourcing_map, n=args.n, seed=args.seed + 2)
    materials = sourcing.materials_check(
        attr["required_recycling_widened"],
        ranges.get("materials_recycling")
        or {"observed": {"min": None, "max": None}, "source_range": [None, None]})

    report = {
        "label": "MECHANISTIC_SCENARIO",
        "not_data": True,
        "not_policy_advice": True,
        "version": sources["version"],
        "total_parameters": meta["total"],
        "sourced_count": meta["sourced"],
        "percent_sourced": round(100.0 * meta["sourced"] / meta["total"], 2),
        "sourced_parameters": sorted(ranges),
        "widened_definition": ("H03 config ranges plus "
                               "birth_rate/death_rate/labor_participation/"
                               "transition_urbanization"),
        "registry_changes": changed,
        "sources": {sid: {k: res.get(k) for k in
                          ("status", "url", "sha256", "retrieved_at",
                           "license", "http_status", "bytes")}
                    for sid, res in fetched.items()},
        "blocked_sources": blocked_sources,
        "blocked_parameters": blocked_parameters,
        "ranges": ranges,
        "ranking": {"design": rank["design"],
                    "evaluations": rank["evaluations"],
                    "top": rank["top"], "selected": rank["selected"],
                    "dropped": rank["dropped"],
                    "indices": {k: rank["indices"][k]
                                for k in rank["ranking"]}},
        "variance_share": sourcing.variance_share(rank, sourcing_map),
        "attainability": {k: v for k, v in attr.items()},
        "tornado": torn,
        "materials": materials,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--staging", default=DEFAULT_STAGING)
    parser.add_argument("--n-base", type=int, default=64)
    parser.add_argument("--n", type=int, default=320)
    parser.add_argument("--seed", type=int, default=19)
    parser.add_argument("--no-registry", action="store_true")
    args = parser.parse_args()
    report = run(args)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    print(sourcing.render(report))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
