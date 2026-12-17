"""Free price feeds, called from GitHub Actions (this code needs open internet).

Daily history: Yahoo chart API first, then Nasdaq, then Cboe (same sources the v27
Site used). FX: Frankfurter (ECB), then Yahoo. Rows are [date, close, volume, adj].
Live quotes: Yahoo chart meta (regularMarketPrice, previous close, currency).
"""
import concurrent.futures
import json
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                    "Version/17.0 Safari/605.1.15", "Accept": "application/json"}


ERRORS = {}


def get_json(url, timeout=15, tries=3):
    last = None
    for k in range(tries):
        try:
            time.sleep(0.15)  # be polite: Nasdaq throttles bursts from one address
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 - retried, then reported by caller
            last = e
            code = getattr(e, "code", None)
            time.sleep((6.0 if code in (403, 429) else 1.0) * (k + 1))
    host = urllib.parse.urlparse(url).netloc
    ERRORS[host] = ERRORS.get(host, 0) + 1
    ERRORS.setdefault(host + " last", str(last)[:80])
    raise last


def _yahoo_rows(sym):
    j = get_json("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(sym) +
                 "?interval=1d&range=2y&events=div%2Csplit")
    a = j["chart"]["result"][0]
    q = a["indicators"]["quote"][0]
    adj = (a["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    tz = ZoneInfo(a["meta"].get("exchangeTimezoneName") or "America/New_York")
    scale = 0.01 if a["meta"].get("currency") == "GBp" else 1.0
    rows = []
    for i, ts in enumerate(a.get("timestamp") or []):
        c, v, ad = q["close"][i], q["volume"][i], adj[i]
        if c is None or ad is None:
            continue
        d = datetime.fromtimestamp(ts, tz).date().isoformat()
        rows.append([d, c * scale, v or 0, ad * scale])
    cur = "GBP" if a["meta"].get("currency") in ("GBp", "GBP") else a["meta"].get("currency")
    return rows, cur


def _nasdaq_rows(sym):
    end = date.today()
    start = end - timedelta(days=740)
    cls = "etf" if sym in ("VT",) else "stocks"
    j = get_json(f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass={cls}"
                 f"&fromdate={start}&todate={end}&limit=550")
    out = []
    for r in j["data"]["tradesTable"]["rows"]:
        num = lambda x: float(str(x).replace("$", "").replace(",", ""))  # noqa: E731
        d = datetime.strptime(r["date"], "%m/%d/%Y").date().isoformat()
        p = num(r["close"])
        out.append([d, p, int(num(r["volume"])) if r.get("volume") not in (None, "N/A") else 0, p])
    out.sort()
    # Nasdaq's history only gains today's bar overnight; the quote page has the official close sooner.
    if out and out[-1][0] < last_us_session():
        try:
            c = _nasdaq_close(sym)
            if c and c[0] > out[-1][0]:
                out.append([c[0], c[1], c[2], c[1]])
        except Exception:
            pass
    return out, "USD"


def last_us_session():
    """Date of the latest weekday whose 4pm New York close has passed (holidays are caught later)."""
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo("America/New_York"))
    d = now.date() if now.hour >= 16 else now.date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.isoformat()


def _closed_part(data):
    """The regular-session close from a Nasdaq info payload, if the market has closed."""
    for part in (data.get("secondaryData") or {}, data.get("primaryData") or {}):
        ts = str(part.get("lastTradeTimestamp") or "")
        if ts.startswith("Closed at") and part.get("lastSalePrice"):
            return part, datetime.strptime(ts.replace("Closed at ", "").split(" 4:")[0].strip(), "%b %d, %Y").date().isoformat()
    return None, None


def _nasdaq_close(sym):
    cls = "etf" if sym in ("VT",) else "stocks"
    data = get_json(f"https://api.nasdaq.com/api/quote/{sym}/info?assetclass={cls}")["data"]
    part, day = _closed_part(data)
    if not part:
        return None
    num = lambda x: float(str(x).replace("$", "").replace(",", "").replace("+", ""))  # noqa: E731
    vol = (data.get("primaryData") or {}).get("volume") or 0
    try:
        vol = int(num(vol))
    except ValueError:
        vol = 0
    return day, num(part["lastSalePrice"]), vol


def _cboe_rows(sym):
    j = get_json(f"https://cdn.cboe.com/api/global/delayed_quotes/charts/historical/{sym}.json")
    out = [[r["date"][:10], float(r["close"]), float(r.get("volume") or 0), float(r["close"])] for r in j["data"][-540:]]
    return out, "USD"


def _fx_rows():
    end = date.today()
    start = end - timedelta(days=740)
    try:
        j = get_json(f"https://api.frankfurter.dev/v1/{start}..{end}?base=GBP&symbols=USD")
        return [[d, r["USD"], 0, r["USD"]] for d, r in sorted(j["rates"].items())]
    except Exception:
        rows, _ = _yahoo_rows("GBPUSD=X")
        return rows


def history(symbols, workers=4):
    """Returns ({symbol: rows}, {symbol: source}, [missing]). USD listings only, except
    symbols ending in .L (London), which are converted to GBP rows."""
    out, src, missing = {}, {}, []

    def one(s):
        if s == "GBPUSD=X":
            return s, _fx_rows(), "fx"
        order = (("yahoo", _yahoo_rows),) if s.endswith(".L") else \
            (("nasdaq", _nasdaq_rows), ("yahoo", _yahoo_rows))
        for name, fn in order:
            try:
                rows, cur = fn(s)
                if len(rows) >= 200 and (cur == "USD" or s.endswith(".L")):
                    return s, rows, name
            except Exception:
                continue
        return s, None, None

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for s, rows, name in pool.map(one, symbols):
            if rows:
                out[s], src[s] = rows, name
            else:
                missing.append(s)
    from collections import Counter
    print("sources", dict(Counter(src.values())), "errors", ERRORS, flush=True)
    return out, src, missing


def _nasdaq_quote(s):
    cls = "etf" if s in ("VT",) else "stocks"
    data = get_json(f"https://api.nasdaq.com/api/quote/{s}/info?assetclass={cls}")["data"]
    closed, _ = _closed_part(data)
    d = closed or data["primaryData"]  # after the close, show the official close, not thin after-hours trades
    num = lambda x: float(str(x).replace("$", "").replace(",", "").replace("+", ""))  # noqa: E731
    price, chg = num(d["lastSalePrice"]), num(d.get("netChange") or 0)
    return {"price": price, "prev_close": price - chg, "currency": "USD",
            "time": d.get("lastTradeTimestamp", ""), "src": "nasdaq"}


def _cboe_quote(s):
    d = get_json(f"https://cdn.cboe.com/api/global/delayed_quotes/quotes/{s}.json")["data"]
    price = d.get("current_price") or d.get("last_trade_price") or d.get("close")
    prev = d.get("prev_day_close") or d.get("previous_close")
    t = d.get("last_trade_time") or d.get("timestamp") or ""
    return {"price": float(price), "prev_close": float(prev), "currency": "USD", "time": str(t)[:16], "src": "cboe"}


def _yahoo_quote(s):
    j = get_json("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(s) + "?interval=5m&range=1d")
    m = j["chart"]["result"][0]["meta"]
    k = 0.01 if m.get("currency") == "GBp" else 1.0
    return {"price": m["regularMarketPrice"] * k,
            "prev_close": (m.get("chartPreviousClose") or m.get("previousClose")) * k,
            "currency": "GBP" if m.get("currency") in ("GBp", "GBP") else m.get("currency"),
            "time": datetime.fromtimestamp(m["regularMarketTime"], timezone.utc).isoformat(timespec="minutes"), "src": "yahoo"}


def _fx_quote():
    j = get_json("https://api.frankfurter.dev/v1/latest?base=GBP&symbols=USD")
    prev = get_json(f"https://api.frankfurter.dev/v1/{date.today() - timedelta(days=7)}..?base=GBP&symbols=USD")
    days = sorted(prev["rates"])
    p0 = prev["rates"][days[-2]]["USD"] if len(days) > 1 else j["rates"]["USD"]
    return {"price": j["rates"]["USD"], "prev_close": p0, "currency": "USD", "time": j["date"], "src": "ecb"}


def quotes(symbols, workers=6):
    """Delayed quotes: {symbol: {price, prev_close, currency, time, src}}; GBp -> GBP."""
    def one(s):
        if s == "GBPUSD=X":
            tries = (_fx_quote, lambda: _yahoo_quote(s))
        elif s.endswith(".L"):
            tries = (lambda: _yahoo_quote(s),)
        else:
            tries = (lambda: _nasdaq_quote(s), lambda: _yahoo_quote(s))
        for fn in tries:
            try:
                return s, fn()
            except Exception:
                continue
        return s, None
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        out = {s: q for s, q in pool.map(one, symbols) if q}
    print("quote errors", ERRORS, flush=True)
    return out
