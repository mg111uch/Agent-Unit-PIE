"""Patch serve.py: aggregated Modules view (source=modules). Idempotent-ish:
asserts each anchor occurs exactly once (first-occurrence for the index default)."""
from pathlib import Path

P = Path("codebase/modules/codebase_atlas/graph/backend/serve.py")
s = P.read_text()

def rep(old, new, count=1):
    global s
    assert s.count(old) >= count, f"anchor missing: {old[:70]!r}"
    s = s.replace(old, new, count)

rep("from .graph_models import GraphData",
    "from .graph_models import (EdgeType, GraphData, GraphEdge, GraphNode,\n"
    "                           GraphType, NodeType)")

helpers = '''

def _node_module(node, graph, root: Path | None) -> str:
    """Owning module name for a unified-graph node (file or its functions)."""
    cur, seen = node, set()
    while cur is not None and cur.id not in seen:
        seen.add(cur.id)
        if getattr(cur.node_type, "value", "") == "file":
            break
        cur = graph.nodes.get(cur.parent_id) if getattr(cur, "parent_id", None) else None
    path_str = str((cur.metadata or {}).get("path", "")) if cur else ""
    p = Path(path_str)
    rel = None
    if root is not None:
        try:
            rel = p.relative_to(root)
        except ValueError:
            rel = None
    parts = rel.parts if rel is not None else p.parts
    if "modules" in parts:
        i = parts.index("modules")
        if i + 1 < len(parts):
            return parts[i + 1]
    return parts[0] if parts else "(root)"


def _aggregate_modules(graph) -> GraphData:
    """Collapse a unified graph to MODULE nodes + aggregated depends_on edges.

    Module membership derives from file paths (codebase/modules/<name>/...);
    function nodes inherit their parent file's module. Positions are the
    centroid of member nodes' saved positions, when present.
    """
    raw_root = graph.metadata.get("project_id") or ""
    root = Path(raw_root) if raw_root and Path(raw_root).is_dir() else None
    nodes: dict[str, GraphNode] = {}
    pos_sum: dict[str, tuple] = {}
    for node in graph.nodes.values():
        mod = _node_module(node, graph, root)
        if mod not in nodes:
            nodes[mod] = GraphNode(id=mod, label=mod, node_type=NodeType.MODULE,
                                   metadata={"module": mod, "files": 0,
                                             "functions": 0, "nodes": 0})
        meta = nodes[mod].metadata
        meta["nodes"] += 1
        t = getattr(node.node_type, "value", "")
        if t == "file":
            meta["files"] += 1
        elif t == "function":
            meta["functions"] += 1
        if node.x is not None and node.y is not None:
            sx, sy, c = pos_sum.get(mod, (0, 0, 0))
            pos_sum[mod] = (sx + node.x, sy + node.y, c + 1)
    for mod, (sx, sy, c) in pos_sum.items():
        nodes[mod].x, nodes[mod].y = round(sx / c), round(sy / c)
    agg: dict[tuple, dict] = {}
    for e in graph.edges.values():
        sn, tn = graph.nodes.get(e.source), graph.nodes.get(e.target)
        if sn is None or tn is None:
            continue
        sm, tm = _node_module(sn, graph, root), _node_module(tn, graph, root)
        if sm == tm:
            continue
        ent = agg.setdefault((sm, tm), {"count": 0, "types": {}})
        ent["count"] += 1
        tv = getattr(e.edge_type, "value", str(e.edge_type))
        ent["types"][tv] = ent["types"].get(tv, 0) + 1
    out = GraphData(graph_type=GraphType.UNIFIED,
                    metadata={**graph.metadata, "view": "modules",
                              "aggregated_from": "unified"})
    for n in nodes.values():
        out.add_node(n)
    for (sm, tm), ent in sorted(agg.items()):
        out.add_edge(GraphEdge(id=f"depends_on:{sm}->{tm}", source=sm, target=tm,
                               edge_type=EdgeType.DEPENDS_ON,
                               weight=float(ent["count"]),
                               metadata={"count": ent["count"],
                                         "edge_types": ent["types"]}))
    return out

'''
rep("\n\ndef create_app(", helpers + "\ndef create_app(")

rep('    if source in (None, "", "unified"):\n        return output_dir',
    '    if source in (None, "", "unified"):\n        return output_dir\n'
    '    if source == "modules":  # aggregated view of the unified graph\n'
    '        return output_dir')

rep('    if source == "unified":\n        return baked_json',
    '    if source == "unified":\n        return baked_json\n'
    '    if source == "modules":\n'
    '        if output_dir is None:\n'
    '            return None\n'
    '        graph_path = Path(output_dir) / "graphdata.json"\n'
    '        if not graph_path.exists():\n'
    '            return None\n'
    '        graph = GraphSerializer.load_json(graph_path)\n'
    '        _merge_positions(graph, Path(output_dir), "unified")\n'
    '        return json.dumps(GraphSerializer.to_nested_dict(_aggregate_modules(graph)))')

rep('sources = [{"id": "unified", "label": "Project (unified)"}]',
    'sources = [{"id": "unified", "label": "Project (unified)"},\n'
    '                   {"id": "modules", "label": "Modules (aggregated)"}]')

rep('project_id if source == "unified" else source',
    'project_id if source in ("unified", "modules") else source')

# Landing page defaults to the modules view when no graph arg is given.
rep('source = request.args.get("graph", "unified")',
    'source = request.args.get("graph", "modules")', count=1)

P.write_text(s)
print("patched serve.py")
