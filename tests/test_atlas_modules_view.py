"""Atlas modules view: unified graph aggregated to MODULE nodes (serve.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codebase"))

from modules.codebase_atlas.graph.backend.graph_models import (  # noqa: E402
    EdgeType, GraphData, GraphEdge, GraphNode, GraphType, NodeType,
)
from modules.codebase_atlas.graph.backend.graph_serializer import GraphSerializer  # noqa: E402
from modules.codebase_atlas.graph.backend.serve import (  # noqa: E402
    _aggregate_modules, _nested_for_source,
)


def _graph(root: Path) -> GraphData:
    g = GraphData(graph_type=GraphType.UNIFIED,
                  metadata={"project_id": str(root)})
    g.add_node(GraphNode(id="F1", label="a.py", node_type=NodeType.FILE,
                         metadata={"path": str(root / "codebase/modules/modA/a.py")}))
    g.add_node(GraphNode(id="F2", label="b.py", node_type=NodeType.FILE,
                         metadata={"path": str(root / "codebase/modules/modB/b.py")}))
    g.add_node(GraphNode(id="FN1", label="fa", node_type=NodeType.FUNCTION,
                         parent_id="F1", x=10, y=20))
    g.add_node(GraphNode(id="FN2", label="fb", node_type=NodeType.FUNCTION,
                         parent_id="F2", x=100, y=200))
    for i, (s, t, et) in enumerate([("F1", "F2", EdgeType.DEPENDS_ON),
                                    ("F1", "F2", EdgeType.DEPENDS_ON),
                                    ("FN1", "FN2", EdgeType.CALLS),
                                    ("F1", "FN1", EdgeType.CALLS)]):  # internal
        g.add_edge(GraphEdge(id=f"e{i}", source=s, target=t, edge_type=et))
    return g


def test_aggregate_modules_counts_and_edges(tmp_path):
    agg = _aggregate_modules(_graph(tmp_path))
    assert set(agg.nodes) == {"modA", "modB"}
    assert agg.nodes["modA"].node_type is NodeType.MODULE
    assert agg.nodes["modA"].metadata["files"] == 1
    assert agg.nodes["modA"].metadata["functions"] == 1
    assert (agg.nodes["modA"].x, agg.nodes["modA"].y) == (10, 20)  # centroid
    assert len(agg.edges) == 1
    edge = next(iter(agg.edges.values()))
    assert (edge.source, edge.target) == ("modA", "modB")
    assert edge.metadata["count"] == 3
    assert edge.metadata["edge_types"] == {"depends_on": 2, "calls": 1}


def test_nested_modules_source_uses_saved_positions(tmp_path):
    out = tmp_path / "atlas"
    out.mkdir()
    GraphSerializer.save_json(_graph(tmp_path), out / "graphdata.json")
    (out / "node_positions.json").write_text(json.dumps({
        "project_id": str(tmp_path),
        "positions": {"FN1": {"x": 30, "y": 60}}}), encoding="utf-8")
    nested = json.loads(_nested_for_source("modules", out, None, None))
    nodes = {n["id"]: n for n in nested["nodes"]}
    assert set(nodes) == {"modA", "modB"}
    assert nodes["modA"]["type"] == "module"
    assert nodes["modA"]["position"] == {"x": 30, "y": 60}
    assert _nested_for_source("modules", tmp_path / "missing", None, None) is None


def test_aggregate_direct_module_position_overrides_centroid(tmp_path):
    agg = _aggregate_modules(_graph(tmp_path), {
        "modA": {"x": 999, "y": 888},
        "modB": {"x": "bad", "y": 1},
        "missing": {"x": 1, "y": 2},
    })
    assert (agg.nodes["modA"].x, agg.nodes["modA"].y) == (999, 888)
    assert (agg.nodes["modB"].x, agg.nodes["modB"].y) == (100, 200)  # centroid kept


def test_nested_modules_direct_saved_position_wins(tmp_path):
    out = tmp_path / "atlas"
    out.mkdir()
    GraphSerializer.save_json(_graph(tmp_path), out / "graphdata.json")
    (out / "node_positions.json").write_text(json.dumps({
        "project_id": str(tmp_path),
        "positions": {"modA": {"x": 777, "y": 666},
                      "FN1": {"x": 30, "y": 60},
                      "FN2": {"x": 100, "y": 200}}}), encoding="utf-8")
    nested = json.loads(_nested_for_source("modules", out, None, None))
    nodes = {n["id"]: n for n in nested["nodes"]}
    assert nodes["modA"]["position"] == {"x": 777, "y": 666}
    assert nodes["modB"]["position"] == {"x": 100, "y": 200}
