"""Rule B rebuilt backtest: fresh earnings surprise, decision-date labels.

Clock: event index i = first session strictly after the filing date (so the
filing was public before that session's close). Decision at close of i,
order filled at close of i+1, exit at close of i+21 (20 sessions held).
Only events whose decision day is i are eligible (freshness = 1 session).
"""
import json
import sys
from collections import defaultdict

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from data import Panel, PACK
from state import measures, classify, breadth_series
from common import (admitted, COST_STOCK, COST_FUND, EXCLUDED, EXCLUDED_SECTORS, net_return, liquid,
                    block_bootstrap_mean, max_drawdown)

HOLD = 20
STAKE = 50.0          # 5% of a GBP 1,000 account
SLEEVE = 200.0        # 20% of the account
MAX_OPEN = 3
STOP = 0.10
P_MIN, S_MIN = 1.0, 0.0


def load():
    P = Panel()
    F = json.load(open(f"{PACK}/generated/features.json"))
    assert F["dates"] == P.dates
    vt_usd, _ = P.aligned("VT")
    br = breadth_series(P, P.universe())
    state = classify(measures(vt_usd, br))
    close, dvol = {}, {}
    for s in F["prices"]:
        close[s] = P.aligned(s)[0]
        dvol[s] = P.dollar_volume(s)
    return P, F, state, close, dvol


def qualifies(e):
    return e["x"][0] >= P_MIN and e["x"][1] >= S_MIN


def trade_path(px, entry_t, hold=HOLD, stop=STOP, last=None):
    """Returns (exit_t, exit_reason). Stop checked on closes; exit next close."""
    last = len(px) - 1 if last is None else last
    end = entry_t + hold
    for k in range(entry_t + 1, min(end, last) + 1):
        if px[k] is None:
            continue
        if stop and px[k] <= px[entry_t] * (1 - stop) and k < end:
            return min(k + 1, last), "stop"
    if end > last:
        return last, "open"
    return end, "time"


def peer_return(F, sector, sym, a, b):
    rs = []
    for s, px in F["prices"].items():
        if s == sym or s == "VT" or F_sector.get(s) != sector:
            continue
        if px[a] and px[b]:
            rs.append(px[b] / px[a] - 1)
    return sum(rs) / len(rs) if rs else None


F_sector = {}


def simulate(P, F, state, close, dvol, use_state=True, stop=STOP, signal=qualifies, max_open=MAX_OPEN,
             decide_hook=None):
    by_day = defaultdict(list)
    for e in F["events"]:
        F_sector[e["s"]] = e["sector"]
        by_day[e["i"]].append(e)
    last = len(P.dates) - 1
    gbp = F["prices"]
    vt = gbp["VT"]
    open_pos, trades, skipped = [], [], defaultdict(int)
    for d in range(len(P.dates) - 1):
        open_pos = [p for p in open_pos if p["exit_t"] > d]
        cands = []
        for e in by_day.get(d, []):
            s = e["s"]
            if not signal(e):
                continue
            if s in EXCLUDED or e["sector"] in EXCLUDED_SECTORS:
                skipped["excluded"] += 1
                continue
            if not liquid(dvol[s], close[s], d):
                skipped["illiquid"] += 1
                continue
            if not admitted(s, P.dates[d]):
                skipped["not_yet_in_index"] += 1
                continue
            if gbp[s][d + 1] is None:
                skipped["no_entry_price"] += 1
                continue
            cands.append(e)
        if not cands:
            continue
        if use_state and state[d] == "stressed":
            skipped["stressed"] += len(cands)
            continue
        cands.sort(key=lambda e: (-e["x"][0], e["s"]))
        if decide_hook:
            decide_hook(d, cands)
        if len(open_pos) >= max_open:
            skipped["full"] += len(cands)
            continue
        held = {p["sector"] for p in open_pos}
        pick = next((e for e in cands if e["sector"] not in held), None)
        if pick is None:
            skipped["sector_taken"] += len(cands)
            continue
        s, a = pick["s"], d + 1
        b, why = trade_path(gbp[s], a, stop=stop, last=last)
        r = net_return(gbp[s][a], gbp[s][b], COST_STOCK)
        f = net_return(vt[a], vt[b], COST_FUND)
        pr = peer_return(F, pick["sector"], s, a, b)
        t = {"sym": s, "sector": pick["sector"], "decide": P.dates[d], "entry": P.dates[a], "exit": P.dates[b],
             "entry_t": a, "exit_t": b, "why": why, "profit_z": pick["x"][0], "sales_z": pick["x"][1],
             "ret": r, "fund": f, "excess_fund": r - f,
             "excess_peer": (gbp[s][b] / gbp[s][a] - 1 - pr) if pr is not None else None}
        trades.append(t)
        open_pos.append(t)
    return trades, dict(skipped)


