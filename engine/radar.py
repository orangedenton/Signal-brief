"""Market Shift Radar: six gauges professionals watch, each in plain words with
its own history ("what usually happened next").

Every card has the same shape: headline (the insight), detail (why it matters),
for_you (what it means for you), action (fixed label), and a base rate.
Thresholds are fixed here and were set before looking at any outcomes.
"""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_PATH = os.path.join(HERE, "ref", "baserates.json")
SPACING = 60  # sessions between counted events, so one episode counts once


# ---------- gauge rules (value histories are lists of (date, value), oldest first) ----------
def _sma(v, n):
    return sum(v[-n:]) / n if len(v) >= n else None


def trend_state(levels):
    if len(levels) < 252:
        return None
    s = _sma(levels, 200)
    fall = 1 - levels[-1] / max(levels[-252:])
    if levels[-1] >= s:
        return "calm"
    return "stress" if fall >= 0.15 else "watch"


def fear_state(vix):
    x = vix[-1]
    return "calm" if x < 20 else "watch" if x < 30 else "stress"


def credit_state(spread):
    if len(spread) < 64:
        return None
    ch = spread[-1] - spread[-64]
    return "calm" if ch < 0.25 else "watch" if ch < 0.6 else "stress"


def curve_state(c):
    if c[-1] < 0:
        return "watch"
    if len(c) > 252 and min(c[-252:]) < 0:
        return "watch"  # recently un-inverted: historically close to slowdowns, timing poor
    return "calm"


def fx_state(gbpusd):
    if len(gbpusd) < 64:
        return None
    ch = abs(gbpusd[-1] / gbpusd[-64] - 1)
    return "calm" if ch < 0.04 else "watch" if ch < 0.08 else "stress"


def breadth_state(b):
    return "calm" if b > 0.5 else "watch" if b > 0.3 else "stress"


# ---------- words ----------
def pct(x):
    return f"{abs(x) * 100:.0f}%"


TEXT = {
    "trend": {
        "name": "Trend",
        "calm": ("Global shares are in an uptrend.", "Prices are above their 200-day average.",
                 "Nothing to do. Uptrends are when staying invested pays most."),
        "watch": ("Global shares slipped below their long-run trend.", "Prices are under their 200-day average.",
                  "Often just a pause. Keep your plan; no need to sell."),
        "stress": ("Global shares are in a downtrend.", "Prices are well below their 200-day average and their high.",
                   "This is when panic selling does the most damage. Keep your plan."),
    },
    "fear": {
        "name": "Fear",
        "calm": ("Investors are calm.", "The volatility index (VIX) is low.", "Nothing to do."),
        "watch": ("Investors are getting nervous.", "The volatility index (VIX) is above its usual range.",
                  "Expect bigger daily swings. Nothing to do."),
        "stress": ("Fear is high.", "The volatility index (VIX) is at levels seen in sell-offs.",
                   "Fear spikes were usually followed by better-than-normal returns, though not always. Don't sell; keep your plan."),
    },
    "credit": {
        "name": "Credit",
        "calm": ("Borrowing stress is low.", "Riskier companies pay normal extra interest.", "Nothing to do."),
        "watch": ("Borrowing costs for riskier companies are rising.",
                  "Lenders are asking for more extra interest than three months ago.",
                  "An early warning, not a reason to act."),
        "stress": ("Credit stress is rising fast.", "Lenders sharply raised the extra interest they demand.",
                   "Expect bigger swings for a while. Keep your plan; hold off on new speculative bets."),
    },
    "curve": {
        "name": "Rates",
        "calm": ("Interest rates look normal.", "Long-term rates are above short-term rates.", "Nothing to do."),
        "watch": ("The yield curve is flashing a slowdown warning.",
                  "Short-term rates were recently above long-term rates, a pattern seen before past recessions.",
                  "Its timing is poor, often a year or more. No action."),
    },
    "fx": {
        "name": "Pound",
        "calm": ("The pound is steady against the dollar.", "Currency moves are small.", "No effect worth noting."),
        "watch": ("The pound moved a lot against the dollar.", "It changed noticeably over three months.",
                  "This changes the £ value of US shares you own, without them moving."),
        "stress": ("The pound made a big move against the dollar.", "One of its larger three-month moves.",
                   "Expect your US shares to look different in £, even if they didn't move in $."),
    },
    "breadth": {
        "name": "Breadth",
        "calm": ("Most shares are rising together.", "Over half of large US companies are in an uptrend.", "Nothing to do."),
        "watch": ("Fewer shares are joining in.", "Under half of large US companies are in an uptrend.",
                  "Gains rely on fewer companies. Nothing to do."),
        "stress": ("Most shares are falling.", "Fewer than 3 in 10 large US companies are in an uptrend.",
                   "A broad sell-off, not about your picks. Keep your plan."),
    },
}


