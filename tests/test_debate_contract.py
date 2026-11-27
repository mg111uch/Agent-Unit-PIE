"""DBT-02/03/05 contract guards (fast tier).

Run: conda run -n myenv python -m unittest tests.test_debate_contract -v
"""
from __future__ import annotations

import inspect
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.argu_god.engine import storage, vector_store  # noqa: E402
from modules.argu_god.engine.relation_vocab import (  # noqa: E402
    RELATIONS, normalize_relation,
)


class DebateContractTest(unittest.TestCase):
    def test_legacy_refutes_normalizes_to_contradicts(self):
        self.assertEqual(normalize_relation("refutes"), "contradicts")
        self.assertEqual(normalize_relation(" Refutes "), "contradicts")
        for rel in RELATIONS:
            self.assertEqual(normalize_relation(rel), rel)
        self.assertEqual(normalize_relation(None), "")

    def test_compiler_prompts_for_canonical_relation(self):
        from modules.argu_god import llm_compiler
        source = inspect.getsource(llm_compiler.compile_topic_llm)
        self.assertIn('use "contradicts"', source)
        self.assertNotIn('use "refutes"', source)

    def test_live_paths_are_absolute_and_shared(self):
        from modules.argu_god.engine import topic_store
        paths = storage.live_paths()
        for key, value in paths.items():
            if key != "user":
                self.assertTrue(Path(value).is_absolute(), value)
        self.assertEqual(paths["belief_state"], str(topic_store.BELIEF_PATH))
        self.assertEqual(paths["topics_dir"], str(topic_store.TOPICS_DIR))
        self.assertEqual(Path(paths["interaction_log"]).name, "interaction_log.json")
        self.assertEqual(Path(paths["kernel_db"]).name, "kernel.db")

    def test_chroma_path_is_absolute_and_configurable(self):
        default = vector_store._persist_dir()
        self.assertTrue(default.is_absolute())
        self.assertEqual(default.name, "chroma_db")
        with patch.dict(os.environ, {"CHROMA_DB_PATH": "custom_chroma"}):
            configured = vector_store._persist_dir()
        self.assertTrue(configured.is_absolute())
        self.assertEqual(configured.name, "custom_chroma")

    def test_compiler_feeds_batch_spec_with_canonical_relations(self):
        from modules.argu_god import llm_compiler
        graph = {
            "nodes": [{"name": "A", "premise": "a"}, {"name": "B", "premise": "b"}],
            "edges": [{"source": "A", "target": "B", "relation": "refutes"},
                      {"source": "A", "target": "B", "relation": "nonsense"}],
        }
        spec = llm_compiler.build_batch_spec("t", graph)
        self.assertEqual(spec["edges"], [
            {"source": "A", "target": "B", "relation": "contradicts"}])
        self.assertEqual([n["name"] for n in spec["nodes"]], ["A", "B"])

    def test_compile_to_store_runs_engine_and_reports_dry_run(self):
        from modules.argu_god import llm_compiler
        graph = {"nodes": [{"name": "A", "premise": "a"}], "edges": []}
        with patch.object(llm_compiler, "compile_topic_llm",
                          return_value={"status": "success", "graph": graph}):
            dry = llm_compiler.compile_topic_to_store("t", dry_run=True)
            self.assertEqual(dry["status"], "dry_run")
            with patch.object(llm_compiler.topic_store, "add_node",
                              return_value={"kind": "node_added"}) as add, \
                 patch.object(llm_compiler.topic_store, "write_export") as export:
                done = llm_compiler.compile_topic_to_store("t")
        self.assertEqual(done["status"], "success")
        add.assert_called_once()
        export.assert_called_once_with("t")

    def test_debate_has_no_sys_path_hacks(self):
        files = (
            "codebase/agent_core/tools/debate_ops.py",
            "codebase/agent_core/tools/expand_ops.py",
            "codebase/modules/argu_god/engine/debate.py",
        )
        for rel in files:
            self.assertNotIn("sys.path", (ROOT / rel).read_text(), rel)
        from modules.argu_god.engine import debate  # noqa: F401

    def test_per_user_store_and_confidence_are_configurable(self):
        from modules.argu_god.engine import debate
        with patch.dict(os.environ, {"PIE_DEBATE_USER": "tester"}):
            path = Path(storage.live_paths()["belief_state"])
        self.assertEqual(path.parent.name, "tester")
        with patch.dict(os.environ, {"PIE_DEBATE_CONF_AGREE": "0.42"}):
            self.assertEqual(debate._confidence("AGREE", 0.7), 0.42)
        with patch.dict(os.environ, {"PIE_DEBATE_CONF_AGREE": "bad"}):
            self.assertEqual(debate._confidence("AGREE", 0.7), 0.7)

    def test_challenge_stays_independent_of_argu_god(self):
        source = (ROOT / "codebase/modules/economy/challenge.py").read_text()
        self.assertIn("DBT-08 decision: keep independent", source)
        imports = [line for line in source.splitlines()
                   if line.strip().startswith(("import ", "from "))]
        self.assertFalse(any("argu_god" in line for line in imports), imports)


if __name__ == "__main__":
    unittest.main()
