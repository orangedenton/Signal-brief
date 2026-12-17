"""Feed check: is today's close in Nasdaq's history yet, and what does the quote say after the close?"""
import json
import sys
from datetime import date, timedelta
sys.path.insert(0, "engine")
from fetch import get_json  # noqa: E402

for sym, cls in (("VT", "etf"), ("AAPL", "stocks"), ("JBL", "stocks")):
    try:
        j = get_json(f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass={cls}"
                     f"&fromdate={date.today() - timedelta(days=7)}&todate={date.today()}&limit=5")
        print(sym, "history", [r["date"] + " " + r["close"] for r in j["data"]["tradesTable"]["rows"][:2]])
    except Exception as e:
        print(sym, "history ERR", e)
    try:
        d = get_json(f"https://api.nasdaq.com/api/quote/{sym}/info?assetclass={cls}")["data"]
        print(sym, "info", d.get("marketStatus"), json.dumps(d.get("primaryData"))[:300], json.dumps(d.get("secondaryData"))[:300])
    except Exception as e:
        print(sym, "info ERR", e)
