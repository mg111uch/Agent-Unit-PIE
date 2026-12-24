"""Idempotent graph migrations: boundaries, dict contracts, catalogue refs."""
from __future__ import annotations

import copy
import json
import os
import re
from collections import defaultdict

from workflow_common import (PRIORITY_ENDS, graph_kind, node_id, node_nodes_edges,
                             norm_target, raw_edge_rows)

CATALOGUE_LABELS = {
    "agent_sub_graph.json": "SUBGRAPH DEMO", "stock_analyser_dev.json": "STOCK ANALYSER",
    "economic_loop.json": "ECONOMIC LOOP", "logic_port.json": "LOGIC PORT",
    "pattern_lifecycle.json": "PATTERN LIFECYCLE", "artifact_format.json": "ARTIFACT FORMAT",
    "runtime_debug.json": "RUNTIME DEBUG", "data_refresh.json": "DATA REFRESH",
    "file_recovery.json": "FILE RECOVERY", "sm_graph_authoring.json": "SM AUTHORING",
    "evidence_sweep.json": "EVIDENCE SWEEP", "council_cycle.json": "COUNCIL CYCLE",
    "batch_authoring.json": "BATCH AUTHORING", "batch_execution.json": "BATCH EXECUTION",
    "consult_trial.json": "CONSULT TRIAL", "context_pack.json": "CONTEXT PACK",
    "test_suite_trim.json": "TEST SUITE TRIM", "d8prime_mechanism.json": "D8 PRIME",
    "main_agent.json": "MAIN AGENT",
}
START_WORDS = {"start", "entry", "begin", "beginning"}
END_WORDS = {"end", "stop", "done", "exit", "finish"}


def _label_tokens(n, kind):
    if kind == "tuple":
        text = n[1] if len(n) > 1 else ""
    else:
        text = n.get("label") or n.get("goal") or n.get("id") or ""
    return set(re.findall(r"[a-z]+", str(text).lower()))


def _apply_start_end(data, workflows_dir=None):
    """Idempotently add missing entry/exit nodes; returns True if changed.

    Existing semantic boundaries such as `n13` labelled "Session START" or a
    plain root/sink pair are preserved without renaming original ids.
    """
    kind = graph_kind(data)
    if kind not in ("tuple", "dict"):
        return False
    changed = False
    nodes = data.get("nodes") or []
    ids = [node_id(n, kind) for n in nodes]
    lowers = {i.lower() for i in ids}
    _, _, pairs = node_nodes_edges(data)
    incoming = {i: 0 for i in ids}
    outgoing = {i: 0 for i in ids}
    for a, b in pairs:
        incoming[b] += 1
        outgoing[a] += 1
    roots = [i for i in ids if incoming[i] == 0] or ([ids[0]] if ids else [])
    sinks = [i for i in ids if outgoing[i] == 0] or ([ids[-1]] if ids else [])
    by_id = {node_id(n, kind): n for n in nodes}
    has_start = ("start" in lowers or
                 any(_label_tokens(by_id.get(r), kind) & START_WORDS for r in roots))
    has_end = (any(e in lowers for e in PRIORITY_ENDS) or
               any(_label_tokens(by_id.get(s), kind) & END_WORDS for s in sinks))
    if has_start and has_end:
        return False
    if kind == "tuple":
        xs = [float(n[4]) for n in nodes if len(n) > 5] or [250]
        ys = [float(n[5]) for n in nodes if len(n) > 5] or [60]
        if not has_start:
            nodes.insert(0, ["start", "START", "ellipse", "#d4f0c0",
                             round(min(xs)), round(min(ys) - 90), 150, 60])
            for r in roots:
                data.setdefault("edges", []).append(["start", r, "", []])
            changed = True
        if not has_end:
            nodes.append(["end", "END", "ellipse", "#f0c0c0",
                          round(max(xs)), round(max(ys) + 90), 150, 60])
            for s in sinks:
                data.setdefault("edges", []).append([s, "end", "", []])
            changed = True
        return changed
    xs = [float(n.get("x", 250)) for n in nodes]
    ys = [float(n.get("y", 40)) for n in nodes]
    if not has_start:
        node = {"id": "start", "goal": "Entry boundary for this subgraph",
                "inputs": [], "preconditions": [], "actions": [], "outputs": [],
                "success": ["entered"], "failure": [], "next": roots,
                "x": round(min(xs) if xs else 250), "y": round((min(ys) if ys else 40) - 80),
                "w": 150, "h": 60, "color": "#d4f0c0", "shape": "ellipse"}
        nodes.insert(0, node)
        for r in roots:
            data.setdefault("edges", []).append(["start", r, "", []])
        changed = True
    if not has_end:
        node = {"id": "end", "goal": "Exit boundary for this subgraph",
                "inputs": [], "preconditions": [], "actions": [], "outputs": [],
                "success": ["done"], "failure": [], "next": [],
                "x": round(max(xs) if xs else 250), "y": round((max(ys) if ys else 40) + 100),
                "w": 150, "h": 60, "color": "#f0c0c0", "shape": "ellipse"}
        nodes.append(node)
        for s in sinks:
            data.setdefault("edges", []).append([s, "end", "done", []])
        changed = True
    return changed


