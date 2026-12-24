"""Status-endpoint smoke against real data paths (no generation triggered)."""
import sys
import time

sys.path.insert(0, "codebase")
from fastapi.testclient import TestClient

from agent_core.server import app, auth

auth.SKIP_AUTH = True
client = TestClient(app)
t0 = time.time()
r = client.get("/api/paper/manual/timeline/status")
dt = time.time() - t0
print("status_code", r.status_code, "elapsed_s", round(dt, 3))
print(r.json())
