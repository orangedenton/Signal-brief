"""Wild card: small speculative bets (£10-20), kept apart from the plan.

Ideas come from free data, every idea is tracked on paper with one mechanical rule
(sell at +100%, otherwise after 20 trading days), and the section shows its own
running odds. Research says lottery-like shares lose money on average, so the
section says that plainly too.

Kinds:
  rocket   - small company up 20%+ today on heavy trading (and how many traders bet against it)
  washout  - small company down 30%+ today on heavy trading (bounce bet)
  fda      - FDA decision due within 21 days, found in the company's own SEC filing
  ipo      - big new listing from the last 30 days, vs its offer price
"""
import json
import os
import re
import urllib.request
from datetime import date, datetime, timedelta

from fetch import UA, get_json
import sources

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, "state", "wild_record.json")
MIN_CAP, MAX_CAP = 50e6, 5e9
MIN_PRICE, MIN_DOLLAR_VOL = 1.0, 5e6
HOLD_DAYS, TARGET = 20, 1.0           # paper rule: sell at +100%, otherwise after 20 sessions
MAX_PER_DAY = 5
EXCLUDED = {"IQV"}
SEC_UA = {"User-Agent": "SignalBrief research contact@example.com", "Accept": "*/*"}
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def _num(x):
    try:
        return float(str(x).replace("$", "").replace(",", "").replace("%", "").strip())
    except ValueError:
        return None


def screener():
    """All US-listed shares: {symbol: {name, price, pct, volume, cap, industry}}."""
    j = get_json("https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&offset=0&download=true", timeout=40)
    d = j["data"]
    rows = d.get("rows") or (d.get("table") or {}).get("rows") or []
    out = {}
    for r in rows:
        s = (r.get("symbol") or "").strip().upper()
        p, pc, v, c = _num(r.get("lastsale")), _num(r.get("pctchange")), _num(r.get("volume")), _num(r.get("marketCap"))
        if s and p:
            out[s] = {"name": re.sub(r"\s+(Common Stock|Ordinary Shares|Class A.*|American Depositary.*)$", "", (r.get("name") or "").strip()),
                      "price": p, "pct": (pc or 0) / 100, "volume": v or 0, "cap": c or 0, "industry": r.get("industry", "")}
    return out


def short_interest(sym):
    try:
        j = get_json(f"https://api.nasdaq.com/api/quote/{sym}/short-interest?assetClass=stocks", tries=2)
        r = j["data"]["shortInterestTable"]["rows"][0]
        return {"days_to_cover": float(r["daysToCover"]), "date": r["settlementDate"],
                "avg_volume": float(str(r["avgDailyShareVolume"]).replace(",", ""))}
    except Exception:
        return None


def _money(x):
    return f"${x / 1e9:.1f}bn" if x >= 1e9 else f"${x / 1e6:.0f}m"


def movers(scr):
    small = {s: r for s, r in scr.items() if MIN_CAP <= r["cap"] <= MAX_CAP and r["price"] >= MIN_PRICE
             and r["price"] * r["volume"] >= MIN_DOLLAR_VOL and s not in EXCLUDED and "^" not in s and "/" not in s}
    ups = sorted([(s, r) for s, r in small.items() if r["pct"] >= 0.20], key=lambda x: -x[1]["price"] * x[1]["volume"])[:2]
    downs = sorted([(s, r) for s, r in small.items() if r["pct"] <= -0.30], key=lambda x: -x[1]["price"] * x[1]["volume"])[:2]
    ideas = []
    for s, r in ups:
        si = short_interest(s)
        fuel = (f" Short sellers would need {si['days_to_cover']:.0f} days of normal trading to buy back, which can force them to chase the price."
                if si and si["days_to_cover"] >= 5 else "")
        usual = (f", about {r['volume'] / si['avg_volume']:.0f} times its usual trading" if si and si.get("avg_volume")
                 and r["volume"] / si["avg_volume"] >= 2 else "")
        ideas.append({"kind": "rocket", "symbol": s, "name": r["name"], "price": r["price"], "cap": r["cap"],
                      "headline": f"{r['name']} jumped {r['pct'] * 100:.0f}% today.",
                      "detail": f"A {_money(r['cap'])} company with ${r['price'] * r['volume'] / 1e6:.0f}m of shares traded today{usual}.{fuel}",
                      "risk": "Shares that jump like this lose money on average afterwards. A bet on the run continuing."})
    for s, r in downs:
        ideas.append({"kind": "washout", "symbol": s, "name": r["name"], "price": r["price"], "cap": r["cap"],
                      "headline": f"{r['name']} fell {abs(r['pct']) * 100:.0f}% today.",
                      "detail": f"A {_money(r['cap'])} company with ${r['price'] * r['volume'] / 1e6:.0f}m traded in the sell-off.",
                      "risk": "A bet on a bounce. Some recover part of the fall within weeks; many keep falling."})
    return ideas


