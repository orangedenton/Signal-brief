"""Nightly run: builds today.json from the data panel.

Offline version: runs on the review pack's snapshot (last close 16 Dec 2026).
The sentence writer here is a fixed template; the language-model writer slots
in at write_items() and must pass check_text() before anything is shown.
"""
import json
import math
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from data import Panel, PACK
from state import measures, classify, breadth_series
from common import EXCLUDED, EXCLUDED_SECTORS, admitted
import os
HERE = os.path.dirname(os.path.abspath(__file__))

MIN_COVERAGE = 0.95
MAX_JUMP = 0.40
BIG_MOVE_SIGMA = 3.0
OWN_MOVE_SIGMA = 1.5
WATCH_NAMES = {"ASTS": ["AST SpaceMobile"], "GOOGL": ["Alphabet"]}   # your holdings show up on smaller moves, but not on ordinary days


def data_check(P, t):
    syms = P.universe()
    fresh = jumps = 0
    jump_list = []
    for s in syms:
        px, _ = P.aligned(s)
        if px[t] is not None:
            fresh += 1
            if px[t - 1] and abs(px[t] / px[t - 1] - 1) > MAX_JUMP:
                jumps += 1
                jump_list.append(s)
    vt, _ = P.aligned("VT")
    fx_ok = P.dates[t] in P._fx
    cov = fresh / len(syms)
    ok = cov >= MIN_COVERAGE and vt[t] is not None and fx_ok and jumps == 0
    return {"ok": ok, "coverage": round(cov, 4), "index_present": vt[t] is not None, "fx_present": fx_ok,
            "unexplained_jumps": jump_list}


def big_moves(P, t, mine=()):
    out = []
    for s in list(dict.fromkeys(P.universe() + sorted(mine))):
        if s in EXCLUDED or not P.series(s):
            continue
        px, _ = P.aligned(s)
        w = px[t - 60:t + 1]
        if any(v is None for v in w):
            continue
        rets = [w[k] / w[k - 1] - 1 for k in range(1, len(w))]
        hist = rets[:-1]
        sd = math.sqrt(sum(r * r for r in hist) / len(hist))
        if sd and (abs(rets[-1]) >= BIG_MOVE_SIGMA * sd or (s in mine and abs(rets[-1]) >= OWN_MOVE_SIGMA * sd)):
            out.append({"kind": "move", "sym": s, "name": (P.listings.get(s) or WATCH_NAMES.get(s) or [s])[0],
                        "ret": rets[-1], "sigma": abs(rets[-1]) / sd,
                        "mine": s in mine})
    return out


def results_today(P, t):
    day = P.dates[t]
    out = []
    import glob, os
    if not os.path.isdir(f"{PACK}/inputs/results"):
        return []
    cik = json.load(open(f"{os.path.dirname(os.path.abspath(__file__))}/ref/cik.json"))
    for p in glob.glob(f"{PACK}/inputs/results/*.json"):
        s = os.path.basename(p)[:-5]
        if s in EXCLUDED or s not in P.listings:
            continue
        for r in json.load(open(p)):
            if r[0] == day and "2.02" in r[2]:
                out.append({"kind": "results", "sym": s, "name": P.listings[s][0], "accepted": r[1],
                            "url": (f"https://www.sec.gov/Archives/edgar/data/{int(cik[s]) if not isinstance(cik[s], list) else int(cik[s][0])}/{r[3].replace('-', '')}/"
                                if s in cik else None)})
    return out


def pick_items(moves, results, plan_syms=(), watch_syms=()):
    def rel(s):
        return 3 if s in plan_syms else 2 if s in watch_syms else 1
    scored = []
    for m in moves:
        scored.append((rel(m["sym"]) * min(m["sigma"], 5), m))
    for r in results:
        scored.append((rel(r["sym"]) * 2, r))
    # your own holdings first (largest move first), then everything else by score
    scored.sort(key=lambda x: (-(x[1]["sym"] in plan_syms), -x[0]))
    out, seen = [], set()
    for _, it in scored:
        if it["sym"] in seen:
            continue
        seen.add(it["sym"])
        out.append(it)
        if len(out) == 3:
            break
    return out


def pct(x):
    return f"{abs(x) * 100:.1f}%"


def write_items(items):
    from writer import write, short_name
    out = []
    for it in items:
        facts = {**it, "name": short_name(it["name"])}
        out.append({**write(facts), "facts": facts})
    return out


def check_text(item):
    from writer import check
    return check({**item, "action": item.get("action", "No action")}, item["facts"])


def value_holdings(H, P, t):
    """Today's GBP values: live price x units where the price is tracked; the core
    fund moves with VT (GBP) from the screenshot date; anything else keeps its last
    entered value and is flagged."""
    day = P.dates[t]
    vt, _ = P.aligned("VT", gbp=True)
    base = P.index.get(H["as_of"])
    out = []
    for p in H["positions"]:
        q = dict(p)
        px, _ = P.aligned(p["symbol"], gbp=True) if p["symbol"] in P.listings else ([None], None)
        if p["symbol"] in P.listings and px[t] is not None:
            q["value_gbp"], q["priced"] = p["units"] * px[t], "live"
        elif p["role"] == "core" and base is not None and base <= t:
            q["value_gbp"], q["priced"] = p["value_gbp"] * vt[t] / vt[base], "estimated from global index"
        else:
            q["priced"] = f"as entered {H['as_of']}"
        out.append(q)
    return {**H, "positions": out}


