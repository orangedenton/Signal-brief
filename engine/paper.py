"""Rule A paper trial: quarterly medium momentum, frozen 17 Dec 2026.

Decision at the close of the first session of each quarter (from 2027-01-01),
fill at the next session's close. Score = GBP P[t-21]/P[t-252] - 1. Top 10,
at most 2 per sector, keep holdings still in the top 20, equal weight of a
GBP 200 paper sleeve, 0.35% per side. No trend gate. Compared with the same
GBP 200 in the core fund (VT in GBP as the price proxy for VALL), 0.1% per side.
Paper only: no real orders are ever placed.
"""
import json
import os

from common import COST_STOCK, COST_FUND, EXCLUDED, EXCLUDED_SECTORS, liquid, admitted

FROZEN = {"rule": "A", "version": 1, "frozen": "2026-12-17", "top": 10, "buffer": 20, "per_sector": 2,
          "lookback": 252, "skip": 21, "sleeve_gbp": 200.0, "cost_stock": COST_STOCK, "cost_fund": COST_FUND,
          "start": "2027-01-01"}


def _px(P, s, t):
    px, _ = P.aligned(s, gbp=True)
    while t >= 0 and px[t] is None:
        t -= 1
    return px[t] if t >= 0 else None


def quarter(day):
    return f"{day[:4]}Q{(int(day[5:7]) - 1) // 3 + 1}"


def is_decision_day(P, t, st=None):
    """First good session of a quarter with no decision yet (a missed night catches up)."""
    d = P.dates[t]
    if d < FROZEN["start"]:
        return False
    done = {quarter(x["day"]) for x in (st or {}).get("decisions", [])}
    return quarter(d) not in done


def rank(P, t):
    rows = []
    for s in P.universe():
        sec = P.sector(s)
        if s in EXCLUDED or sec in EXCLUDED_SECTORS or not admitted(s, P.dates[t]):
            continue
        px, _ = P.aligned(s, gbp=True)
        close, _ = P.aligned(s)
        if t < FROZEN["lookback"] or None in (px[t], px[t - FROZEN["skip"]], px[t - FROZEN["lookback"]]):
            continue
        if not liquid(P.dollar_volume(s), close, t):
            continue
        rows.append((px[t - FROZEN["skip"]] / px[t - FROZEN["lookback"]] - 1, s))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return [s for _, s in rows]


def choose(P, ranked, held):
    keep = [s for s in held if s in ranked[:FROZEN["buffer"]]]
    count = {}
    for s in keep:
        count[P.sector(s)] = count.get(P.sector(s), 0) + 1
    out = list(keep)
    for s in ranked:
        if len(out) >= FROZEN["top"]:
            break
        if s in out or count.get(P.sector(s), 0) >= FROZEN["per_sector"]:
            continue
        out.append(s)
        count[P.sector(s)] = count.get(P.sector(s), 0) + 1
    return out


def load(path):
    if os.path.exists(path):
        return json.load(open(path))
    return {"frozen": FROZEN, "cash": FROZEN["sleeve_gbp"], "units": {}, "pending": None,
            "fund_units": None, "history": [], "decisions": []}


def step(P, t, st, data_ok=True):
    """Advance the paper trial to session t. Idempotent per day: a rerun returns the
    same event. No decision is made on a bad-data day; it waits for the next good one."""
    assert st["frozen"] == FROZEN, "paper rules changed after freezing"
    day = P.dates[t]
    if st["history"] and st["history"][-1]["day"] >= day:
        return st, st.get("events", {}).get(day)
    event = None
    # 1. fill yesterday's decision at today's close
    if st["pending"] and st["pending"]["fill_after"] < day:
        target = [s for s in st["pending"]["names"] if _px(P, s, t) is not None]
        total = st["cash"] + sum(u * _px(P, s, t) for s, u in st["units"].items())
        want = total / len(target) if target else 0.0
        traded, new = 0.0, {}
        for s in set(st["units"]) | set(target):
            p = _px(P, s, t)
            cur = st["units"].get(s, 0.0) * p
            tgt = want if s in target else 0.0
            traded += abs(tgt - cur)
            if s in target:
                new[s] = tgt / p
        st["cash"] = total - want * len(target) - traded * COST_STOCK
        st["units"] = new
        if st["fund_units"] is None:
            st["fund_units"] = FROZEN["sleeve_gbp"] * (1 - COST_FUND) / _px(P, "VT", t)
            st["started"] = day
        event = {"kind": "fill", "day": day, "names": target}
        st["pending"] = None
    # 2. quarterly decision at today's close
    if data_ok and is_decision_day(P, t, st):
        names = choose(P, rank(P, t), list(st["units"]))
        st["pending"] = {"decided": day, "fill_after": day, "names": names}
        st["decisions"].append({"day": day, "names": names})
        event = {"kind": "decision", "day": day, "names": names}
    if event:
        st.setdefault("events", {})[day] = event
    # 3. mark to market
    if st["fund_units"] is not None:
        value = st["cash"] + sum(u * _px(P, s, t) for s, u in st["units"].items())
        fund = st["fund_units"] * _px(P, "VT", t)
        st["history"].append({"day": day, "value": round(value, 4), "fund": round(fund, 4)})
    else:
        st["history"].append({"day": day, "value": None, "fund": None})
    return st, event


def summary(st):
    marks = [h for h in st["history"] if h["value"] is not None]
    if not marks:
        return {"status": "waiting", "starts": FROZEN["start"], "quarters": 0}
    v, f = marks[-1]["value"], marks[-1]["fund"]
    return {"status": "running", "since": st.get("started"), "value": round(v, 2), "fund": round(f, 2),
            "vs_fund_gbp": round(v - f, 2), "quarters": len(st["decisions"]),
            "unlock_needs_quarters": 12, "holdings": sorted(st["units"])}
