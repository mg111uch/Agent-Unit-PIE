"""H74+: tool dormancy / utility report (generated, do not hand-edit).

Joins the live tool registry against kernel.db `tool_stats` and renders
system_devpt_reports/agent_core/tool_usage_stats.md: per-pack
registered/called/never-called counts, never-called and rarely-called
lists, top utility, output cost per call, error leaders, and stale
stat rows (renamed/test-ghost tools). A fingerprint of the stats rows
is embedded so `--check` can detect staleness without timestamp churn.

    conda run -n myenv python scripts/dev/tool_dormancy.py [--write|--check]

Default (no flag) writes the report. --check exits 1 when the committed
report's fingerprint differs from current stats (CI should NOT gate on
this — stats move every session; the batch-close workflow node in
batch_execution.json owns regeneration).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "system_devpt_reports/agent_core/tool_usage_stats.md"
MCP_ALWAYS = {"meta", "search", "chain"}


def _fingerprint(stats: dict) -> str:
    blob = json.dumps(
        {k: [v["calls"], v["out"], v["errs"]] for k, v in sorted(stats.items())},
        sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _parse_prev(text: str):
    """(never_called_set, (never_n, called_n)) from a previous report."""
    import re
    never: set[str] = set()
    in_never = False
    for ln in (text or "").splitlines():
        if ln.startswith("## Never called"):
            in_never = True
            continue
        if in_never and ln.startswith("## "):
            break
        if in_never and ln.startswith("- **"):
            never.update(re.findall(r"`([^`]+)`", ln))
    m = re.search(r"Never called: (\d+) · called: (\d+)", text or "")
    totals = (int(m.group(1)), int(m.group(2))) if m else None
    return never, totals


def delta_lines(prev_never, cur_never, prev_totals, cur_totals) -> list[str]:
    """H74 #5: dormancy delta vs previous report (pure, testable)."""
    if prev_totals is None and not prev_never:
        return ["## Delta since last report", "",
                "Baseline report (no previous report to diff against).", ""]
    newly_dormant = sorted(set(cur_never) - set(prev_never))
    # Retired (unregistered since last report) are neither dormant nor
    # active — the caller passes only still-registered diffs via cur set;
    # prev-only names that vanished from the registry surface separately.
    newly_active = sorted(set(prev_never) - set(cur_never))
    out = ["## Delta since last report", ""]
    if prev_totals:
        out.append(f"Never-called {prev_totals[0]} → {cur_totals[0]} · "
                   f"called {prev_totals[1]} → {cur_totals[1]}.")
    out.append(f"Newly dormant ({len(newly_dormant)}): "
               + (", ".join(f"`{n}`" for n in newly_dormant) or "none") + ".")
    out.append(f"Newly active ({len(newly_active)}): "
               + (", ".join(f"`{n}`" for n in newly_active) or "none") + ".")
    out.append("")
    return out


def reconcile_counts(pie_registered: int, native_file_n: int, called: int,
                     never_n: int, exposed_registered: int,
                     stale_ghosts: int, catalog_registered=None,
                     catalog_exposed=None) -> dict:
    """OPT-G01: one denominator truth. Guards: called+never == pie
    registered; total == pie + native-file; catalog headline (if given)
    must match computed total/exposed. Ghost rows are counted apart,
    never silently folded into any denominator."""
    total = pie_registered + native_file_n
    checks = {
        "called_plus_never_eq_pie": called + never_n == pie_registered,
        "total_eq_pie_plus_native": total == pie_registered + native_file_n,
    }
    if catalog_registered is not None:
        checks["catalog_registered_matches"] = catalog_registered == total
    if catalog_exposed is not None:
        checks["catalog_exposed_matches"] = catalog_exposed == exposed_registered
    return {"total_registered": total, "pie_registered": pie_registered,
            "native_file": native_file_n, "called": called,
            "never": never_n, "exposed_registered": exposed_registered,
            "stale_ghosts": stale_ghosts, "checks": checks,
            "ok": all(checks.values())}


