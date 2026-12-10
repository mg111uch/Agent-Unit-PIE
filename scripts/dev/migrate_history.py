#!/usr/bin/env python3
"""One-time migration: make kernel the active development-history source.

1. Enrich existing `iteration_log` nodes with each entry's full markdown body.
2. Add pre-kernel seed entries as `iteration_seed` nodes.
3. Register PLAN_STATE.md handouts as `handout_log` nodes + timeline events.
4. Regenerate `04_iteration_log.md` as a derived view.

    conda run -n myenv python scripts/dev/migrate_history.py --write
"""
from __future__ import annotations

import argparse
import re
import sys

import kernel_history as kh
from argu_god.engine import topic_store as ts

SEED = re.compile(r"^### ((?:\d{4}-\d{2}-\d{2})|\(undated in sources\)) — (.+)$")


def parse_seeds() -> list[dict]:
    lines = kh.LOG.read_text(encoding="utf-8").splitlines()
    out, i = [], 0
    while i < len(lines):
        m = SEED.match(lines[i].strip())
        if not m:
            i += 1
            continue
        date, title = m.group(1), m.group(2).strip()
        j = i + 1
        body = []
        while j < len(lines) and not lines[j].startswith(("## ", "### ")):
            body.append(lines[j])
            j += 1
        text = "\n".join(body).strip()
        out.append({
            "name": f"Seed — {date} — {title}", "side": "argument",
            "type": "argument", "premise": text[:300] or title,
            "confidence": 1.0,
            "sources": [f"system_devpt_reports/04_iteration_log.md#{date}"],
            "metadata": {"kind": "iteration_seed", "date": date,
                         "title": title, "body": text},
        })
        i = j
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--skip-handouts", action="store_true")
    a = ap.parse_args(argv)
    iterations = kh.parse_iterations()
    seeds = parse_seeds()
    if not a.write:
        print(f"DRY RUN — enrich {len(iterations)} iteration nodes, "
              f"add {len(seeds)} seed nodes, register handouts; no writes")
        return 0

    ts.hydrate()
    enriched = 0
    for node in iterations:
        try:
            ts.update_node(kh.TOPIC, node["name"],
                           metadata={"body": node["metadata"]["body"]},
                           write=False)
            enriched += 1
        except ts.TopicStoreError:
            pass  # entry not imported yet; record_iteration writes full body
    ts.write_export(kh.TOPIC)
    seeds_result = kh.write_nodes(seeds, emit=False)
    print(f"enriched={enriched} seeds={seeds_result.get('added', 0)}")

    if not a.skip_handouts:
        import import_plan_state
        print("handouts:", import_plan_state.main(["--write"]))

    import render_iteration_log
    render_iteration_log.render(write=True)
    print("regenerated", kh.LOG.relative_to(kh.ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
