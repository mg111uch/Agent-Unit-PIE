"""H33 task 5: final research report assembly (plain language, no marketing).

Reads only stored H31/H32/H33 reports. `MECHANISTIC_SCENARIO` throughout; a
failed gate is never described as a prediction.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping

ROOT = Path(__file__).resolve().parents[6]
REPORTS = ROOT / "data" / "reports"
DOCS = ROOT / "docs"


def _doc(name: str) -> Dict[str, Any]:
    path = REPORTS / name
    return json.loads(path.read_text()) if path.is_file() else {}


def build() -> Dict[str, Any]:
    h31 = _doc("h31_gates.json")
    h32 = _doc("h32_extensions.json")
    city = _doc("h33_city.json")
    world = _doc("h33_world.json")
    stress = _doc("h33_stress.json")
    entry = _doc("h33_entry_criteria.json")
    gaps = _doc("model_gaps.json")
    frontier = _doc("h32_frontier.json")
    adopted = list(h32.get("admitted") or [])
    stamp = dict(h31.get("core_v2_stamp") or {})
    return {
        "version": "h33-v1", "label": "MECHANISTIC_SCENARIO",
        "stamp": {"core_v2": stamp.get("gates_passed_valid"),
                  "extended_v1": (h31.get("extended_v1_stamp") or {})
                  .get("gates_passed_valid"),
                  "n_valid": stamp.get("n_valid", 11),
                  "invalid": stamp.get("invalid_gates", [])},
        "admitted_extensions": adopted,
        "frontier": frontier.get("rows") or [],
        "city": city, "world": world, "stress": stress, "entry": entry,
        "gaps": {"count": gaps.get("count"),
                 "status_counts": gaps.get("status_counts") or {}},
        "data_driven": ["Nine H31 calibration targets from PWT/WDI free "
                        "1970-1989 slices", "H25 recession frequency/depth "
                        "from the train country fold", "H19 world totals and "
                        "H27 UNEP material balance"],
        "assumed": ["Futuristic adoption gain and governance weight (no "
                    "observed comparator)", "Transmission ratios, catch-up "
                    "absorption, frontier gap and resource priors",
                    "World-share threshold; no source sets it"],
        "limitations": [
            "No admitted extension: resource constraints, technology curves, "
            "satiation, shocks and governance stay behind flags.",
            "Delhi and Kanpur anchored paths remain city-invariant; mapped "
            "twin fields beyond population barely move the core.",
            "Kanpur transfer is unavailable (one observed population year).",
            "City material stock and world city materials are missing, not zero.",
            "Gate failures are recorded as model gaps, never tuned away.",
        ],
        "what_would_change": [
            "A free observed series for catch-up, frontier gaps and city "
            "material stocks.",
            "A held-out Kanpur population series for a transfer test.",
            "A second city-calibrated parameter that changes output after "
            "the anchored start is normalised.",
        ],
    }


def render(doc: Mapping[str, Any]) -> str:
    stamp = doc["stamp"]
    lines = [
        "# Final research report", "",
        "All results are `MECHANISTIC_SCENARIO`. This is not a forecast or "
        "policy advice.", "",
        "## Headline", "",
        f"Gate stamp: `core_v2` {stamp['core_v2']} "
        f"(n_valid={stamp['n_valid']}), `extended_v1` {stamp['extended_v1']}. "
        f"Admitted H32 extensions: {doc['admitted_extensions'] or 'none'}.", "",
        "The question was what must be true for a city to reach ~1000x total "
        "GDP in 50 years with a sustainable population. The frontier below "
        "states required conditions, not a predicted path.", "",
        "## Feasibility frontier", "",
        "| Target | Required TFP/yr | Savings | Human capital/yr | "
        "Ratio to observed p90 | World share of 1970 GDP |",
        "|---|---|---|---|---|---|",
    ]
    for row in doc["frontier"]:
        r = row["required_at_posterior_median"]
        ratio = row["ratio_at_posterior_median"]
        lines.append(
            f"| {int(row['target_multiple'])}x | {r['frontier_growth']:.4f} "
            f"| {r['savings_rate']:.4f} | {r['human_capital_rate']:.4f} "
            f"| {ratio['frontier_growth']:.2f}x / "
            f"{ratio['savings_rate']:.2f}x / "
            f"{ratio['human_capital_rate']:.2f}x "
            f"| {row['world_share']['required_share_of_1970_world_gdp']:.2f}x |")
    lines += ["", "Savings hits its scenario cap of 1.0 for both targets; "
              "there is no solution inside the observed savings range.", "",
              "## World-share and target modes", ""]
    for city, row in (doc["world"].get("world_share") or {}).get(
            "cities", {}).items():
        modes = row["target_modes"]
        lines.append(
            f"- {city}: total {modes['total_multiple']:.3f}x, per-capita "
            f"{modes['per_capita_multiple']:.3f}x, world-normalised "
            f"{modes['world_share_normalised_multiple']:.3f}x; anchored run "
            f"{row['anchored_multiple']:.3f}x. Output share "
            f"{row['output']['share_start']:.6f} → "
            f"{row['output']['share_end']:.6f}.")
    lines += ["", "## City calibration", ""]
    for row in doc["city"].get("held_out") or []:
        lines.append(
            f"- cutoff {row['cutoff']} (start {row['start_year']}, "
            f"truth {', '.join(row['truth'])}): engine MAPE "
            f"{row['engine_mape']:.4f} vs trend {row['baseline_mape']:.4f}, "
            f"n={row['n']}.")
    ess = doc["city"].get("effective_sample_size") or {}
    lines += ["", f"Effective sample: {ess.get('test_points')} held-out and "
              f"{ess.get('train_points')} train points across "
              f"{ess.get('n_cutoffs')} cutoffs. "
              f"Kanpur transfer: "
              f"{(doc['city'].get('transfer') or {}).get('status')}.", "",
              "## Governor comparison", "",
              f"Friction-null dual (100x) under recession: "
              f"{doc['stress'].get('friction_null_holdout_dual')}; "
              f"winners: {doc['stress'].get('winners') or 'none'}. "
              "Welfare and worst-off deltas are unavailable in this core.", "",
              "## Entry criteria", ""]
    for row in doc["entry"].get("criteria") or []:
        lines.append(f"- {row['id']}: {'PASS' if row['pass'] else 'FAIL'} — "
                     f"{row['criterion']}")
    lines += ["", f"Start allowed: {doc['entry'].get('start_allowed')}. "
              "Gated agent/governance work stays closed.", "",
              "## Data-driven versus assumed", "",
              "Data-driven: " + "; ".join(doc["data_driven"]) + ".", "",
              "Assumed: " + "; ".join(doc["assumed"]) + ".", "",
              "## Limitations in plain language", ""]
    lines += [f"- {x}" for x in doc["limitations"]]
    lines += ["", "## What would change the conclusion", ""]
    lines += [f"- {x}" for x in doc["what_would_change"]]
    gaps = doc["gaps"]
    lines += ["", f"## Model gaps", "",
              f"{gaps.get('count')} rows: "
              + ", ".join(f"{k} {v}" for k, v in
                          sorted((gaps.get("status_counts") or {}).items()))
              + ".", ""]
    return "\n".join(lines)


def write() -> Path:
    doc = build()
    path = DOCS / "RESEARCH_REPORT.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(doc))
    return path


__all__ = ["build", "render", "write"]