def _sec_get(url, tries=3):
    import time
    last = None
    for k in range(tries):
        try:
            time.sleep(0.3)  # SEC asks for no more than 10 requests a second
            req = urllib.request.Request(url, headers=SEC_UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(3 * (k + 1))
    raise last


def fda(day, scr, horizon=21):
    """FDA decision dates ('PDUFA') due within `horizon` days, from companies' own SEC filings."""
    start = (date.fromisoformat(day) - timedelta(days=150)).isoformat()
    url = ("https://efts.sec.gov/LATEST/search-index?q=%22PDUFA%22&forms=8-K,10-Q,10-K"
           f"&dateRange=custom&startdt={start}&enddt={day}")
    hits = json.loads(_sec_get(url))["hits"]["hits"]
    found, latest = {}, {}
    for h in hits[:60]:
        src = h["_source"]
        m = re.search(r"\(([A-Z]{1,5})\)", " ".join(src.get("display_names") or []))
        if not m:
            continue
        sym = m.group(1)
        if sym in EXCLUDED or sym not in scr or not (MIN_CAP <= scr[sym]["cap"] <= 10e9):
            continue
        adsh, fname = h["_id"].split(":")
        cik = src["ciks"][0].lstrip("0")
        doc = f"https://www.sec.gov/Archives/edgar/data/{cik}/{adsh.replace('-', '')}/{fname}"
        try:
            text = re.sub(r"<[^>]+>", " ", _sec_get(doc))
        except Exception:
            continue
        dates = []
        for mm in re.finditer(r"PDUFA[^.]{0,160}?((?:" + MONTHS + r")\s+\d{1,2},\s+20\d\d)", text):
            try:
                dates.append(datetime.strptime(mm.group(1).replace("  ", " "), "%B %d, %Y").date())
            except ValueError:
                continue
        future = [w for w in dates if w > date.fromisoformat(day)]
        if not future:
            continue
        filed = src.get("file_date") or ""
        # the company's most recent filing wins: dates get moved, and old filings go stale
        if sym not in latest or filed > latest[sym]["filed"]:
            latest[sym] = {"when": min(future), "doc": doc, "filed": filed}
    for sym, f in latest.items():
        if 0 < (f["when"] - date.fromisoformat(day)).days <= horizon:
            found[sym] = f
    ideas = []
    for sym, f in sorted(found.items(), key=lambda x: x[1]["when"])[:2]:
        r = scr[sym]
        ideas.append({"kind": "fda", "symbol": sym, "name": r["name"], "price": r["price"], "cap": r["cap"],
                      "date": f["when"].isoformat(), "source": f["doc"],
                      "headline": f"{r['name']}: FDA decision due {f['when'].strftime('%a %-d %b')}.",
                      "detail": f"A {_money(r['cap'])} company; the date is in its own SEC filing of {f['filed']}.",
                      "risk": "All or nothing. Small drug companies can double on approval or halve on rejection, "
                              "and often rise before the date then fall after it."})
    return ideas


def ipos(day, scr):
    ideas = []
    for mth in sorted({day[:7], (date.fromisoformat(day) - timedelta(days=28)).isoformat()[:7]}):
        try:
            rows = sources.ipos(mth)
        except Exception:
            continue
        for r in rows:
            if (r["status"] != "priced" or (r["size"] or 0) < 100e6 or not r["date"] or r["symbol"] not in scr
                    or scr[r["symbol"]]["cap"] > 20e9):  # wild cards are small: skip giant listings
                continue
            age = (date.fromisoformat(day) - date.fromisoformat(r["date"])).days
            offer = _num(r["price"])
            if not (1 <= age <= 30) or not offer:
                continue
            now = scr[r["symbol"]]["price"]
            ch = now / offer - 1
            ideas.append({"kind": "ipo", "symbol": r["symbol"], "name": r["name"], "price": now, "cap": scr[r["symbol"]]["cap"],
                          "headline": f"{r['name']} is {'up' if ch >= 0 else 'down'} {abs(ch) * 100:.0f}% since listing.",
                          "detail": f"Listed {age} days ago at ${offer:.2f}, raising {_money(r['size'])}.",
                          "risk": "New listings swing hard for months, and many end their first year below the offer price."})
    return sorted(ideas, key=lambda x: -x["cap"])[:2]


# ---------- paper record: every idea, one mechanical rule ----------
def load_record():
    try:
        return json.load(open(RECORD))
    except Exception:
        return {"ideas": []}


def update_record(rec, day, scr, new):
    for i in rec["ideas"]:
        if i.get("closed"):
            continue
        p = scr.get(i["symbol"], {}).get("price")
        if p is None:
            continue
        i["last"], i["days"] = p, i.get("days", 0) + (1 if i.get("last_day") != day else 0)
        i["last_day"] = day
        i["best"] = max(i.get("best", 0), p / i["entry"] - 1)
        if p / i["entry"] - 1 >= TARGET:
            i.update(closed=day, result=TARGET, how="doubled")
        elif i["days"] >= HOLD_DAYS:
            i.update(closed=day, result=p / i["entry"] - 1, how="time")
    open_now = {i["symbol"] for i in rec["ideas"] if not i.get("closed")}
    for n in new:
        if n["symbol"] not in open_now:
            open_now.add(n["symbol"])
            rec["ideas"].append({"symbol": n["symbol"], "kind": n["kind"], "opened": day, "entry": n["price"],
                                 "last": n["price"], "last_day": day, "days": 0, "best": 0.0})
    return rec


def odds(rec):
    done = [i for i in rec["ideas"] if i.get("closed")]
    if not done:
        return {"n": 0, "text": "No finished wild cards yet. The app tracks every one, on paper, with the same rule."}
    dbl = sum(i["how"] == "doubled" for i in done)
    lost = sum(i["result"] < 0 for i in done)
    res = sorted(i["result"] for i in done)
    med = res[len(res) // 2]
    return {"n": len(done), "doubled": dbl, "lost": lost, "median": med,
            "text": f"So far {len(done)} wild cards finished: {dbl} doubled, {lost} lost money, "
                    f"median result {'+' if med >= 0 else '−'}{abs(med) * 100:.0f}%."}


def build(day):
    scr = screener()
    ideas, errors = [], []
    for name, fn in (("fda", lambda: fda(day, scr)), ("movers", lambda: movers(scr)), ("ipo", lambda: ipos(day, scr))):
        try:
            ideas += fn()
        except Exception as e:
            errors.append(f"{name}: {str(e)[:80]}")
    uniq, seen = [], set()
    for i in ideas:
        if i["symbol"] not in seen:
            seen.add(i["symbol"])
            uniq.append(i)
    ideas = uniq[:MAX_PER_DAY]
    rec = update_record(load_record(), day, scr, ideas)
    os.makedirs(os.path.dirname(RECORD), exist_ok=True)
    json.dump(rec, open(RECORD, "w"))
    recent = [i for i in rec["ideas"] if (date.fromisoformat(day) - date.fromisoformat(i["opened"])).days <= 60]
    return {"ideas": ideas, "odds": odds(rec), "prices": {i["symbol"]: i["last"] for i in recent},
            "track": [{k: i.get(k) for k in ("symbol", "kind", "opened", "entry", "last", "best", "closed", "result", "how")}
                      for i in recent[-30:]], "errors": errors}
