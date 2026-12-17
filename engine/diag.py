"""Feed check, run on GitHub: sample each free source so parsers match real formats."""
import sys, os, io, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import urllib.request
from fetch import UA

def get(u, n=700):
    req = urllib.request.Request(u, headers={**UA, "Accept": "*/*", "User-Agent": UA["User-Agent"] if "sec.gov" not in u else "SignalBrief research contact@example.com"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read()

URLS = [
    "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&offset=0&download=true",
    "https://www.rttnews.com/corpinfo/fdacalendar.aspx",
    "https://www.benzinga.com/fda-calendar/pdufa",
    "https://biopharmawatch.com/fda-calendar",
    "https://api.nasdaq.com/api/quote/ASTS/short-interest?assetClass=stocks",
    "https://api.nasdaq.com/api/marketmovers?assetclass=stocks",
    "https://efts.sec.gov/LATEST/search-index?q=%22PDUFA%20target%20action%20date%22&forms=8-K,10-Q&dateRange=custom&startdt=2026-11-01&enddt=2026-12-17",
]
for u in URLS:
    try:
        s, b = get(u)
        t = b.decode("utf-8", "replace")
        lines = t.splitlines()
        if "screener" in u:
            import json as _j
            d = _j.loads(t)["data"]
            rows = d.get("rows") or (d.get("table") or {}).get("rows") or []
            print("OK ", s, u, "rows", len(rows), "keys", list(rows[0].keys()) if rows else d.keys(), rows[:2], flush=True)
        elif u.startswith("https://fred"):
            print("OK ", s, u, "rows", len(lines), "first", lines[1:3], "last", lines[-2:], flush=True)
        else:
            print("OK ", s, u, "\n    ", t[:1500].replace("\n", " "), flush=True)
    except Exception as e:
        print("ERR", u, str(e)[:120], flush=True)
try:
    s, b = get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip")
    z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    print("OK french daily", len(t), t[3:6], t[-3:], flush=True)
except Exception as e:
    print("ERR french", str(e)[:120], flush=True)
