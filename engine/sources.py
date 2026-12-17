"""Free context feeds, checked from GitHub Actions on 17 Dec 2026:
FRED series (no key), Ken French daily market returns, Nasdaq calendars."""
import io
import json
import urllib.request
import zipfile
from datetime import date, datetime, timedelta

from fetch import UA, get_json


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={**UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fred(series):
    """{iso date: float} for a FRED series; missing values ('.') skipped."""
    out = {}
    for line in _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}").decode().splitlines()[1:]:
        d, _, v = line.partition(",")
        try:
            out[d] = float(v)
        except ValueError:
            continue
    return out


def french_daily():
    """[(iso date, total market return incl. risk-free)] since 1926."""
    b = _get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip", 60)
    z = zipfile.ZipFile(io.BytesIO(b))
    out = []
    for line in z.read(z.namelist()[0]).decode("latin1").splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == 5 and len(p[0]) == 8 and p[0].isdigit():
            out.append((f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:]}", (float(p[1]) + float(p[4])) / 100))
    return out


def _money(x):
    try:
        return float(str(x).replace("$", "").replace(",", "").strip())
    except ValueError:
        return None


def earnings(day):
    """Companies reporting on `day` (iso): [{symbol, name, cap, time, eps_forecast}]."""
    j = get_json(f"https://api.nasdaq.com/api/calendar/earnings?date={day}")
    rows = ((j.get("data") or {}).get("rows")) or []
    return [{"symbol": r["symbol"].strip(), "name": r["name"].strip(), "cap": _money(r.get("marketCap")),
             "time": r.get("time", ""), "eps_forecast": r.get("epsForecast", "").strip(), "date": day} for r in rows]


def ipos(month):
    """IPOs for 'YYYY-MM': priced and upcoming, with offer size in USD."""
    j = get_json(f"https://api.nasdaq.com/api/ipo/calendar?date={month}")
    d = j.get("data") or {}
    out = []
    for status, rows in (("priced", (d.get("priced") or {}).get("rows")),
                         ("upcoming", ((d.get("upcoming") or {}).get("upcomingTable") or {}).get("rows")),
                         ("filed", (d.get("filed") or {}).get("rows"))):
        for r in rows or []:
            when = r.get("pricedDate") or r.get("expectedPriceDate") or r.get("filedDate") or ""
            try:
                when = datetime.strptime(when, "%m/%d/%Y").date().isoformat()
            except ValueError:
                when = ""
            out.append({"status": status, "symbol": (r.get("proposedTickerSymbol") or "").strip(),
                        "name": (r.get("companyName") or "").strip(), "exchange": r.get("proposedExchange", ""),
                        "size": _money(r.get("dollarValueOfSharesOffered")), "price": r.get("proposedSharePrice", ""),
                        "date": when})
    return out


def economy(day):
    """Economic releases on `day`: [{time_gmt, country, event, actual, consensus, previous}]."""
    j = get_json(f"https://api.nasdaq.com/api/calendar/economicevents?date={day}")
    rows = ((j.get("data") or {}).get("rows")) or []
    clean = lambda s: (s or "").replace("&nbsp;", "").strip()  # noqa: E731
    return [{"time_gmt": r.get("gmt", ""), "country": clean(r.get("country")), "event": clean(r.get("eventName")),
             "actual": clean(r.get("actual")), "consensus": clean(r.get("consensus")),
             "previous": clean(r.get("previous")), "date": day} for r in rows]


def business_days(start, n):
    d, out = start, []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def news(symbol, day):
    """The most recent headline mentioning `symbol` on `day` from Nasdaq's news feed:
    {title, publisher, url} or None. Shown as context with its source, never as a reason to act."""
    j = get_json(f"https://api.nasdaq.com/api/news/topic/articlebysymbol?q={symbol.lower()}|stocks&offset=0&limit=5")
    want = date.fromisoformat(day).strftime("%b %d, %Y").replace(" 0", " ")
    for r in ((j.get("data") or {}).get("rows")) or []:
        if r.get("created", "").replace(" 0", " ") == want and r.get("url", "").startswith("/articles/"):
            return {"title": r["title"].strip()[:140], "publisher": r.get("publisher", "")[:40],
                    "url": "https://www.nasdaq.com" + r["url"]}
    return None


def market_news(day, k=2):
    """Today's market wrap headlines (why shares moved overall), from Nasdaq's news feed."""
    j = get_json("https://api.nasdaq.com/api/news/topic/articlebysymbol?q=spy|etf&offset=0&limit=20")
    want = date.fromisoformat(day).strftime("%b %d, %Y").replace(" 0", " ")
    words = ("stock", "market", "s&p", "dow", "nasdaq", "wall street", "shares")
    out = []
    for r in ((j.get("data") or {}).get("rows")) or []:
        t = r.get("title", "")
        if (r.get("created", "").replace(" 0", " ") == want and str(r.get("url", "")).startswith("/articles/")
                and any(w in t.lower() for w in words)):
            out.append({"kind": "news", "headline": t.strip()[:140], "detail": f"{r.get('publisher', '')}, {r.get('ago', '')}".strip(", "),
                        "for_you": "Background on today's market. Your plan doesn't change.", "action": "No action",
                        "url": "https://www.nasdaq.com" + r["url"], "symbols": []})
        if len(out) >= k:
            break
    return out
