"""Feed check, run on GitHub: which free sources answer from Actions runners."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import urllib.request
from fetch import UA

URLS = [
    "https://cdn.cboe.com/api/global/delayed_quotes/charts/intraday/VT.json",
    "https://cdn.cboe.com/api/global/delayed_quotes/quotes/VT.json",
    "https://cdn.cboe.com/api/global/delayed_quotes/quotes/_VT.json",
    "https://cdn.cboe.com/api/global/delayed_quotes/charts/historical/VT.json",
    "https://api.nasdaq.com/api/quote/VT/info?assetclass=etf",
    "https://api.nasdaq.com/api/quote/GOOGL/info?assetclass=stocks",
    "https://stooq.com/q/l/?s=vt.us,googl.us,asts.us,vall.uk&f=sd2t2ohlcp&h&e=csv",
    "https://stooq.com/q/d/l/?s=vt.us&i=d",
    "https://query2.finance.yahoo.com/v8/finance/chart/VT?interval=5m&range=1d",
    "https://api.frankfurter.dev/v1/latest?base=GBP&symbols=USD",
]
for u in URLS:
    try:
        req = urllib.request.Request(u, headers={**UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read()[:400].decode("utf-8", "replace").replace("\n", " | ")
            print("OK ", r.status, u, "\n    ", body, flush=True)
    except Exception as e:
        print("ERR", u, str(e)[:100], flush=True)
