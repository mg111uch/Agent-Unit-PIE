import json, sqlite3, sys, time
sys.path.insert(0, 'codebase/modules/stock_analyser')
from research.pattern_timeline_lazy import get_chunk_events, trading_calendar

t0=time.time()
for d in ('2020-06-29','2020-07-29','2020-09-18','2020-09-21'):
    t=time.time()
    out=get_chunk_events('data/bhav_copy.db','data/pattern_timeline_chunks.db',d)
    ev, gen, cs, ce = out
    print(d, 'visible', len(ev), 'chunk', cs, ce, 'gen_to', gen, 'dt=%.2fs'%(time.time()-t))
print('total %.2fs'%(time.time()-t0))
full=json.load(open('data/pattern_timeline.json'))
for d in ('2020-06-29','2020-07-29','2020-09-18','2020-09-21'):
    n=sum(1 for e in full if e.get('from_date','')<=d<=e.get('to_date',''))
    print(d, 'full-json visible', n)
