"""Regression tests: python3 test_engine.py"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from state import measures, classify, raw_stressed
from today import check_text
from writer import pct
from common import net_return, admitted

# state: a 10% fall triggers stress; leaving needs two clean sessions
px = [100.0] * 300 + [100 - k for k in range(1, 12)] + [89.0] * 5
ms = measures(px, [0.6] * len(px))
st = classify(ms)
assert st[310] == 'stressed', st[305:312]
assert raw_stressed({'fall': 0.03, 'r5': 0, 'swing_pct': 0.99}) is False   # big swings, small fall: not rust
assert raw_stressed({'fall': 0.05, 'r5': 0, 'swing_pct': 0.95}) is True
# truncation invariance
for cut in (305, 310, 315):
    assert classify(measures(px[:cut + 1], [0.6] * (cut + 1))) == st[:cut + 1]
# cost model: flat price loses round-trip costs
assert abs(net_return(100, 100, 0.0035) - (0.9965 / 1.0035 - 1)) < 1e-12
# point-in-time: APP not eligible before its 2025-09-22 admission
assert not admitted('APP', '2024-01-02') and admitted('APP', '2025-09-22')
# text checker rejects a number that isn't in the facts
F = {'kind': 'move', 'ret': 0.21, 'name': 'Jabil', 'sigma': 5.8, 'mine': False}
good = {'headline': f'Jabil rose {pct(0.21)}', 'detail': 'Not yours.', 'facts': F}
bad = {'headline': 'Jabil rose 25.0%', 'detail': 'Not yours.', 'facts': F}
assert check_text(good) and not check_text(bad)
# writer: known bypass attempts are all refused (from the second review)
from writer import check
for d in ["twenty-one percent", "Purchase more now", "Time to dump it", "Load up", "Selling is wise",
          "S\u200bell now", "B\u00adUY now", "\uff22\uff55\uff59 now", "It\u2019ll keep rising", "Profit doubled", "Up 99%"]:
    assert not check({'headline': 'Jabil rose 21.0%', 'detail': d, 'action': 'No action'}, F), d
assert not check({'headline': 'Jabil fell 21.0%', 'detail': 'Not yours.', 'action': 'No action'}, F)
print('all engine tests passed')
