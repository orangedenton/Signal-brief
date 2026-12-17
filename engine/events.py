"""Key market events: big companies' results, big IPOs and economic releases.
Every card: headline (insight), detail (why it matters), for_you, action, symbols.
Numbers only come from the feeds; wording is fixed templates."""
import re
from datetime import date, timedelta

import sources

BIG_CAP = 300e9        # "important" results: companies worth $300bn or more
BIG_IPO = 500e6        # "big" IPO: raising $500m or more
MAX_AHEAD = 4

ECON = [  # (pattern, countries, plain name, why it matters, what it means for you)
    (r"\b(core )?cpi\b|consumer price index", ("United States", "United Kingdom"), "inflation figures",
     "Shows how fast prices are rising.",
     "Higher-than-expected inflation can keep interest rates high, which tends to weigh on shares."),
    (r"nonfarm payrolls", ("United States",), "US jobs report",
     "The monthly count of new US jobs.", "A big surprise either way can move markets for a day or two. No action."),
    (r"fed(eral)? (funds|interest rate)|fomc", ("United States",), "US interest-rate decision",
     "The Federal Reserve sets US borrowing costs.", "Rate changes move share prices and the pound. No action."),
    (r"boe|bank of england", ("United Kingdom",), "UK interest-rate decision",
     "The Bank of England sets UK borrowing costs.", "Moves the pound, and with it the £ value of your US shares."),
    (r"ecb .*rate|deposit facility", ("Euro Zone", "Euro Area"), "euro-area interest-rate decision",
     "The European Central Bank sets euro borrowing costs.", "Usually a small effect on your money. No action."),
    (r"\bgdp\b", ("United States", "United Kingdom"), "growth figures",
     "Shows how fast the economy is growing.", "Rarely moves markets much on its own. No action."),
]


def weekday(d):
    return date.fromisoformat(d).strftime("%A")


def _country_word(c):
    return {"United States": "US", "United Kingdom": "UK"}.get(c, c)


def _econ_match(row):
    for pat, countries, name, why, you in ECON:
        if row["country"] in countries and re.search(pat, row["event"], re.I):
            nm = name if name.startswith(("US", "UK", "euro")) else f"{_country_word(row['country'])} {name}"
            return nm, why, you
    return None


def _names(rows, k=3):
    n = [r["name"].split(",")[0].replace(" Corporation", "").replace(" Inc.", "").replace(" Inc", "").strip() for r in rows[:k]]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1]


def build(day, closes_now=None, closes_prev=None, today=None):
    """day: the session just closed (iso). closes_*: {symbol: USD close} for the move after results."""
    ahead, recent, all_earnings, errors = [], [], [], []
    start = date.fromisoformat(day) + timedelta(days=1)
    nxt = sources.business_days(start, 5)

    # ---- results ahead (one card per day with a big name), and every reporter for personal matching
    for d in nxt:
        try:
            rows = sources.earnings(d)
        except Exception as e:
            errors.append(f"earnings {d}: {str(e)[:60]}")
            continue
        all_earnings += [[r["symbol"], d] for r in rows]
        big = sorted([r for r in rows if (r["cap"] or 0) >= BIG_CAP], key=lambda r: -(r["cap"] or 0))
        if big:
            ahead.append({"kind": "earnings", "date": d, "symbols": [r["symbol"] for r in big],
                          "headline": f"{_names(big)} report{'s' if len(big) == 1 else ''} results {weekday(d)}.",
                          "detail": "Results from the largest companies can move the whole market.",
                          "for_you": f"Your core fund owns a slice of {'it' if len(big) == 1 else 'each'}. No action.",
                          "action": "Be aware"})
    # ---- results just out: big names that reported around this close, with the share move
    try:
        prev = (date.fromisoformat(day) - timedelta(days=1 if date.fromisoformat(day).weekday() else 3)).isoformat()
        rows = [r for r in sources.earnings(day) if "after" not in r["time"]] + \
               [r for r in sources.earnings(prev) if "after" in r["time"]]
        big = sorted([r for r in rows if (r["cap"] or 0) >= BIG_CAP], key=lambda r: -(r["cap"] or 0))[:2]
        for r in big:
            s = r["symbol"]
            if closes_now and closes_prev and s in closes_now and s in closes_prev:
                ch = closes_now[s] / closes_prev[s] - 1
                head = f"{_names([r], 1)} reported results; shares {'rose' if ch > 0 else 'fell'} {abs(ch) * 100:.1f}%."
            else:
                head = f"{_names([r], 1)} reported results."
            recent.append({"kind": "earnings_out", "date": day, "symbols": [s], "headline": head,
                           "detail": "One of the largest companies in the market.",
                           "for_you": "Your core fund owns a slice of it. No action.", "action": "No action"})
    except Exception as e:
        errors.append(f"earnings recent: {str(e)[:60]}")

    # ---- economy: releases today (with surprise) and the next five days
    for d in [day] + nxt:
        try:
            rows = sources.economy(d)
        except Exception as e:
            errors.append(f"economy {d}: {str(e)[:60]}")
            continue
        seen = set()
        for r in rows:
            m = _econ_match(r)
            if not m or m[0] in seen:
                continue
            seen.add(m[0])
            name, why, you = m
            if d == day and r["actual"]:
                head = f"{name[0].upper() + name[1:]}: {r['actual']}"
                head += f", against {r['consensus']} expected." if r["consensus"] else "."
                recent.append({"kind": "economy", "date": d, "symbols": [], "headline": head, "detail": why,
                               "for_you": you, "action": "No action"})
            elif d != day:
                ahead.append({"kind": "economy", "date": d, "symbols": [],
                              "headline": f"{name[0].upper() + name[1:]} {weekday(d)}.", "detail": why,
                              "for_you": you, "action": "Be aware"})

    # ---- big IPOs: priced in the last week or expected in the next month
    months = {day[:7], (date.fromisoformat(day) + timedelta(days=31)).isoformat()[:7]}
    seen = set()
    for mth in sorted(months):
        try:
            rows = sources.ipos(mth)
        except Exception as e:
            errors.append(f"ipo {mth}: {str(e)[:60]}")
            continue
        for r in rows:
            if (r["size"] or 0) < BIG_IPO or r["name"] in seen or not r["date"]:
                continue
            age = (date.fromisoformat(day) - date.fromisoformat(r["date"])).days
            size = f"${r['size'] / 1e9:.1f}bn" if r["size"] >= 1e9 else f"${r['size'] / 1e6:.0f}m"
            if r["status"] == "priced" and 0 <= age <= 7:
                seen.add(r["name"])
                recent.append({"kind": "ipo", "date": r["date"], "symbols": [r["symbol"]],
                               "headline": f"{r['name']} listed in the US, raising {size}.",
                               "detail": "A big new company on the stock market.",
                               "for_you": "New listings swing a lot at first. Any bet belongs in your 20% ideas share.",
                               "action": "No action"})
            elif r["status"] == "upcoming" and -31 <= age <= 0:
                seen.add(r["name"])
                ahead.append({"kind": "ipo", "date": r["date"], "symbols": [r["symbol"]],
                              "headline": f"{r['name']} plans to list, raising about {size}.",
                              "detail": "One of the bigger stock market listings this month.",
                              "for_you": "New listings swing a lot at first. Any bet belongs in your 20% ideas share.",
                              "action": "Be aware"})
    order = {"economy": 0, "earnings": 1, "ipo": 2}
    ahead.sort(key=lambda c: (c["date"], order.get(c["kind"], 3)))
    return {"ahead": ahead[:MAX_AHEAD], "recent": recent[:3], "earnings_calendar": all_earnings, "errors": errors}
