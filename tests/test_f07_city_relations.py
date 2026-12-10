"""F-07: conservative city-graph relations and their consumers."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.digital_twins import (  # noqa: E402
    calibration_engine, city_relations as cr, policy_experiments as pe,
)


def obs(value, relations=None):
    return {"value": value, "truth": "THIRD_PARTY_VERIFIED",
            "confidence": 0.8, "source": "census", "relations": relations or []}


def fake_state(fields=None):
    return {"city_id": "city_test", "fields": fields if fields is not None else {
        "municipal_budget_cr": obs(1908), "road_km": obs(1200),
        "industrial_units": obs(500), "power_supply_hours": obs(4000),
    }}


class DeriveTest(unittest.TestCase):
    def test_node_ids_and_rules_are_typed(self):
        spec = cr.derive(fake_state())
        self.assertIn("twin:city_test:road_km", spec["node_ids"])
        rels = {(e["source"].rsplit(":", 1)[-1],
                 e["target"].rsplit(":", 1)[-1], e["relation"])
                for e in spec["edges"]}
        self.assertIn(("municipal_budget_cr", "road_km", "funds"), rels)
        self.assertIn(("road_km", "industrial_units", "serves"), rels)
        self.assertIn(("industrial_units", "power_supply_hours", "requires"), rels)
        self.assertTrue(all(e["metadata"]["tier"] == "candidate"
                            for e in spec["edges"]))

    def test_placeholders_and_low_confidence_are_excluded(self):
        fields = fake_state()["fields"]
        fields["road_km"] = {"value": 1, "truth": "AI_INFERRED",
                             "confidence": 0.2, "source": "placeholder:x"}
        fields["power_supply_hours"] = {"value": 2, "truth": "OBSERVED",
                                        "confidence": 0.1, "source": "sensor"}
        spec = cr.derive({"city_id": "city_test", "fields": fields})
        for e in spec["edges"]:
            self.assertNotIn("road_km", (e["source"], e["target"]))
            self.assertNotIn("power_supply_hours", (e["source"], e["target"]))
        self.assertIn("road_km", spec["excluded"])

    def test_explicit_sourced_relation_is_honoured_and_bad_vocab_dropped(self):
        fields = {"industrial_units": obs(10, [
            {"target_field": "road_km", "relation": "requires"},
            {"target_field": "road_km", "relation": "vibes_with"},
        ]), "road_km": obs(20)}
        spec = cr.derive({"city_id": "city_test", "fields": fields})
        rels = [e["relation"] for e in spec["edges"]]
        self.assertIn("requires", rels)
        self.assertNotIn("vibes_with", rels)


class SeedTest(unittest.TestCase):
    def test_seed_writes_only_eligible_nodes_and_edges(self):
        class Mem:
            def __init__(self): self.nodes = []
            def create_node(self, **kw): self.nodes.append(kw["node_id"])

        class Ret:
            def __init__(self): self.links = []
            def link(self, s, t, rel, **kw): self.links.append((s, rel, t))

        mem, ret = Mem(), Ret()
        out = cr.seed(fake_state(), retriever=ret, memory=mem)
        self.assertEqual(out["nodes_written"], 4)
        self.assertEqual(out["links_written"], 3)
        self.assertEqual(len(ret.links), 3)


class ConsumerTest(unittest.TestCase):
    def test_relation_paths_uses_existing_retriever(self):
        from kernel.retrieval.retrieval_engine import retrieval_engine
        from argu_god.engine import topic_store
        # retrieve_relations lives on the engine instance, not the module (H51 L10).
        with patch.object(topic_store, "hydrate"), \
             patch.object(retrieval_engine, "retrieve_relations",
                          return_value={"path_count": 1, "paths": [["a"]]}):
            out = cr.relation_paths("city_test", fake_state()["fields"])
        self.assertEqual(len(out["paths"]), 4)
        self.assertIn("candidate", out["note"])

    def test_calibration_and_experiment_can_carry_paths(self):
        fields = {"population": obs(1000), "literacy_rate": obs(0.7)}
        with patch.object(cr, "relation_paths",
                          return_value={"city_id": "city_test", "paths": []}):
            out = calibration_engine.calibrate(fields, city_id="city_test")
        self.assertIn("relations", out)
        rec = pe.record_experiment(
            "p1", "city_test", "v1", "sim@1", "b1", {}, "h1", 1,
            {}, 0.5, {}, relations={"paths": []})
        self.assertEqual(rec["relations"], {"paths": []})
        self.assertEqual(pe.record_experiment(
            "p1", "city_test", "v1", "sim@1", "b1", {}, "h1", 1,
            {}, 0.5, {})["relations"], {})


if __name__ == "__main__":
    unittest.main()
