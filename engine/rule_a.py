"""Rule A rebuilt backtest: quarterly medium momentum (12-minus-1) with repairs.

Decision on the close of the first session of each quarter, fill at the next
session's close. Score = P[t-21]/P[t-252] - 1 in GBP. Top 10, max 2 per sector,
equal weight of the GBP 200 sleeve. Keep a holding while it ranks in the top 20.
Gate: VT above its 200-session average and market not stressed, else cash.

Known limit: the universe is TODAY's list (no delisted names, no point-in-time
membership), so results flatter momentum. Prices are price-only (no dividends).
"""
import json
import sys
from collections import defaultdict

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from data import Panel
from state import measures, classify, breadth_series
from common import admitted, COST_STOCK, COST_FUND, EXCLUDED, EXCLUDED_SECTORS, liquid, block_bootstrap_mean, max_drawdown

SLEEVE = 200.0
TOP, BUFFER, PER_SECTOR = 10, 20, 2
POINT_IN_TIME = True


def load():
    P = Panel()
    vt_usd, _ = P.aligned("VT")
    br = breadth_series(P, P.universe())
    ms = measures(vt_usd, br)
    state = classify(ms)
    gbp, close, dvol = {}, {}, {}
    for s in P.universe():
        gbp[s] = P.aligned(s, gbp=True)[0]
        close[s] = P.aligned(s)[0]
        dvol[s] = P.dollar_volume(s)
    vt = P.aligned("VT", gbp=True)[0]
    return P, ms, state, gbp, close, dvol, vt


def last_price(px, t):
    """Most recent available price at or before t (stale-price fallback)."""
    while t >= 0 and px[t] is None:
        t -= 1
    if t < 0:
        raise ValueError("no price")
    return px[t]