def _catalog_headline(text: str):
    import re
    m = re.search(r"Registered tools:\s*(\d+).*?MCP-exposed here:\s*(\d+)",
                  text or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def build_report(tools: dict, cats: dict, stats: dict, packs: dict,
                 prev_text: str = "", exposed: set | None = None,
                 catalog_text: str = "") -> str:
    """Pure report builder (unit-testable with synthetic inputs).

    CAT_FILE tools are excluded from dormancy denominators: the file pack
    is never MCP-exposed (mcp_server._FILE_NEVER_EXPOSED) because OpenCode
    serves file ops natively when connected via MCP — their usage stats
    measure the native host, not pie adoption (operator rule 2026-12-18).
    """
    exposed = MCP_ALWAYS if exposed is None else exposed
    native_file = sorted(n for n in tools if cats.get(n) == "file")
    tools = {n: v for n, v in tools.items() if cats.get(n) != "file"}
    by_cat: dict[str, list[str]] = defaultdict(list)
    for name in tools:
        by_cat[cats.get(name, "?")].append(name)
    never = sorted(n for n in tools if n not in stats)
    rare = sorted(((stats[n]["calls"], n) for n in tools
                   if n in stats and stats[n]["calls"] <= 2))
    total_calls = sum(s["calls"] for s in stats.values())
    total_out = sum(s["out"] for s in stats.values())
    lines = [
        "<!-- generated by scripts/dev/tool_dormancy.py; do not hand-edit. "
        "Regenerate: conda run -n myenv python scripts/dev/tool_dormancy.py -->",
        f"<!-- stats_fingerprint: {_fingerprint(stats)} -->",
        "",
        "# Tool Usage Stats — dormancy & utility",
        "",
        f"Registered tools: {len(tools)} · categories: {len(by_cat)} · "
        f"lifetime calls recorded: {total_calls} · output chars: {total_out:,}. "
        f"Never called: {len(never)} · called: {len(tools) - len(never)}.",
        "",
        "## Packs (config `tool_packs` vs effective MCP exposure)",
        "",
        "| Pack | Config | MCP-exposed here | Registered | Ever called | Never |",
        "|---|---|---|---|---|---|",
    ]
    for cat in sorted(by_cat):
        names = by_cat[cat]
        called = sum(1 for n in names if n in stats)
        lines.append(
            f"| {cat} | {'ON' if packs.get(cat) else 'off'} | "
            f"{'yes' if cat in exposed else 'no'} | {len(names)} | "
            f"{called} | {len(names) - called} |")
    if native_file:
        lines += ["", f"Excluded from dormancy verdicts ({len(native_file)} "
                      "native file tools): CAT_FILE is never MCP-exposed — "
                      "OpenCode serves file ops natively via MCP, so their "
                      "stats are not a pie-adoption signal: "
                      + ", ".join(f"`{n}`" for n in native_file) + ".", ""]
    # OPT-G01 denominator reconciliation (kills 93/96/105 drift)
    ghosts = sorted(set(stats) - set(tools) - set(native_file))
    exposed_registered = sum(len(by_cat[c]) for c in exposed if c in by_cat)
    cat_reg, cat_exp = _catalog_headline(catalog_text)
    rec = reconcile_counts(len(tools), len(native_file),
                           len(tools) - len(never), len(never),
                           exposed_registered, len(ghosts),
                           cat_reg, cat_exp)
    lines += ["", "## Denominator reconciliation (OPT-G01)", "",
              f"- total_registered(incl. native file): {rec['total_registered']} "
              f"= pie_registered {rec['pie_registered']} + native_file "
              f"{rec['native_file']} · called {rec['called']} + never "
              f"{rec['never']} == pie_registered · MCP-exposed_registered: "
              f"{rec['exposed_registered']} · stale_ghost_rows: "
              f"{rec['stale_ghosts']} ({', '.join(ghosts) or 'none'}).",
              f"- catalog_headline: registered={cat_reg} exposed={cat_exp} "
              f"· reconciliation_ok: {str(rec['ok']).lower()} "
              f"(checks: {rec['checks']}).", ""]
    prev_never, prev_totals = _parse_prev(prev_text)
    retired = sorted(set(prev_never) - set(tools))
    still_registered_prev_never = {n for n in prev_never if n in tools}
    lines += [""] + delta_lines(still_registered_prev_never, set(never), prev_totals,
                                 (len(never), len(tools) - len(never)))
    if retired:
        lines.append(f"Retired since last report ({len(retired)}): "
                     + ", ".join(f"`{n}`" for n in retired) + ".")
        lines.append("")
    lines += ["", "## Never called (registered, zero stats)", ""]
    by_cat_never: dict[str, list[str]] = defaultdict(list)
    for n in never:
        by_cat_never[cats.get(n, "?")].append(n)
    for cat in sorted(by_cat_never):
        lines.append(f"- **{cat}** ({len(by_cat_never[cat])}): "
                     + ", ".join(f"`{n}`" for n in by_cat_never[cat]))
    lines += ["", "## Rarely called (≤2 lifetime calls)", ""]
    for cnt, n in rare:
        lines.append(f"- `{n}` [{cats.get(n, '?')}] calls={cnt} out={stats[n]['out']:,}")
    lines += ["", "## Top utility (by calls)", "",
              "| Tool | Calls | Output chars | Errors | Category |",
              "|---|---|---|---|---|"]
    for n, s in sorted(stats.items(), key=lambda kv: -kv[1]["calls"])[:15]:
        if n in tools:
            lines.append(f"| `{n}` | {s['calls']} | {s['out']:,} | {s['errs']} | "
                         f"{cats.get(n, '?')} |")
    lines += ["", "## Highest output cost per call", "",
              "| Tool | Chars/call | Calls | Total chars |", "|---|---|---|---|"]
    for n, s in sorted(stats.items(),
                       key=lambda kv: -(kv[1]["out"] / max(1, kv[1]["calls"])))[:10]:
        if n in tools:
            lines.append(f"| `{n}` | {s['out'] / max(1, s['calls']):,.0f} | "
                         f"{s['calls']} | {s['out']:,} |")
    lines += ["", "## Error leaders", ""]
    err_lines = [f"- `{n}` errs={s['errs']}/{s['calls']}"
                 for n, s in sorted(stats.items(), key=lambda kv: -kv[1]["errs"])[:8]
                 if s["errs"]]
    lines += err_lines or ["- none"]
    lines += ["", "## Stale stat rows (no registered tool — renamed/test ghosts)", ""]
    stale = sorted(set(stats) - set(tools))
    lines += [f"- `{n}` calls={stats[n]['calls']}" for n in stale] or ["- none"]
    lines += ["",
              "## Reading this report",
              "",
              "- Dormant-by-design: packs gated off in config and/or "
              "deny-listed in the harness (`opencode.json` permissions) "
              "are not defects; they are unreachable here by policy.",
              "- Dormant-by-displacement: exposed tools with zero calls "
              "where a shell/native equivalent won (chains, gate_loop) — "
              "candidates for graph actions or retirement.",
              "- Regenerated at batch close by the `tool_audit` node in "
              "`data/workflows/batch_execution.json`.",
              ""]
    return "\n".join(lines)


def exposed_categories() -> set:
    """Ground-truth MCP exposure via the single source in tools.exposure
    (ARCH-D04; was a hand-mirrored copy here that drifted)."""
    sys.path.insert(0, str(ROOT / "codebase"))
    from agent_core.tools.exposure import exposed_categories as _exposed
    return _exposed()


def _live_inputs():
    sys.path.insert(0, str(ROOT / "codebase"))
    from agent_core.tools import registry
    from agent_core.config import _CONFIG
    tools = dict(getattr(registry, "_tools", {}))
    cats = dict(getattr(registry, "_categories", {}))
    con = sqlite3.connect(f"file:{ROOT}/data/kernel.db?mode=ro", uri=True)
    stats = {}
    for name, cnt, dur, errs, out_c, tok, in_c in con.execute(
            "SELECT tool_name, call_count, total_duration_ms, error_count,"
            " output_chars, token_estimate, input_chars FROM tool_stats"):
        stats[name] = dict(calls=cnt, dur=dur, errs=errs, out=out_c,
                           tok=tok, inp=in_c)
    # registry._tools counts natively-registered tools; stored chains
    # (mined) register separately — include their names from stats join
    # only if the registry missed them (they appear in chains category).
    packs = _CONFIG.get("tool_packs") or {}
    if isinstance(packs, list):
        packs = {p: True for p in packs}
    return tools, cats, stats, packs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="write the report (default)")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if the committed report fingerprint is stale")
    a = ap.parse_args(argv)
    tools, cats, stats, packs = _live_inputs()
    prev_text = OUT.read_text() if OUT.is_file() else ""
    catalog_path = ROOT / "system_devpt_reports/agent_core/TOOL_CATALOG.md"
    catalog_text = catalog_path.read_text(encoding="utf-8", errors="ignore") \
        if catalog_path.is_file() else ""
    report = build_report(tools, cats, stats, packs, prev_text=prev_text,
                          exposed=exposed_categories(),
                          catalog_text=catalog_text)
    if a.check:
        current = OUT.read_text() if OUT.is_file() else ""
        m = re_fp(current)
        live = _fingerprint(stats)
        if m != live:
            print(f"tool_usage_stats STALE (file fp={m}, live fp={live}) — "
                  f"regenerate: conda run -n myenv python scripts/dev/tool_dormancy.py")
            return 1
        print("tool_usage_stats current")
        return 0
    OUT.write_text(report, encoding="utf-8")
    print(f"wrote {OUT} ({len(report)} chars)")
    return 0


def re_fp(text: str) -> str:
    import re
    m = re.search(r"stats_fingerprint: ([0-9a-f]+)", text or "")
    return m.group(1) if m else ""


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
