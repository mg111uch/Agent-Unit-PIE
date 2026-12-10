"""F-04: capability graph projection is deterministic and parity-checkable."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from kernel import capability_graph as cg  # noqa: E402

ENTRIES = [
    {"id": "core.git_version", "owner": "kernel", "status": "ACTIVE",
     "inputs": ["sim_id"], "outputs": ["commit", "version_meta"],
     "consumers": ["research_loop"]},
    {"id": "core.simulation_version", "owner": "kernel",
     "status": "PARTIALLY_ACTIVE", "inputs": ["sim_id", "code_state"],
     "outputs": ["version_id", "sim_id"], "consumers": []},
]
CLAIMS = [{"node_id": "argu_git", "title": "git_version lineage",
           "content": "commit lookup"}]


class SpecTest(unittest.TestCase):
    def test_nodes_and_edges_cover_the_five_dimensions(self):
        spec = cg.build_spec(ENTRIES, CLAIMS)
        names = {n["name"] for n in spec["nodes"]}
        caps = [n for n in spec["nodes"]
                if n["name"] == "cap:core.git_version"][0]
        md = caps["metadata"]
        self.assertEqual(md["maturity"], "ACTIVE")
        self.assertEqual(md["owner"], "kernel")
        self.assertEqual(md["consumers"], ["research_loop"])
        self.assertEqual(md["evidence"], ["argu_git"])
        self.assertTrue({"provider:kernel", "consumer:research_loop",
                         "evidence:argu_git", cg.META_NAME} <= names)
        edges = {(e["source"], e["target"], e["relation"])
                 for e in spec["edges"]}
        self.assertIn(("provider:kernel", "cap:core.git_version", "supports"),
                      edges)
        self.assertIn(("cap:core.git_version", "consumer:research_loop",
                       "supports"), edges)
        self.assertIn(("evidence:argu_git", "cap:core.git_version", "supports"),
                      edges)
        self.assertIn(("cap:core.simulation_version", "cap:core.git_version",
                       "requires"), edges)

    def test_hash_is_stable_and_source_sensitive(self):
        # The registry is read from disk (single source of truth); the claim
        # list is the other half of the hash.
        a = cg.source_hash(ENTRIES, CLAIMS)
        self.assertEqual(a, cg.source_hash(ENTRIES, CLAIMS))
        self.assertNotEqual(a, cg.source_hash(ENTRIES, []))

    def test_needs_review_flags_tbd_without_evidence(self):
        entries = [{"id": "core.stub", "owner": "kernel", "status": "DORMANT",
                    "inputs": ["tbd"], "outputs": ["tbd"], "consumers": []}]
        spec = cg.build_spec(entries, [])
        node = next(n for n in spec["nodes"] if n["name"] == "cap:core.stub")
        self.assertTrue(node["metadata"]["needs_review"])


class ParityTest(unittest.TestCase):
    def test_check_compares_stored_hash_to_sources(self):
        from argu_god.engine import topic_store as ts
        expected = cg.source_hash(ENTRIES, CLAIMS)
        meta = SimpleNamespace(metadata={"source_hash": expected})
        with patch.object(cg, "_source", return_value=(ENTRIES, CLAIMS)), \
             patch.object(ts, "hydrate"), \
             patch.object(ts, "find_node", return_value=meta):
            self.assertTrue(cg.check()["ok"])
            meta.metadata["source_hash"] = "stale"
            self.assertFalse(cg.check()["ok"])
            with patch.object(ts, "find_node", return_value=None):
                self.assertFalse(cg.check()["ok"])


if __name__ == "__main__":
    unittest.main()
