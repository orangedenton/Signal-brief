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


def get_json(url, timeout=20, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 - retried, then reported by caller
            last = e
            time.sleep(1.5 * (k + 1))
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
    return sorted(out), "USD"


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


def history(symbols, workers=6):
    """Returns ({symbol: rows}, {symbol: source}, [missing]). USD listings only, except
    symbols ending in .L (London), which are converted to GBP rows."""
    out, src, missing = {}, {}, []

    def one(s):
        if s == "GBPUSD=X":
            return s, _fx_rows(), "fx"
        for name, fn in (("yahoo", _yahoo_rows), ("nasdaq", _nasdaq_rows), ("cboe", _cboe_rows)):
            if name != "yahoo" and s.endswith(".L"):
                break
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
    return out, src, missing


def quotes(symbols, workers=6):
    """Live (delayed) quotes: {symbol: {price, prev_close, currency, time}} in the
    listing's currency (GBp converted to GBP)."""
    def one(s):
        try:
            j = get_json("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(s) +
                         "?interval=5m&range=1d", tries=2)
            m = j["chart"]["result"][0]["meta"]
            k = 0.01 if m.get("currency") == "GBp" else 1.0
            return s, {"price": m["regularMarketPrice"] * k,
                       "prev_close": (m.get("chartPreviousClose") or m.get("previousClose")) * k,
                       "currency": "GBP" if m.get("currency") in ("GBp", "GBP") else m.get("currency"),
                       "time": datetime.fromtimestamp(m["regularMarketTime"], timezone.utc).isoformat(timespec="minutes")}
        except Exception:
            return s, None
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        return {s: q for s, q in pool.map(one, symbols) if q}
