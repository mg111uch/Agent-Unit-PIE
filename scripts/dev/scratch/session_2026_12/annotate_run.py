import json, sys, time
sys.path.insert(0, 'codebase/modules/stock_analyser')
from data.nse_bhav import load_bhav
from research.pattern_timeline import annotate_actual, write_timeline_index

t0 = time.time()
events = json.load(open('data/pattern_timeline.json'))
panel = load_bhav('data/bhav_copy.db')
bars = {str(sym): g for sym, g in panel.groupby('symbol', sort=True)}
print('loaded events', len(events), 'symbols', len(bars), 't=%.1fs' % (time.time()-t0), flush=True)
t1 = time.time()
annotated = annotate_actual(events, bars)
trig = [e for e in annotated if e.get('state') == 'triggered']
filled = sum(1 for e in trig if isinstance(e.get('filter_actual'), dict))
print('annotated triggered', len(trig), 'filled', filled, 't=%.1fs' % (time.time()-t1), flush=True)
json.dump(annotated, open('data/pattern_timeline.json', 'w'), separators=(',', ':'))
print('json written t=%.1fs' % (time.time()-t0), flush=True)
summ = write_timeline_index(annotated, 'data/pattern_timeline.db')
print('index', summ, 'total t=%.1fs' % (time.time()-t0), flush=True)
amb = [e for e in annotated if e.get('symbol') == 'AMBUJACEM' and e.get('date') == '2020-07-09' and e.get('state') == 'triggered']
for e in amb:
    print('AMBUJACEM 2020-07-09:', e.get('pattern'), 'trig-close verdict:', e.get('filter_verdict'), '| actual:', e.get('filter_actual'))
from collections import Counter
print('actual verdict census:', Counter((e.get('filter_actual') or {}).get('verdict') for e in trig))
