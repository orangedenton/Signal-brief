"""Feed check, run on GitHub: sample each free source so parsers match real formats."""
import sys, os, io, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import urllib.request
from fetch import UA

def get(u, n=700):
    req = urllib.request.Request(u, headers={**UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read()

URLS = [
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS",
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2",
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T10Y2Y",
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS",
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSUK",
    "https://api.nasdaq.com/api/calendar/earnings?date=2027-01-27",
    "https://api.nasdaq.com/api/ipo/calendar?date=2026-12",
    "https://api.nasdaq.com/api/calendar/economicevents?date=2026-12-18",
    "https://api.nasdaq.com/api/calendar/dividends?date=2026-12-18",
    "https://api.nasdaq.com/api/news/topic/articlebysymbol?q=GOOGL|stocks&offset=0&limit=3",
]
for u in URLS:
    try:
        s, b = get(u)
        t = b.decode("utf-8", "replace")
        lines = t.splitlines()
        if u.startswith("https://fred"):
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
