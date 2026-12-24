from __future__ import annotations

import json
import math
from pathlib import Path
from flask import (
    Flask,
    render_template,
    send_from_directory,
    request,
    jsonify,
)

from .graph_models import (EdgeType, GraphData, GraphEdge, GraphNode,
                           GraphType, NodeType)
from .graph_serializer import GraphSerializer

ROOT_DIR = Path(__file__).parent.parent

WEB_DIR = ROOT_DIR / "web"

_POS_FILE = {
    "unified": "node_positions.json",
    "dependency": "node_positions.json",  # L0 module graphs
}

def _load_positions_with_meta(
    output_dir: Path,
    graph_type: str,
) -> tuple[str | None, dict | None, dict | None]:

    pos_file = output_dir / _POS_FILE[graph_type]

    if not pos_file.exists():
        return None, None, None

    try:
        data = json.loads(
            pos_file.read_text(encoding="utf-8")
        )
    except Exception:
        return None, None, None

    if not isinstance(data, dict):
        return None, None, None

    if "positions" in data:
        return (
            data.get("project_id"),
            data.get("positions"),
            data.get("child_offsets"),
        )

    return "legacy", data, None

def _merge_positions(
    graph: GraphData,
    output_dir: Path,
    graph_type: str,
    require_project_match: bool = True,
) -> None:
    """Overwrite node.x / node.y from saved positions file if it exists."""

    current_project_id = graph.metadata.get("project_id")

    if current_project_id is None:
        return

    file_project_id, positions, _ = _load_positions_with_meta(
        output_dir,
        graph_type,
    )

    if positions is None:
        return

    if file_project_id == "legacy":
        pass
    elif file_project_id != current_project_id and require_project_match:
        return

    for node in graph.nodes.values():

        pos = positions.get(node.id)

        if pos is None:
            continue

        node.x = pos.get("x", node.x)
        node.y = pos.get("y", node.y)

def _write_positions(
    output_dir: Path,
    graph_type: str,
    positions: dict,
    project_id: str,
    child_offsets: dict | None = None,
) -> None:

    pos_file = Path(output_dir) / _POS_FILE[graph_type]
    existing: dict = {}
    if pos_file.exists():
        try:
            existing = json.loads(pos_file.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    merged_positions = dict(existing.get("positions", {}))
    merged_positions.update(positions)

    payload = {
        **existing,
        "project_id": project_id,
        "positions": merged_positions,
    }

    if child_offsets is not None:

        if child_offsets:
            payload["child_offsets"] = child_offsets

    else:
        _, _, existing_offsets = _load_positions_with_meta(
            output_dir,
            graph_type,
        )

        if existing_offsets:
            payload["child_offsets"] = existing_offsets

    pos_file.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )


def _source_dir(
    output_dir: Path | None,
    l0_root: Path | None,
    source: str,
) -> Path | None:
    """Resolve a graph source to its directory, rejecting path traversal."""
    if source in (None, "", "unified"):
        return output_dir
    if source == "modules":  # aggregated view of the unified graph
        return output_dir
    if l0_root is None or not l0_root.is_dir():
        return None
    if source not in {p.name for p in l0_root.iterdir() if p.is_dir()}:
        return None
    return l0_root / source


def _nested_for_source(
    source: str,
    output_dir: Path | None,
    l0_root: Path | None,
    baked_json: str | None,
) -> str | None:
    """Serialized nested graph for the selected source, positions included."""
    if source == "unified":
        return baked_json
    if source == "modules":
        if output_dir is None:
            return None
        graph_path = Path(output_dir) / "graphdata.json"
        if not graph_path.exists():
            return None
        graph = GraphSerializer.load_json(graph_path)
        _merge_positions(graph, Path(output_dir), "unified")
        file_project_id, saved_positions, _ = _load_positions_with_meta(
            Path(output_dir), "unified")
        current_project_id = graph.metadata.get("project_id")
        module_positions = saved_positions if (
            saved_positions and current_project_id and
            (file_project_id == "legacy" or
             file_project_id == current_project_id)) else None
        return json.dumps(GraphSerializer.to_nested_dict(
            _aggregate_modules(graph, module_positions)))
    source_dir = _source_dir(output_dir, l0_root, source)
    if source_dir is None:
        return None
    graph_path = source_dir / "graphdata.json"
    if not graph_path.exists():
        return None
    graph = GraphSerializer.load_json(graph_path)
    _merge_positions(
        graph, source_dir, "dependency",
        require_project_match=False,
    )
    return json.dumps(GraphSerializer.to_nested_dict(graph))


def _merge_into_main_positions(
    output_dir: Path | None,
    positions: dict,
) -> None:
    """Reflect relocated module nodes in the whole-project positions file."""
    if output_dir is None:
        return
    path = Path(output_dir) / _POS_FILE["unified"]
    data: dict = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data.setdefault("project_id", "l0-aggregate")
    merged = dict(data.get("positions", {}))
    merged.update(positions)
    data["positions"] = merged
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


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


