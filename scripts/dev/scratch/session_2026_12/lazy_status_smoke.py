import os, sys
sys.path.insert(0, 'codebase'); sys.path.insert(0, 'codebase/modules')
os.environ.setdefault('AGENT_SKIP_AUTH','true')
from fastapi.testclient import TestClient
from agent_core.server import app
c=TestClient(app)
r=c.get('/api/paper/manual/timeline/status')
print('status', r.status_code, r.json())
r=c.get('/api/paper/manual/timeline?date=2020-07-06&source=lazy')
b=r.json(); print('lazy', r.status_code, 'events', len(b.get('events',[])), 'chunk', b.get('lazy_chunk'), 'gen_to', b.get('generated_to'))
r=c.get('/api/paper/manual/timeline?date=2020-07-06&source=full')
b=r.json(); print('full', r.status_code, 'events', len(b.get('events',[])), 'missing', b.get('full_missing'))