def quarter_starts(dates, first_t):
    out, seen = [], set()
    for t, d in enumerate(dates):
        q = (d[:4], (int(d[5:7]) - 1) // 3)
        if q not in seen:
            seen.add(q)
            if t >= first_t:
                out.append(t)
    return out


def ranking(P, gbp, close, dvol, t, sectors):
    rows = []
    for s, px in gbp.items():
        if s in EXCLUDED or sectors.get(s) in EXCLUDED_SECTORS or sectors.get(s) is None:
            continue
        if t < 252 or px[t] is None or px[t - 21] is None or px[t - 252] is None:
            continue
        if not liquid(dvol[s], close[s], t):
            continue
        if POINT_IN_TIME and not admitted(s, P.dates[t]):
            continue
        rows.append((px[t - 21] / px[t - 252] - 1, s))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return [s for _, s in rows]


def choose(ranked, held, sectors, top=TOP, buffer=BUFFER, per_sector=PER_SECTOR):
    keep = [s for s in held if s in ranked[:buffer]] if buffer else []
    count = defaultdict(int)
    for s in keep:
        count[sectors[s]] += 1
    out = list(keep)
    for s in ranked:
        if len(out) >= top:
            break
        if s in out or count[sectors[s]] >= per_sector:
            continue
        out.append(s)
        count[sectors[s]] += 1
    return out


def simulate(P, ms, state, gbp, close, dvol, vt, gate=True, buffer=BUFFER, drop_best=False):
    sectors = {s: P.sector(s) for s in gbp}
    n = len(P.dates)
    qs = quarter_starts(P.dates, 253)
    start = qs[0] + 1
    cash, units = SLEEVE, {}
    value = []
    log = []
    turnover = 0.0
    qret_rows = []
    held = []
    for k, d in enumerate(qs):
        a = d + 1
        end = qs[k + 1] + 1 if k + 1 < len(qs) else n - 1
        if a >= n:
            break
        # mark current holdings at fill close a, sell all to cash value (costs only on changes)
        def mv(t):
            return sum(u * last_price(gbp[s], t) for s, u in units.items())
        on = gate and (state[d] == "stressed" or not ms[d].get("trend_up"))
        ranked = ranking(P, gbp, close, dvol, d, sectors)
        target = [] if on else choose(ranked, held, sectors, buffer=buffer)
        if drop_best and target:
            pass
        total = cash + mv(a)
        want = total / len(target) if target else 0.0
        new_units = {}
        trade_val = 0.0
        for s in set(units) | set(target):
            p = last_price(gbp[s], a)
            cur = units.get(s, 0.0) * p
            tgt = want if s in target else 0.0
            trade_val += abs(tgt - cur)
            if s in target:
                new_units[s] = tgt / p
        cost = trade_val * COST_STOCK
        turnover += trade_val
        cash = total - want * len(target) - cost
        units = new_units
        held = target
        v0 = total  # before this quarter's trading costs, so quarter returns include them
        for t in range(a, end):
            value.append((t, cash + mv(t)))
        v1 = cash + mv(end)
        f = (vt[end] / vt[a])
        qret_rows.append({"decide": P.dates[d], "fill": P.dates[a], "until": P.dates[end], "names": target,
                          "invested": bool(target), "ret": v1 / v0 - 1, "fund": f - 1})
        log.append(qret_rows[-1])
    final_mv = sum(u * last_price(gbp[s], n - 1) for s, u in units.items())
    value.append((n - 1, cash + final_mv * (1 - COST_STOCK)))  # liquidation cost, like the fund
    t0 = value[0][0]
    fund_curve = [SLEEVE * (1 - COST_FUND) * vt[t] / vt[t0] for t, _ in value]
    fund_curve[-1] *= (1 - COST_FUND)
    vals = [v for _, v in value]
    return {"start": P.dates[t0], "end": P.dates[-1], "end_value": vals[-1], "fund_end": fund_curve[-1],
            "mdd": max_drawdown(vals), "fund_mdd": max_drawdown(fund_curve), "quarters": log,
            "turnover_x": turnover / SLEEVE}


def concentration(res, P, gbp):
    """Hindsight diagnostic: each quarter, replace the single best name's return with 0."""
    adj = []
    for q in res["quarters"]:
        if not q["names"]:
            adj.append(0.0)
            continue
        a, b = P.index[q["fill"]], P.index[q["until"]]
        rs = sorted((gbp[s][b] / gbp[s][a] - 1) if gbp[s][a] and gbp[s][b] else 0.0 for s in q["names"])
        rs[-1] = 0.0
        adj.append(sum(rs) / len(rs))
    v = SLEEVE
    for r in adj:
        v *= 1 + r
    return v


def main():
    P, ms, state, gbp, close, dvol, vt = load()
    out = {}
    for name, kw in {"A as specified": {}, "A without trend gate": {"gate": False},
                     "A without buffer": {"buffer": 0},
                     "Old study style (no gate, no buffer)": {"gate": False, "buffer": 0},
                     "A ignoring admission dates (biased)": {"pit": False}}.items():
        global POINT_IN_TIME
        POINT_IN_TIME = kw.pop("pit", True)
        r = simulate(P, ms, state, gbp, close, dvol, vt, **kw)
        rows = [[q["ret"] - q["fund"]] for q in r["quarters"]]
        r["quarter_excess"] = block_bootstrap_mean(rows)
        r["quarters_invested"] = sum(q["invested"] for q in r["quarters"])
        r["quarters_beating_fund"] = sum(q["ret"] > q["fund"] for q in r["quarters"])
        r["without_best_each_quarter"] = concentration(r, P, gbp)
        out[name] = r
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "quarters"})
    # look-ahead: ranking at d must not change if prices after d are mutated
    import random
    rng = random.Random(5)
    sectors = {s: P.sector(s) for s in gbp}
    for d in rng.sample(range(300, len(P.dates) - 5), 10):
        base = ranking(P, gbp, close, dvol, d, sectors)[:20]
        g2 = {s: v[:d + 1] + [x * rng.uniform(0.5, 1.5) if x else x for x in v[d + 1:]] for s, v in gbp.items()}
        assert ranking(P, g2, close, dvol, d, sectors)[:20] == base
    out["lookahead_tests"] = "passed 10 future-mutation checks"
    json.dump(out, open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "out_rule_a.json"), "w"), indent=1, default=float)
    for q in out["A as specified"]["quarters"]:
        print(q["decide"], "in" if q["invested"] else "cash", round(q["ret"] * 100, 1), round(q["fund"] * 100, 1), ",".join(q["names"]))


if __name__ == "__main__":
    main()
