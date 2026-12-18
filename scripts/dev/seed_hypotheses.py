#!/usr/bin/env python3
"""Parse system_devpt_reports/*/status.md and seed capability/gap hypotheses."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "codebase"))

from kernel.hypothesis.hypothesis_engine import hypothesis_engine
from scripts.lib.citations import (
    extract_section,
    parse_capabilities_from_lines,
    parse_gaps_from_lines,
    discover_status_files,
    extract_module_name,
)


def seed_all(engine=None):
    if engine is None:
        engine = hypothesis_engine

    stats = {"capabilities": 0, "gaps": 0}
    status_files = discover_status_files()

    for sf in status_files:
        module = extract_module_name(sf)
        text = sf.read_text(encoding="utf-8")

        caps_text = extract_section(text, "Current Capability")
        gaps_text = extract_section(text, "Known Gaps")

        caps = parse_capabilities_from_lines(caps_text)
        gaps = parse_gaps_from_lines(gaps_text)

        cap_prefix = f"cap_{module}"
        for i, (desc, filepath, funcname, citation_raw) in enumerate(caps, 1):
            hid = f"{cap_prefix}_{i}"
            metadata = {"source_file": str(sf.relative_to(PROJECT_ROOT))}
            if filepath:
                metadata["evidence_path"] = filepath
            if funcname:
                metadata["evidence_symbol"] = funcname
            metadata["evidence_raw"] = citation_raw
            existing = engine.get_hypothesis(hid)
            if existing:
                existing.title = desc
                existing.metadata.update(metadata)
            else:
                engine.create_hypothesis(
                    hypothesis_id=hid,
                    title=desc,
                    description=desc,
                    hypothesis_type="capability_claim",
                    category="system_status",
                    metadata=metadata,
                )
            stats["capabilities"] += 1

        gap_prefix = f"gap_{module}"
        for i, (desc, severity) in enumerate(gaps, 1):
            hid = f"{gap_prefix}_{i}"
            metadata = {
                "severity": severity,
                "source_file": str(sf.relative_to(PROJECT_ROOT)),
            }
            existing = engine.get_hypothesis(hid)
            if existing:
                existing.title = desc
                existing.metadata.update(metadata)
            else:
                h = engine.create_hypothesis(
                    hypothesis_id=hid,
                    title=desc,
                    description=desc,
                    hypothesis_type="known_gap",
                    category="system_status",
                    metadata=metadata,
                )
                # H87: creation can return a contradiction-blocked dict
                # instead of a Hypothesis — guard the status assignment.
                if isinstance(h, dict):
                    if h.get("blocked"):
                        stats["gaps_blocked"] = stats.get("gaps_blocked", 0) + 1
                else:
                    h.status = "uncertain"
            stats["gaps"] += 1

    return stats


def main():
    quiet = "--quiet" in sys.argv or "-q" in sys.argv
    output_json = "--json" in sys.argv
    for flag in ("--quiet", "-q", "--json"):
        while flag in sys.argv:
            sys.argv.remove(flag)

    import logging
    if quiet:
        logging.getLogger("agent_unit_pie").setLevel(logging.WARNING)
        logging.getLogger("agent_unit_pie.hypothesis_engine").setLevel(logging.WARNING)
        logging.getLogger("agent_unit_pie").handlers.clear()

    stats = seed_all()
    total = hypothesis_engine.stats()
    if output_json:
        import json
        hyps = [{"id": h.hypothesis_id, "type": h.hypothesis_type,
                 "status": h.status, "title": h.title,
                 "evidence_path": h.metadata.get("evidence_path", ""),
                 "evidence_symbol": h.metadata.get("evidence_symbol", "")}
                for h in sorted(hypothesis_engine.hypotheses.values(), key=lambda x: x.hypothesis_id)]
        print(json.dumps({
            "capabilities_seeded": stats["capabilities"],
            "gaps_seeded": stats["gaps"],
            "total_hypotheses": total["total_hypotheses"],
            "hypotheses": hyps,
        }, separators=(",", ":")))
    else:
        print(f"Seeded {stats['capabilities']} capability claims, {stats['gaps']} known gaps from {len(discover_status_files())} files")
        print(f"Engine total: {total['total_hypotheses']} hypotheses")
        if not quiet:
            for hid in sorted(hypothesis_engine.hypotheses):
                h = hypothesis_engine.hypotheses[hid]
                ev = h.metadata.get("evidence_symbol", "")
                extra = h.metadata.get("evidence_path", "")
                print(f"  {hid:20s}  [{h.hypothesis_type:17s}]  {h.status:10s}  {h.title[:60]}")
                if ev:
                    print(f"  {'':20s}  evidence: {extra}:{ev}()")


if __name__ == "__main__":
    main()
