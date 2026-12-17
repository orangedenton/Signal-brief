import json, collections, sys
sys.path.insert(0, '.')
from data import Panel
from state import measures, classify, breadth_series
P = Panel()
vt, _ = P.aligned('VT')
assert all(v is not None for v in vt), 'VT gaps'
syms = [s for s in P.universe()]
br = breadth_series(P, syms)
ms = measures(vt, br)
st = classify(ms)
# look-ahead check: recompute on truncated data at 30 random cut points
import random
random.seed(1)
for cut in random.sample(range(300, len(vt)), 30):
    st2 = classify(measures(vt[:cut + 1], br[:cut + 1]))
    assert st2 == st[:cut + 1], cut
yr = collections.defaultdict(collections.Counter)
for d, s in zip(P.dates, st):
    if s: yr[d[:4]][s] += 1
episodes = []
for k, s in enumerate(st):
    if s == 'stressed' and (k == 0 or st[k-1] != 'stressed'):
        e = k
        while e + 1 < len(st) and st[e+1] == 'stressed': e += 1
        episodes.append((P.dates[k], P.dates[e], e - k + 1, round(max(ms[j]['fall'] for j in range(k, e+1))*100, 1)))
out = {'dates': P.dates, 'state': st, 'by_year': {y: dict(c) for y, c in sorted(yr.items())}, 'episodes': episodes,
       'last': {k: v for k, v in ms[-1].items()}, 'last_state': st[-1], 'join_log': P.join_log}
json.dump(out, open('out_state.json', 'w'))
print('first classified', next(P.dates[k] for k, s in enumerate(st) if s))
for y, c in sorted(yr.items()): print(y, dict(c))
print('episodes', len(episodes)); [print(e) for e in episodes]
print('last', P.dates[-1], st[-1], {k: (round(v, 4) if isinstance(v, float) else v) for k, v in ms[-1].items()})
print('joins rescaled/gap', len(P.join_log), list(P.join_log.items())[:6])
