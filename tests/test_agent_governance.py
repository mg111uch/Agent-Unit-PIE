"""INT-02: PIE acts as a scoped agent, never as a human operator.

Run: conda run -n myenv python -m unittest tests.test_agent_governance -v
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import agent_identity, revenue_job  # noqa: E402


class AgentGovernanceTest(unittest.TestCase):
    def test_default_identity_is_least_privilege(self):
        actor = agent_identity.load("/nonexistent/identity.json")
        self.assertEqual(actor.actor_id, "pie_revenue_agent")
        self.assertEqual(actor.actor_type, "agent")
        self.assertEqual(set(actor.scopes), set(agent_identity.DEFAULT_SCOPES))
        agent_identity.require(actor, "prospects:import")
        with self.assertRaises(agent_identity.ScopeDenied):
            agent_identity.require(actor, "outreach:send")

    def test_identity_file_rejects_forbidden_scopes(self):
        import json
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"actor_id": " rogue ", "scopes": ["prospects:import", "ledger:write"]}, fh)
            path = fh.name
        try:
            with self.assertRaises(agent_identity.ScopeDenied):
                agent_identity.load(path)
        finally:
            os.unlink(path)

    def test_actor_columns_and_env_key_headers(self):
        actor = agent_identity.load("/nonexistent/identity.json")
        self.assertEqual(agent_identity.actor_fields(actor),
                         {"actor_type": "agent", "actor_id": "pie_revenue_agent"})
        with patch.dict(os.environ, {"PIE_AGENT_KEY": "secret"}):
            self.assertEqual(agent_identity.headers(), {"X-Agent-Api-Key": "secret"})
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(agent_identity.headers(), {})

    def test_revenue_job_stamps_agent_on_every_prospect(self):
        actor = agent_identity.load("/nonexistent/identity.json")
        with patch.object(revenue_job.ledger, "ensure_schema"), \
             patch.object(revenue_job.ledger, "record_prospect") as record, \
             patch.object(revenue_job.agent_identity, "load", return_value=actor):
            revenue_job.main(persist=True)
        self.assertGreater(record.call_count, 0)
        for call in record.call_args_list:
            row = call.args[0]
            self.assertEqual(row["actor_type"], "agent")
            self.assertEqual(row["actor_id"], "pie_revenue_agent")


if __name__ == "__main__":
    unittest.main()