def base_rate_text(key, base):
    b = (base or {}).get(key)
    nrm = (base or {}).get("normal")
    if not b or not b.get("n"):
        return None
    sign = lambda x: ("+" if x >= 0 else "−") + f"{abs(x) * 100:.0f}%"  # noqa: E731
    h3, h12 = b["h63"], b["h252"]
    out = (f"Since {b['since']} this happened {b['n']} times. Shares were higher 3 months later in "
           f"{h3['up']} of {h3['n']} (median {sign(h3['median'])}), and a year later in {h12['up']} of {h12['n']} "
           f"(median {sign(h12['median'])}).")
    if nrm:
        out += (f" In an ordinary period: {round(nrm['h63']['share_up'] * 10)} in 10 after 3 months (median "
                f"{sign(nrm['h63']['median'])}), {round(nrm['h252']['share_up'] * 10)} in 10 after a year (median {sign(nrm['h252']['median'])}).")
    return out


# ---------- research: base rates from history (run on GitHub, writes ref/baserates.json) ----------
def _forward(market, idx, h):
    if idx + h >= len(market):
        return None
    v = 1.0
    for k in range(idx + 1, idx + h + 1):
        v *= 1 + market[k][1]
    return v - 1


def _stats(market, idxs):
    out = {}
    for h, name in ((21, "h21"), (63, "h63"), (252, "h252")):
        f = [x for x in (_forward(market, i, h) for i in idxs) if x is not None]
        out[name] = {"up": sum(x > 0 for x in f), "n": len(f), "median": round(st.median(f), 4) if f else None,
                     "share_up": round(sum(x > 0 for x in f) / len(f), 3) if f else None}
    return out


def _events(dates, states, want="stress"):
    """First day of each episode in state `want`, with SPACING sessions between counted events."""
    out, last = [], -10 ** 9
    for k in range(1, len(dates)):
        if states[k] == want and states[k - 1] != want and k - last >= SPACING:
            out.append(dates[k])
            last = k
    return out


