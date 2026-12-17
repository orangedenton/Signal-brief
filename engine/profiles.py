"""'Tap for more': a fact sheet for every company the app mentions.

Free facts (Nasdaq, SEC): what it does, size, 52-week range, analyst consensus,
revenue and profit, cash runway for loss-making companies, latest headlines, and
for drug companies the trial sentences from their own filing.
Optional AI research (ANTHROPIC_API_KEY): the pitch, the upside, the risks and,
for biotech, how solid the evidence is, with sources. Clearly labelled as AI.
"""
import json
import os
import re
import urllib.request

from fetch import get_json

MODEL = os.environ.get("SB_RESEARCH_MODEL", "claude-sonnet-5-5")


def _v(d, *path):
    for p in path:
        d = (d or {}).get(p) if isinstance(d, dict) else None
    return d


def _num(x):
    try:
        return float(str(x).replace("$", "").replace(",", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def _sentences(text, n=2):
    s = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    s = [x for x in s if not re.match(r"^(At|We|Our)\b", x)] or s  # skip marketing openers
    return " ".join(s[:n])[:420]


def financials(sym):
    j = get_json(f"https://api.nasdaq.com/api/company/{sym}/financials?frequency=1", tries=2)
    d = j.get("data") or {}

    def table(name):
        t = d.get(name) or {}
        head = t.get("headers") or {}
        rows = {r.get("value1"): r for r in (t.get("rows") or [])}
        return head, rows
    h, inc = table("incomeStatementTable")
    _, bal = table("balanceSheetTable")
    _, cf = table("cashFlowTable")
    k = lambda rows, name, col="value2": _num((rows.get(name) or {}).get(col))  # noqa: E731  (values in $ thousands)
    rev, rev_prev = k(inc, "Total Revenue"), k(inc, "Total Revenue", "value3")
    ni = k(inc, "Net Income") or k(inc, "Net Income Applicable to Common Shareholders")
    cash = (k(bal, "Cash and Cash Equivalents") or 0) + (k(bal, "Short-Term Investments") or 0)
    op_cf = k(cf, "Net Cash Flow-Operating")
    out = {"year_end": h.get("value2"), "revenue": rev * 1e3 if rev else None,
           "revenue_growth": (rev / rev_prev - 1) if rev and rev_prev else None,
           "net_income": ni * 1e3 if ni is not None else None, "cash": cash * 1e3 if cash else None}
    if op_cf is not None and op_cf < 0 and cash:
        out["runway_years"] = round(cash / -op_cf, 1)
    return out


def news(sym, name="", k=3):
    """Recent headlines that actually name the company (the feed also returns loosely related market stories)."""
    j = get_json(f"https://api.nasdaq.com/api/news/topic/articlebysymbol?q={sym.lower()}|stocks&offset=0&limit=12", tries=2)
    word = re.sub(r"[^A-Za-z0-9 ]", "", (name or "").split(",")[0]).split()
    key = word[0].lower() if word and len(word[0]) > 2 else None
    out = []
    for r in ((j.get("data") or {}).get("rows") or []):
        t = r.get("title", "")
        if not str(r.get("url", "")).startswith("/articles/"):
            continue
        if sym.upper() in t.upper().split() or (key and key in t.lower()) or f"({sym.upper()})" in t.upper():
            out.append({"title": t.strip()[:140], "date": r.get("created", ""), "publisher": r.get("publisher", "")[:40],
                        "url": "https://www.nasdaq.com" + r["url"]})
        if len(out) >= k:
            break
    return out


_SEC_TICKERS = None


def sec_industry(sym):
    """The official industry the company files under with the SEC (e.g. 'Printed Circuit Boards')."""
    global _SEC_TICKERS
    import wildcard
    if _SEC_TICKERS is None:
        try:
            _SEC_TICKERS = {v["ticker"].upper(): v["cik_str"] for v in json.loads(wildcard._sec_get("https://www.sec.gov/files/company_tickers.json")).values()}
        except Exception:
            _SEC_TICKERS = {}
    cik = _SEC_TICKERS.get(sym.upper())
    if not cik:
        return None
    d = json.loads(wildcard._sec_get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"))
    return (d.get("sicDescription") or "").strip().capitalize() or None


def trial_quotes(text, k=3):
    """Sentences about trials and the FDA, quoted from the company's own filing."""
    import html
    text = html.unescape(text or "").replace("\u2022", "\n")
    text = re.sub(r"([.!?][\u201d\"\u2019])\s+", r"\1\n", text)
    keys = r"primary endpoint|statistically significant|p\s*[<=]|Phase 3|Phase III|met its|did not meet|advisory committee|complete response|NDA|BLA|PDUFA"
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n", re.sub(r"[ \t\r\f\v]+", " ", text or "")):
        s = s.strip()
        if (re.search(keys, s, re.I) and 40 < len(s) < 360 and s not in out
                and not re.search(r"\b(I|we) (look forward|am|are (excited|pleased|thrilled))|\bsaid\b", s, re.I)):
            s = re.sub(r"^(Document\s+)?Exhibit\s+99\.\d\s*", "", s)
            out.append(s.strip())
        if len(out) >= k:
            break
    return out


def profile(sym, price=None):
    p = {"symbol": sym}
    try:
        d = get_json(f"https://api.nasdaq.com/api/company/{sym}/company-profile", tries=2).get("data") or {}
        p.update(name=_v(d, "CompanyName", "value"), sector=_v(d, "Sector", "value"), industry=_v(d, "Industry", "value"),
                 about=_sentences(_v(d, "CompanyDescription", "value")), website=_v(d, "CompanyUrl", "value"))
    except Exception:
        pass
    try:
        s = (get_json(f"https://api.nasdaq.com/api/quote/{sym}/summary?assetclass=stocks", tries=2).get("data") or {}).get("summaryData") or {}
        hl = str(_v(s, "FiftTwoWeekHighLow", "value") or "").replace("$", "").split("/")
        p["cap"] = _num(_v(s, "MarketCap", "value"))
        if len(hl) == 2:
            p["high52"], p["low52"] = _num(hl[0]), _num(hl[1])
    except Exception:
        pass
    try:
        c = (get_json(f"https://api.nasdaq.com/api/analyst/{sym}/targetprice", tries=2).get("data") or {}).get("consensusOverview") or {}
        if c.get("priceTarget"):
            p["analysts"] = {"target": c["priceTarget"], "low": c.get("lowPriceTarget"), "high": c.get("highPriceTarget"),
                             "buy": c.get("buy", 0), "hold": c.get("hold", 0), "sell": c.get("sell", 0)}
    except Exception:
        pass
    try:
        p["financials"] = financials(sym)
    except Exception:
        pass
    try:
        p["news"] = news(sym, p.get("name", ""))
    except Exception:
        pass
    try:
        p["official_industry"] = sec_industry(sym)
    except Exception:
        pass
    if price:
        p["price"] = price
    p["case"] = case_from_facts(p)
    return p


def _pct(x):
    return f"{abs(x) * 100:.0f}%"


def case_from_facts(p):
    """Plain case for / against built only from the numbers above (no opinions)."""
    pro, con = [], []
    a, f, price = p.get("analysts"), p.get("financials") or {}, p.get("price")
    if a and price:
        up = a["target"] / price - 1
        n = a["buy"] + a["hold"] + a["sell"]
        (pro if up > 0 else con).append(
            f"{n} analysts' average target is ${a['target']:.2f}, {_pct(up)} {'above' if up > 0 else 'below'} today's price "
            f"({a['buy']} buy, {a['hold']} hold, {a['sell']} sell).")
    if f.get("revenue_growth") is not None:
        g = f["revenue_growth"]
        (pro if g > 0.1 else con if g < 0 else pro).append(f"Sales {'grew' if g >= 0 else 'shrank'} {_pct(g)} last year.")
    if f.get("net_income") is not None:
        (pro if f["net_income"] > 0 else con).append("It made a profit last year." if f["net_income"] > 0 else "It lost money last year.")
    if f.get("runway_years") is not None:
        r = f["runway_years"]
        (con if r < 1.5 else pro).append(f"At last year's spending, its cash lasts about {r:.1f} years"
                                         + (", so it may need to raise money (which usually hits the share price)." if r < 1.5 else "."))
    if price and p.get("high52") and p.get("low52"):
        off = 1 - price / p["high52"]
        if off >= 0.4:
            con.append(f"It's {_pct(off)} below its 52-week high of ${p['high52']:.2f}: something went wrong this year.")
        elif price / p["low52"] - 1 >= 1:
            con.append(f"It has more than doubled from its 52-week low of ${p['low52']:.2f}: a lot of good news may be in the price.")
    return {"for": pro, "against": con}


# ---------- AI research (free: GitHub Models inside GitHub Actions) ----------
AI_SYSTEM = """You are a sceptical equity analyst writing for a UK beginner who might bet £10-20 for fun.
Use the FACTS provided. You may add well-established general knowledge about the company, its products or the drug
and its history, but never invent numbers, dates or events, and say "unclear" when you don't know.
Plain English, short sentences, no jargon. Never tell the reader to buy or sell."""

AI_USER = """Company: {name} ({sym})
Why it's on the list today: {why}
FACTS (JSON): {facts}

Return only JSON with these keys:
"what": one sentence a 12-year-old would understand about what the company does and who pays it,
"pitch": how the company could win, 2 sentences,
"upside": what a win could mean for the share price, using only the analysts' targets or other numbers in FACTS; else "unclear",
"risks": a list of the 2-3 biggest ways this goes wrong,
"evidence": for drug companies, how strong the trial evidence in FACTS looks and any red flags you know of (failed or mixed trials,
  FDA pushback, controversies like aducanumab's 2021 approval); for others, how solid the story looks,
"verdict": exactly one of "Pure gamble", "Speculative with a real case", "Avoid",
"confidence": "low", "medium" or "high" """

GH_MODELS = ["openai/gpt-4.1", "openai/gpt-4.1-mini", "openai/gpt-4o-mini"]


def _chat_github(system, user):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None, None
    last = None
    for model in GH_MODELS:
        body = {"model": model, "temperature": 0.2, "max_tokens": 900,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        req = urllib.request.Request("https://models.github.ai/inference/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                              "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                out = json.loads(r.read())
            return out["choices"][0]["message"]["content"], model
        except Exception as e:
            last = e
            continue
    raise last


def ai_research(sym, name, why, facts):
    """Free AI write-up from the facts gathered tonight. Returns None when no model is available."""
    text, model = _chat_github(AI_SYSTEM, AI_USER.format(name=name, sym=sym, why=why, facts=json.dumps(facts)[:6000]))
    if not text:
        return None
    res = json.loads(text[text.find("{"): text.rfind("}") + 1])
    banned = re.compile(r"\b(buy|sell) (it|now|this|the stock|shares|the shares)\b|\bguarantee", re.I)
    for k in ("what", "pitch", "upside", "evidence"):
        v = str(res.get(k, "") or "")
        res[k] = "" if banned.search(v) else v[:600]
    res["risks"] = [str(x)[:240] for x in (res.get("risks") or []) if not banned.search(str(x))][:3]
    res["verdict"] = res.get("verdict") if res.get("verdict") in ("Pure gamble", "Speculative with a real case", "Avoid") else "Pure gamble"
    res["confidence"] = res.get("confidence") if res.get("confidence") in ("low", "medium", "high") else "low"
    res["sources"] = []
    res["by"] = f"AI summary ({model.split('/')[-1]}) from the facts on this page. It can be wrong: check the filing and news links."
    return res