def normalize_dict_nodes(data):
    """Repair missing required contract fields on dict-format nodes."""
    if graph_kind(data) != "dict":
        return False
    changed = False
    nodes = data.setdefault("nodes", [])
    data.setdefault("edges", [])
    for n in nodes:
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id", ""))
        if not n.get("goal"):
            base = nid.replace("_", " ").strip().title() or "Node"
            n["goal"] = base
            changed = True
        if not isinstance(n.get("outputs"), list):
            n["outputs"] = [f"{nid}_output"] if nid else []
            changed = True
        if not isinstance(n.get("success"), list):
            n["success"] = ["completed"]
            changed = True
        if not isinstance(n.get("next"), list):
            n["next"] = []
            changed = True
        for k in ("inputs", "preconditions", "actions", "failure"):
            if k in n and not isinstance(n[k], list):
                n[k] = []
                changed = True
    return changed


def _catalogue_id(name):
    stem, _ = os.path.splitext(name)
    safe = "".join(ch if ch.isalnum() else "_" for ch in stem).lower()
    return "g_cat_" + safe


def _connect_agent_graph(data, graph_names):
    """Add missing catalogue refs as a disconnected non-flow side lane."""
    if graph_kind(data) != "tuple":
        return False
    nodes = data["nodes"]
    existing = {norm_target(node_ref) for node_ref in
                (n[8] if len(n) > 8 else "" for n in nodes) if node_ref}
    missing = sorted(n for n in graph_names if n != "Agent_graph.json" and n not in existing)
    if not missing:
        return False
    used = {str(n[0]) for n in nodes}
    cat_nodes = [n for n in nodes if str(n[0]).startswith("g_cat_")]
    start_idx = len(cat_nodes)
    main_nodes = [n for n in nodes if not str(n[0]).startswith("g_cat_") and len(n) > 5]
    max_y = max((float(n[5]) for n in main_nodes), default=2000)
    base_y = max_y + 220
    for i, name in enumerate(missing):
        idx = start_idx + i
        stem, _ = os.path.splitext(name)
        nid = _catalogue_id(name)
        while nid in used:
            nid += "_x"
        used.add(nid)
        label = CATALOGUE_LABELS.get(name, stem.replace("_", " ").upper()[:22])
        col, row = idx % 5, idx // 5
        nodes.append([nid, label, "rect", "#d0d7ff",
                      250 + col * 230, base_y + row * 110, 190, 70, name])
    return True


def migrate_workflows(workflows_dir: str, write: bool = True) -> dict:
    """Idempotent migration: boundaries, dict contracts + catalogue refs."""
    names = sorted(f for f in os.listdir(workflows_dir) if f.lower().endswith(".json"))
    graph_names, loaded, changed = [], {}, []
    for name in names:
        path = os.path.join(workflows_dir, name)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        if graph_kind(data) == "other":
            continue
        graph_names.append(name)
        loaded[name] = copy.deepcopy(data)
        touched = _apply_start_end(data, workflows_dir)
        if normalize_dict_nodes(data):
            touched = True
        if touched:
            changed.append(name)
        loaded[name] = data
    if "Agent_graph.json" in loaded:
        if _connect_agent_graph(loaded["Agent_graph.json"], graph_names):
            if "Agent_graph.json" not in changed:
                changed.append("Agent_graph.json")
    if write:
        for name in changed:
            path = os.path.join(workflows_dir, name)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(loaded[name], f, indent=2, ensure_ascii=False)
                f.write("\n")
    return {"ok": True, "changed": sorted(changed)}