def build_baserates(market, series):
    """market: [(date, daily total return)] from Ken French; series: {name: {date: value}}."""
    mdates = [d for d, _ in market]
    pos = {d: i for i, d in enumerate(mdates)}
    level, lv = [], 1.0
    for _, r in market:
        lv *= 1 + r
        level.append(lv)

    def to_idx(days):
        out = []
        for d in days:
            # first market date on or after d
            lo, hi = 0, len(mdates) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if mdates[mid] < d:
                    lo = mid + 1
                else:
                    hi = mid
            if mdates[lo] >= d:
                out.append(lo)
        return out

    res = {"built_from": {"market": f"{mdates[0]} to {mdates[-1]}"}}
    res["normal"] = _stats(market, list(range(0, len(market), 5)))
    # trend on the market itself
    tstates = [None] * len(level)
    for k in range(252, len(level)):
        tstates[k] = trend_state(level[k - 252:k + 1])
    ev = _events(mdates, tstates, "stress")
    res["trend"] = {"since": mdates[252][:4], "n": len(ev), **_stats(market, to_idx(ev))}

    def series_events(name, rule, want="stress", window=300):
        s = sorted(series[name].items())
        d = [x for x, _ in s]
        v = [y for _, y in s]
        states = [None] * len(v)
        for k in range(len(v)):
            states[k] = rule(v[max(0, k - window):k + 1]) if k >= 64 else None
        return d, states

    d, s = series_events("VIXCLS", fear_state)
    ev = _events(d, s)
    res["fear"] = {"since": d[0][:4], "n": len(ev), **_stats(market, to_idx(ev))}
    d, s = series_events("BAA10Y", credit_state)
    ev = _events(d, s)
    res["credit"] = {"since": d[0][:4], "n": len(ev), **_stats(market, to_idx(ev))}
    d, s = series_events("T10Y2Y", lambda c: "watch" if c[-1] < 0 else "calm")
    ev = _events(d, s, "watch")
    res["curve"] = {"since": d[0][:4], "n": len(ev), **_stats(market, to_idx(ev))}
    # shift: at least two of trend, fear, credit in stress on the same day (since VIX starts in 1990)
    vix, baa = series["VIXCLS"], series["BAA10Y"]
    vd = sorted(vix)
    baa_s = sorted(baa.items())
    baa_pos = {dd: i for i, (dd, _) in enumerate(baa_s)}
    bvals = [y for _, y in baa_s]
    shift = []
    for k, dday in enumerate(mdates):
        if dday < vd[0] or tstates[k] is None:
            continue
        n = (tstates[k] == "stress") + (vix.get(dday, 0) >= 30)
        bi = baa_pos.get(dday)
        if bi is not None and bi >= 64:
            n += bvals[bi] - bvals[bi - 63] >= 0.6
        shift.append("stress" if n >= 2 else "calm")
    sd = [dday for dday in mdates if dday >= vd[0]][-len(shift):]
    ev = _events(sd, shift)
    res["shift"] = {"since": sd[0][:4], "n": len(ev), "dates": ev, **_stats(market, to_idx(ev))}
    return res


# ---------- live gauges ----------
def gauges(vt_levels, breadth_now, series, base=None):
    """vt_levels: VT closes (USD), oldest first. series: {'VIXCLS': {...}, 'BAA10Y': {...},
    'T10Y2Y': {...}, 'DEXUSUK': {...}} (latest few years is enough). Returns cards."""
    base = base if base is not None else (json.load(open(BASE_PATH)) if os.path.exists(BASE_PATH) else {})

    def vals(name):
        s = series.get(name) or {}
        return [v for _, v in sorted(s.items())]

    cards = []
    plan = [("trend", lambda: trend_state(vt_levels)),
            ("fear", lambda: fear_state(vals("VIXCLS"))),
            ("credit", lambda: credit_state(vals("BAA10Y"))),
            ("curve", lambda: curve_state(vals("T10Y2Y"))),
            ("fx", lambda: fx_state(vals("DEXUSUK"))),
            ("breadth", lambda: breadth_state(breadth_now) if breadth_now is not None else None)]
    for key, fn in plan:
        try:
            state = fn()
        except Exception:
            state = None
        if state is None:
            continue
        head, why, you = TEXT[key][state] if state in TEXT[key] else TEXT[key]["watch"]
        if key == "fx":
            v = vals("DEXUSUK")
            ch = v[-1] / v[-64] - 1
            if state != "calm":
                head = f"The pound {'rose' if ch > 0 else 'fell'} {pct(ch)} against the dollar in three months."
                you = ("Your US shares are worth less in £ for that reason alone." if ch > 0
                       else "Your US shares are worth more in £ for that reason alone.")
        card = {"key": key, "name": TEXT[key]["name"], "state": state, "headline": head, "detail": why,
                "for_you": you, "action": "No action", "base_rate": base_rate_text(key, base) if state == "stress" or
                (key == "curve" and state == "watch") else None}
        cards.append(card)
    stressed = [c["key"] for c in cards if c["state"] == "stress" and c["key"] in ("trend", "fear", "credit", "breadth")]
    shift = None
    if len(stressed) >= 2:
        names = " and ".join(TEXT[k]["name"].lower() for k in stressed)
        shift = {"key": "shift", "name": "Shift", "state": "stress",
                 "headline": "Market shift detected.",
                 "detail": f"Several warning gauges turned at once: {names}.",
                 "for_you": "In the past these moments rewarded people who kept investing, though some got worse first. "
                            "Keep topping up your core fund as planned, or sooner; don't sell.",
                 "action": "Be aware", "base_rate": base_rate_text("shift", base)}
    return cards, shift