def plan_check(h, P):
    """Core vs target, sleeve vs cap, and the one plain action that follows."""
    total = sum(p["value_gbp"] for p in h["positions"])
    core = sum(p["value_gbp"] for p in h["positions"] if p["role"] == "core")
    ideas = sorted((p for p in h["positions"] if p["role"] == "idea"), key=lambda p: -p["value_gbp"])
    cw, sw = core / total, 1 - core / total
    off = h["core_target"] - cw
    need = max(0.0, (h["core_target"] * total - core) / (1 - h["core_target"]))  # top-up so core hits target
    status = "on track" if abs(off) <= h["drift_band"] else ("core below target" if off > 0 else "core above target")
    action = ("Nothing due." if status == "on track" else
              f"Put your next top-ups into {h['core_symbol']}." if off > 0 else "Put your next top-ups into ideas or cash.")
    return {"total_gbp": round(total, 2), "core_gbp": round(core, 2), "core_weight": round(cw, 4),
            "core_target": h["core_target"], "sleeve_weight": round(sw, 4), "sleeve_cap": h["sleeve_cap"],
            "status": status, "action": action, "topup_to_reach_target_gbp": round(need, 2),
            "new_ideas_paused": sw > h["sleeve_cap"],
            "largest_idea": {"symbol": ideas[0]["symbol"], "weight": round(ideas[0]["value_gbp"] / total, 4)} if ideas else None,
            "positions": [{"symbol": p["symbol"], "name": p["name"], "value_gbp": round(p["value_gbp"], 2),
                           "priced": p.get("priced", "as entered")} for p in h["positions"]],
            "untracked": [p["symbol"] for p in h["positions"] if p["symbol"] not in P.listings and p["role"] != "core"],
            "as_of": h["as_of"]}


SUMMARY = {
    "green": "Markets are behaving normally and nothing needs a decision from you.",
    "grey": "Some prices were missing or late, so nothing is judged today.",
    "gold": "This quarter's experiment picks are in. They're tracked on paper only.",
}


def build(P=None, t=None, H=None, paper_event=None, paper_summary=None, watch=()):
    from writer import pct as wpct
    P = P or Panel()
    t = len(P.dates) - 1 if t is None else t
    hp = os.path.join(HERE, "holdings.json")
    if H is None and os.path.exists(hp):
        H = json.load(open(hp))
    # Holdings are optional: the public site computes the plan on the phone instead.
    H = value_holdings(H, P, t) if H else None
    mine = ({p["symbol"] for p in H["positions"]} if H else set()) | set(watch)
    vt, _ = P.aligned("VT")
    br = breadth_series(P, P.universe())
    ms = measures(vt[:t + 1], br[:t + 1])
    st = classify(ms)[-1]
    m = ms[-1]
    check = data_check(P, t)
    plan = plan_check(H, P) if H else None
    opportunity = None
    if not check["ok"]:
        call = "grey"
    elif st == "stressed":
        call = "rust"
    elif paper_event and paper_event["kind"] == "decision":
        call = "gold"
        opportunity = {"rule": "A", "kind": "quarterly momentum paper trial", "paper_only": True,
                       "names": paper_event["names"], "decided": paper_event["day"],
                       "sleeve_over_cap": bool(plan and plan["new_ideas_paused"])}
    else:
        call = "green"
    moves = big_moves(P, t, mine)
    # Today shows only what concerns you: your own shares. Big moves elsewhere go to the
    # Market tab as "biggest movers among large companies", where they read as context.
    items = write_items(sorted([x for x in moves if x.get("mine")], key=lambda x: -x["sigma"])[:3])
    movers = write_items(sorted([x for x in moves if not x.get("mine")], key=lambda x: -abs(x["ret"]))[:5])
    summary = SUMMARY.get(call) or f"Global shares are {wpct(m['fall'])} below their recent high. Falls like this are part of investing."
    return {
        "as_of_close": P.dates[t],
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "call": call,
        "headline": {"green": "Go about your day.", "rust": "Hold steady.", "gold": "Worth a look.",
                     "grey": "Couldn't check today."}[call],
        "summary": summary,
        "market": {"state": st if call != "grey" else None, "fall_from_high": round(m["fall"], 4), "return_5d": round(m["r5"], 4),
                   "swing_percentile": round(m["swing_pct"], 3) if m.get("swing_pct") is not None else None,
                   "above_200d": m.get("trend_up"), "breadth": round(m["breadth"], 3) if m.get("breadth") else None,
                   "severity_percentile": round(m["severity"], 3) if m.get("severity") is not None else None,
                   "spark_gbp": [round(x, 4) for x in P.aligned("VT", gbp=True)[0][max(0, t - 62):t + 1] if x is not None]},
        "closes_usd": {s: round(P.series(s)[P.dates[t]][0], 4) for s in P.universe() + ["VT"] if P.dates[t] in P.series(s)},
        "gbpusd": P._fx.get(P.dates[t]),
        "opportunity": opportunity,
        "paper_trial": paper_summary,
        "happening": items,
        "movers": movers,
        "plan": plan,
        "data_check": check,
    }


if __name__ == "__main__":
    out = build()
    json.dump(out, open(os.path.join(HERE, "today.json"), "w"), indent=1)
    print(json.dumps(out, indent=1)[:2500])