def _aggregate_modules(graph, module_positions: dict | None = None) -> GraphData:
    """Collapse a unified graph to MODULE nodes + aggregated depends_on edges.

    Module membership derives from file paths (codebase/modules/<name>/...);
    function nodes inherit their parent file's module. Positions are the
    centroid of member nodes' saved positions, when present; a directly
    saved module position (from relocation in the Modules view) overrides
    the centroid.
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
    for mod, pos in (module_positions or {}).items():
        if mod not in nodes or not isinstance(pos, dict):
            continue
        try:
            x, y = float(pos["x"]), float(pos["y"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(x) and math.isfinite(y):
            nodes[mod].x, nodes[mod].y = round(x), round(y)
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


def create_app(
    unified_graph: GraphData | None = None,
    output_dir: str | Path | None = None,
    project_id: str | None = None,
    l0_root: str | Path | None = None,
) -> Flask:
    """Create app from a unified GraphData object."""

    if unified_graph is None:
        raise ValueError("create_app requires unified_graph")

    if output_dir is not None:
        output_dir = Path(output_dir)
        _merge_positions(unified_graph, output_dir, "unified")

    graph_json = json.dumps(
        GraphSerializer.to_nested_dict(unified_graph)
    )

    return _build_app(
        graph_json=graph_json,
        output_dir=output_dir,
        project_id=project_id,
        l0_root=Path(l0_root) if l0_root else None,
    )

def _build_app(
    graph_json: str | None = None,
    output_dir: str | Path | None = None,
    project_id: str | None = None,
    l0_root: Path | None = None,
) -> Flask:

    app = Flask(
        __name__,
        static_folder=str(WEB_DIR),
        template_folder=str(WEB_DIR),
    )

    @app.route("/view/interactive")
    def index():
        source = request.args.get("graph", "modules")
        nested = _nested_for_source(
            source, output_dir, l0_root, graph_json,
        )
        if nested is None:
            return "Graph source not found", 404
        return render_template(
            "graph_viewer.html",
            graph_json=nested,
            graph_source=source,
        )

    @app.route("/api/graphs")
    def api_graphs():
        sources = [{"id": "modules", "label": "Modules (aggregated)"}]
        if l0_root is not None and l0_root.is_dir():
            for path in sorted(l0_root.iterdir()):
                if (
                    path.is_dir() and
                    (path / "graphdata.json").exists()
                ):
                    sources.append(
                        {"id": path.name, "label": f"{path.name} (L0)"}
                    )
        return jsonify({
            "sources": sources,
            "current": request.args.get("graph", "modules"),
        })

    @app.route("/web/<path:path>")
    def web_assets(path: str):
        return send_from_directory(
            WEB_DIR,
            path,
        )

    def _current_graph_json():
        source = request.args.get("graph", "unified")
        return _nested_for_source(
            source, output_dir, l0_root, graph_json,
        )

    @app.route("/api/graph")
    def api_graph():
        current = _current_graph_json()
        if current is None:
            return jsonify(
                {"error": "graph source not configured"}
            ), 400
        return jsonify(json.loads(current))

    @app.route("/api/graph/children/<node_id>")
    def api_graph_children(node_id):
        current = _current_graph_json()
        if current is None:
            return jsonify(
                {"error": "graph source not configured"}
            ), 400
        try:
            data = json.loads(current)
        except Exception:
            return jsonify(
                {"error": "invalid graph data"}
            ), 500
        children = data.get("children_by_parent", {}).get(
            node_id,
            {"nodes": [], "edges": []}
        )
        return jsonify(children)

    @app.route("/api/save-positions", methods=["POST"])
    def save_positions():
        if output_dir is None:
            return jsonify(
                {"error": "output_dir not configured"}
            ), 400
        if project_id is None:
            return jsonify(
                {"error": "project_id not configured"}
            ), 400
        data = request.get_json(silent=True)
        if not data:
            return jsonify(
                {"error": "invalid JSON"}
            ), 400
        source = data.get("source", "unified")
        save_dir = _source_dir(output_dir, l0_root, source)
        if save_dir is None:
            return jsonify({"error": "unknown graph source"}), 400
        graph_type = data.get("graph_type", "unified")
        positions = data.get("positions")
        child_offsets = data.get("child_offsets")
        if not isinstance(positions, dict):
            return jsonify(
                {"error": "positions must be an object"}
            ), 400
        rounded = {
            node_id: {
                "x": round(pos["x"]),
                "y": round(pos["y"]),
            }
            for node_id, pos in positions.items()
            if isinstance(pos, dict) and
               "x" in pos and "y" in pos
        }
        rounded_child_offsets = None
        if isinstance(child_offsets, dict):
            rounded_child_offsets = {
                parent_id: {
                    node_id: {
                        "dx": round(offset["dx"]),
                        "dy": round(offset["dy"]),
                    }
                    for node_id, offset in offsets.items()
                    if isinstance(offset, dict) and
                       "dx" in offset and "dy" in offset
                }
                for parent_id, offsets in child_offsets.items()
                if isinstance(offsets, dict)
            }
        _write_positions(
            save_dir,
            graph_type,
            rounded,
            project_id if source in ("unified", "modules") else source,
            rounded_child_offsets,
        )
        if source != "unified":
            _merge_into_main_positions(output_dir, rounded)
        return jsonify({"saved": True})

    @app.route("/api/child-offsets")
    def api_child_offsets():
        source = request.args.get("graph", "unified")
        source_dir = _source_dir(output_dir, l0_root, source)
        if source_dir is None:
            return jsonify({}), 200
        graph_type = "unified" if source == "unified" else "dependency"
        _, _, child_offsets = _load_positions_with_meta(
            source_dir,
            graph_type,
        )
        return jsonify(child_offsets or {})

    return app

if __name__ == "__main__":

    unified_graph = GraphData()

    app = create_app(
        unified_graph=unified_graph,
    )

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=True,
    )