def sleeve_curve(P, F, trades, start_t):
    """Daily sleeve value: GBP 200 with GBP 50 fixed stakes; idle cash earns 0."""
    gbp, vt = F["prices"], F["prices"]["VT"]
    n = len(P.dates)
    val = []
    realized = 0.0
    for t in range(start_t, n):
        unreal = 0.0
        realized = sum(STAKE * tr["ret"] for tr in trades if tr["exit_t"] <= t)
        for tr in trades:
            if tr["entry_t"] <= t < tr["exit_t"]:
                px = gbp[tr["sym"]]
                p = px[t] if px[t] else px[tr["entry_t"]]
                unreal += STAKE * net_return(px[tr["entry_t"]], p, COST_STOCK)
        val.append(SLEEVE + realized + unreal)
    fund = [SLEEVE * net_return(vt[start_t], vt[t], COST_FUND) + SLEEVE for t in range(start_t, n)]
    return val, fund


def period_stats(val, fund, step=HOLD):
    rows = []
    for k in range(0, len(val) - step, step):
        rows.append([(val[k + step] / val[k] - 1) - (fund[k + step] / fund[k] - 1)])
    return block_bootstrap_mean(rows)


def summarize(name, trades, P=None, F=None):
    done = [t for t in trades if t["why"] != "open"]
    months = defaultdict(list)
    for t in done:
        months[t["entry"][:7]].append(t["excess_fund"])
    out = {"name": name, "trades": len(trades), "closed": len(done),
           "stops": sum(t["why"] == "stop" for t in trades),
           "mean_ret": sum(t["ret"] for t in done) / len(done) if done else None,
           "hit_vs_fund": sum(t["excess_fund"] > 0 for t in done) / len(done) if done else None,
           "excess_fund": block_bootstrap_mean(list(months.values())),
           "excess_peer_mean": (lambda v: sum(v) / len(v) if v else None)(
               [t["excess_peer"] for t in done if t["excess_peer"] is not None])}
    return out


def event_level(P, F, close, dvol):
    """All fresh filings, no slots: does the signal separate qualifying from other events?"""
    gbp, vt = F["prices"], F["prices"]["VT"]
    last = len(P.dates) - 1
    groups = {"qualifying": defaultdict(list), "other": defaultdict(list)}
    for e in F["events"]:
        d = e["i"]
        s = e["s"]
        if s in EXCLUDED or d + 1 + HOLD > last or not liquid(dvol[s], close[s], d) or not admitted(s, P.dates[d]):
            continue
        a, b = d + 1, d + 1 + HOLD
        if not gbp[s][a] or not gbp[s][b]:
            continue
        x = net_return(gbp[s][a], gbp[s][b], COST_STOCK) - net_return(vt[a], vt[b], COST_FUND)
        groups["qualifying" if qualifies(e) else "other"][P.dates[d][:7]].append(x)
    return {k: block_bootstrap_mean(list(v.values())) for k, v in groups.items()}


