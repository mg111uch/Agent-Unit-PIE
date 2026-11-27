"""INT-05: one compressed economic tool surface with deterministic gates.

Run: conda run -n myenv python -m unittest tests.test_economic_tools -v
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core.tools import registry as reg  # noqa: E402
from agent_core.tools import economic_ops as eo  # noqa: E402
from modules.economy import agent_identity  # noqa: E402


class _Response:
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def read(self): return b'{"ok": true}'


class EconomicToolsTest(unittest.TestCase):
    def test_surface_is_compressed_and_has_no_money_or_send_tools(self):
        from agent_core.tools.registry import CAT_ECONOMIC
        tools = reg.get_tools(categories=[CAT_ECONOMIC])
        self.assertEqual(len(tools), len(eo.TOOL_NAMES))
        self.assertLessEqual(len(tools), 15)
        self.assertTrue(all(n.startswith("economic_") for n in tools))
        for verb in ("send", "pay", "payout", "status_set", "approve"):
            self.assertFalse(any(verb in n for n in tools), verb)

    def test_local_engines_return_json(self):
        out = json.loads(eo.economic_capacity({"records": 100, "agents": 2}))
        self.assertIn("agent_days", out)
        opp = {"problem": "x", "customer": "y", "price": 100, "cost": 50,
               "margin": 0.5, "startup_cost": 100, "time_to_revenue": "1m",
               "moonshot_relevance": 0.2, "scalability": 0.5, "adjacency": 0.5}
        self.assertIn("verdict", json.loads(eo.economic_score({"opportunity": opp})))

    def test_gateway_uses_scoped_key_and_whitelisted_paths(self):
        seen = {}
        def fake_urlopen(request, timeout=None):
            seen["url"] = request.full_url
            seen["key"] = request.headers.get("X-agent-api-key")
            seen["timeout"] = timeout
            return _Response()
        with patch.object(eo, "_urlopen", fake_urlopen), \
             patch.dict(os.environ, {"FF_BASE_URL": "http://ff.test:5000/",
                                     "PIE_AGENT_KEY": "scoped-key"}):
            self.assertEqual(json.loads(eo.economic_health({})), {"ok": True})
            with self.assertRaises(ValueError):
                eo.gateway_call("GET", "/api/ledger/payout")
        self.assertEqual(seen["url"], "http://ff.test:5000/api/health")
        self.assertEqual(seen["key"], "scoped-key")

    def test_import_requires_scope_before_any_call(self):
        actor = agent_identity.Actor(actor_id="narrow", scopes=("receipts:write",))
        with patch.object(agent_identity, "load", return_value=actor), \
             patch.object(eo, "_urlopen", side_effect=AssertionError("must not call")):
            with self.assertRaises(agent_identity.ScopeDenied):
                eo.economic_prospect_import({"items": []})


if __name__ == "__main__":
    unittest.main()