def main():
    P, F, state, close, dvol = load()
    variants = {
        "B as specified": dict(),
        "B without stop": dict(stop=None),
        "B without market gate": dict(use_state=False),
        "B with costs doubled": None,
    }
    res, all_trades = {}, {}
    for name, kw in variants.items():
        if kw is None:
            continue
        tr, sk = simulate(P, F, state, close, dvol, **kw)
        all_trades[name] = tr
        res[name] = summarize(name, tr)
        res[name]["skipped"] = sk
    # costs doubled: recompute returns of the spec trades
    import common
    spec = all_trades["B as specified"]
    dbl = []
    for t in spec:
        gbp, vt = F["prices"][t["sym"]], F["prices"]["VT"]
        r = net_return(gbp[t["entry_t"]], gbp[t["exit_t"]], 2 * COST_STOCK)
        f = net_return(vt[t["entry_t"]], vt[t["exit_t"]], 2 * COST_FUND)
        dbl.append({**t, "ret": r, "fund": f, "excess_fund": r - f})
    res["B with costs doubled"] = summarize("B with costs doubled", dbl)
    # one-session delay: decide same, enter a session later
    delayed = []
    for t in spec:
        gbp, vt = F["prices"][t["sym"]], F["prices"]["VT"]
        a = t["entry_t"] + 1
        b = min(t["exit_t"] + 1, len(P.dates) - 1)
        if gbp[a] and gbp[b]:
            r = net_return(gbp[a], gbp[b], COST_STOCK)
            f = net_return(vt[a], vt[b], COST_FUND)
            delayed.append({**t, "ret": r, "fund": f, "excess_fund": r - f})
    res["B entered one session late"] = summarize("B entered one session late", delayed)
    start_t = min(t["entry_t"] for t in spec) - 1
    val, fund = sleeve_curve(P, F, spec, start_t)
    res["sleeve"] = {"start": P.dates[start_t], "end": P.dates[-1], "sleeve_end": val[-1], "fund_end": fund[-1],
                     "sleeve_mdd": max_drawdown(val), "fund_mdd": max_drawdown(fund),
                     "periods_vs_fund": period_stats(val, fund),
                     "avg_open": sum(1 for t in range(start_t, len(P.dates))
                                     for tr in spec if tr["entry_t"] <= t < tr["exit_t"]) / (len(P.dates) - start_t)}
    res["event_level"] = event_level(P, F, close, dvol)
    # look-ahead tests: (1) truncate future rows, (2) mutate future prices
    picks_full = {t["decide"]: t["sym"] for t in spec}
    import copy, random
    rng = random.Random(3)
    cuts = rng.sample(range(400, len(P.dates) - 30), 12)
    for cut in cuts:
        F2 = copy.deepcopy(F)
        for s, px in F2["prices"].items():
            for k in range(cut + 2, len(px)):
                if px[k]:
                    px[k] *= 1 + rng.uniform(-0.3, 0.3)
        close2 = {s: v[:cut + 1] + [x * (1 + rng.uniform(-0.3, 0.3)) if x else x for x in v[cut + 1:]]
                  for s, v in close.items()}
        dvol2 = {s: v[:cut + 1] + [x * rng.uniform(0.1, 3) if x else x for x in v[cut + 1:]]
                 for s, v in dvol.items()}
        st2 = state[:cut + 1] + [rng.choice(["calm", "normal", "stressed"]) for _ in state[cut + 1:]]
        tr2, _ = simulate(P, F2, st2, close2, dvol2)
        a = {k: v for k, v in picks_full.items() if k <= P.dates[cut]}
        b = {t["decide"]: t["sym"] for t in tr2 if t["decide"] <= P.dates[cut]}
        assert a == b, ("look-ahead", P.dates[cut])
    res["lookahead_tests"] = f"passed {len(cuts)} future-mutation checks"
    json.dump({"results": res, "trades": spec}, open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "out_rule_b.json"), "w"), indent=1, default=float)
    for k, v in res.items():
        print(k, json.dumps(v, default=lambda x: round(x, 4) if isinstance(x, float) else x)[:600])


if __name__ == "__main__":
    main()
