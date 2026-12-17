"""Nightly run: prices -> call -> words -> record -> paper trial -> publish.

Usage
  python3 nightly.py --site                 # fetch closes from the Site, publish to /api/today
  python3 nightly.py --live prices.json     # use a local {symbol: rows} file, no publish
  python3 nightly.py --replay 15            # offline: replay the pack's last 15 sessions

Environment for --site: SB_SITE_ORIGIN (https://...), SB_SITE_TOKEN (owner token,
never printed or logged). Optional ANTHROPIC_API_KEY for the writer.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from data import Panel
import paper
import record
from today import build

STATE = os.path.join(HERE, "state")


# ---------- Site access (same headers and limits as scripts/daily.py) ----------
def site_call(path, body=None):
    origin, token = os.environ["SB_SITE_ORIGIN"].rstrip("/"), os.environ["SB_SITE_TOKEN"]
    if any(c in token for c in "\r\n") or not origin.startswith("https://"):
        raise SystemExit("bad SB_SITE_TOKEN or SB_SITE_ORIGIN")
    args = ["curl", "--silent", "--show-error", "--max-time", "50", "--fail", "--header", "@-", origin + path]
    if body is not None:
        args += ["--header", "Content-Type: application/json", "--data-binary", "@-body"]
    stdin = ("OAI-Sites-Authorization: Bearer " + token + "\n").encode()
    for attempt in range(2):
        if body is not None:
            # headers via stdin, body via a temporary file so the token never hits argv
            tmp = os.path.join(STATE, ".body.json")
            json.dump(body, open(tmp, "w"))
            args[-1] = "@" + tmp
        try:
            p = subprocess.run(args, input=stdin, capture_output=True)
        finally:
            if body is not None and os.path.exists(tmp):
                os.remove(tmp)
        if not p.returncode:
            return json.loads(p.stdout)
        if "503" not in p.stderr.decode() or attempt:
            raise RuntimeError(p.stderr.decode()[:120])
        time.sleep(2)


def fetch_site():
    m = site_call("/api/brief?manifest=1")
    symbols = m["symbols"]
    rows = {}
    for n in range(0, len(symbols), 6):
        batch = symbols[n:n + 6]
        try:
            got = site_call("/api/quotes?s=" + ",".join(batch))
            rows.update({s: v["rows"] for s, v in got.items()})
        except Exception as e:
            print("batch unavailable", batch[0], str(e)[:60], flush=True)
    print("fetched", len(rows), "of", len(symbols), "for", m["day"], flush=True)
    return rows, m["day"]


# ---------- one night ----------
def context(P, t, out):
    """Radar gauges and key events. Any failure here leaves the call itself untouched."""
    import radar
    import events
    import sources
    errs = []
    try:
        series = {}
        for k in ("VIXCLS", "BAA10Y", "T10Y2Y", "DEXUSUK"):
            try:
                series[k] = dict(sorted(sources.fred(k).items())[-1500:])
            except Exception as e:
                errs.append(f"fred {k}: {str(e)[:60]}")
        vt = [x for x in P.aligned("VT")[0][:t + 1] if x is not None]
        cards, shift = radar.gauges(vt, out["market"].get("breadth"), series)
        out["radar"], out["shift"] = cards, shift
    except Exception as e:
        errs.append(f"radar: {str(e)[:80]}")
    try:
        prev = {s: P.series(s)[P.dates[t - 1]][0] for s in P.universe() if P.dates[t - 1] in P.series(s)}
        ev = events.build(P.dates[t], out.get("closes_usd"), prev)
        out["ahead"], out["recent"], out["earnings_calendar"] = ev["ahead"], ev["recent"], ev["earnings_calendar"]
        errs += ev["errors"]
    except Exception as e:
        errs.append(f"events: {str(e)[:80]}")
    try:
        out["market_news"] = sources.market_news(P.dates[t])
    except Exception as e:
        errs.append(f"market news: {str(e)[:60]}")
    try:  # "why it moved": the day's top headline for big moves in your own shares
        for item in out.get("happening", []):
            f = item.get("facts", {})
            if f.get("kind") == "move" and f.get("mine"):
                n = sources.news(f["sym"], P.dates[t])
                if n:
                    item["why"] = n
    except Exception as e:
        errs.append(f"news: {str(e)[:80]}")
    try:
        import wildcard
        out["wild"] = wildcard.build(P.dates[t])
        errs += [f"wild {e}" for e in out["wild"].pop("errors", [])]
    except Exception as e:
        errs.append(f"wild: {str(e)[:80]}")
    try:
        out["profiles"] = company_sheets(P, t, out, errs)
    except Exception as e:
        errs.append(f"profiles: {str(e)[:80]}")
    out["context_errors"] = errs
    if errs:
        print("context errors:", errs, flush=True)
    return out


def company_sheets(P, t, out, errs, limit=18):
    """Fact sheets (and optional AI research) for every company the screen mentions."""
    import profiles
    import wildcard
    want = []
    for i in (out.get("wild") or {}).get("ideas", []):
        want.append((i["symbol"], i.get("price"), i))
    for i in out.get("happening", []):
        f = i.get("facts", {})
        if f.get("kind") == "move":
            want.append((f["sym"], None, None))
    for i in out.get("movers", [])[:3]:
        want.append((i["facts"]["sym"], None, None))
    for c in out.get("recent", []) + out.get("ahead", []):
        for s in c.get("symbols", [])[:2]:
            want.append((s, None, None))
    for s in [x.strip() for x in os.environ.get("WATCH", "").split(",") if x.strip()]:
        want.append((s, None, None))
    sheets = {}
    for sym, price, idea in want:
        if sym in sheets or len(sheets) >= limit:
            continue
        if price is None:
            px = P.series(sym).get(P.dates[t]) if P.series(sym) else None
            price = px[0] if px else (out.get("closes_usd") or {}).get(sym)
        try:
            p = profiles.profile(sym, price)
        except Exception as e:
            errs.append(f"profile {sym}: {str(e)[:50]}")
            continue
        if idea and idea.get("kind") == "fda" and idea.get("source"):
            try:
                txt = re.sub(r"<[^>]+>", " ", wildcard._sec_get(idea["source"]))
                p["trial"] = {"quotes": profiles.trial_quotes(txt), "source": idea["source"]}
            except Exception as e:
                errs.append(f"trial {sym}: {str(e)[:50]}")
        if idea or len(sheets) < 8:  # AI write-ups: wild cards first, then the next few companies shown
            wild_idea = bool(idea)
            idea = idea or {"headline": f"{p.get('name') or sym} is mentioned in today's app."}
            try:
                facts = {k: p.get(k) for k in ("about", "official_industry", "cap", "price", "high52", "low52", "analysts",
                                                "financials", "trial")}
                facts["headlines"] = [x["title"] for x in p.get("news", [])]
                ai = profiles.ai_research(sym, p.get("name") or sym, idea["headline"], facts)
                if ai and not wild_idea:
                    ai.pop("verdict", None)  # gamble verdicts are only for wild-card bets, not big companies
                if ai:
                    p["ai"] = ai
            except Exception as e:
                errs.append(f"ai {sym}: {str(e)[:50]}")
        sheets[sym] = p
    return sheets


def run_night(P, t, holdings, paper_path, record_path, publish=False, force_grey=False, enrich=False, watch=()):
    from today import data_check
    ok = data_check(P, t)["ok"] and not force_grey
    st = paper.load(paper_path)
    st, event = paper.step(P, t, st, data_ok=ok)
    out = build(P, t, holdings, paper_event=event, paper_summary=paper.summary(st), watch=watch)
    if force_grey and out["call"] != "grey":
        out.update(call="grey", headline="Couldn't check today.", opportunity=None,
                   summary="Today's closing prices weren't available yet, so nothing is judged today.")
    if enrich and out["call"] != "grey":
        out = context(P, t, out)
    entry = {"day": out["as_of_close"], "call": out["call"],
             "radar": {c["key"]: c["state"] for c in out.get("radar", [])}, "shift": bool(out.get("shift")), "market": {k: v for k, v in out["market"].items() if k != "spark_gbp"},
             "opportunity": out["opportunity"], "paper": out["paper_trial"],
             "plan": {k: out["plan"][k] for k in ("total_gbp", "core_weight", "status", "new_ideas_paused")} if out["plan"] else None,
             "items": [{"headline": i["headline"], "by": i["by"]} for i in out["happening"]],
             "data_ok": out["data_check"]["ok"],
             "inputs": record.inputs_hash(P, t, P.universe()[:600] + ["VT"])}
    out["record_hash"] = record.preview(record_path, entry)  # anchors the record to what was shown
    if publish:  # publish first: a failed publish leaves the record untouched for a clean rerun
        saved = site_call("/api/today", out)
        assert saved.get("as_of_close") == out["as_of_close"], "publish not confirmed"
        print("published", saved["as_of_close"], saved["call"])
    rec = record.append(record_path, entry)
    if rec is None:
        print("already recorded", entry["day"], "- record unchanged")
    json.dump(st, open(paper_path, "w"))
    json.dump(out, open(os.path.join(STATE, "today.json"), "w"), indent=1)
    return out


def main():
    global STATE
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--site", action="store_true")
    g.add_argument("--fetch", action="store_true", help="fetch closes directly from free feeds (GitHub Actions)")
    g.add_argument("--live")
    g.add_argument("--replay", type=int)
    ap.add_argument("--holdings", default=os.path.join(HERE, "holdings.json"))
    ap.add_argument("--state", default=STATE)
    ap.add_argument("--paper-start", help="override the frozen paper start (replay tests only)")
    a = ap.parse_args()
    STATE = a.state
    os.makedirs(STATE, exist_ok=True)
    holdings = json.load(open(a.holdings)) if os.path.exists(a.holdings) else None
    paper_path, record_path = os.path.join(STATE, "paper_a.json"), os.path.join(STATE, "record.jsonl")
    if a.paper_start:
        if not a.replay:
            raise SystemExit("--paper-start is for replay tests only")
        paper.FROZEN["start"] = a.paper_start
    if a.site:
        rows, day = fetch_site()
        P = Panel(live=rows, history=False)
        stale = P.dates[-1] != day
        if stale:
            print("benchmark close", P.dates[-1], "is not the expected session", day, "- publishing grey")
        out = run_night(P, len(P.dates) - 1, holdings, paper_path, record_path, publish=True, force_grey=stale)
    elif a.fetch:
        import fetch
        from data import Panel as _P
        watch = [s.strip().upper() for s in os.environ.get("WATCH", "").split(",") if s.strip() and not s.strip().endswith(".L")]
        syms = list(dict.fromkeys(["VT", "GBPUSD=X"] + sorted(json.load(open(os.path.join(HERE, "ref", "listings.json")))) + watch))
        rows, src, missing = fetch.history(syms)
        print("fetched", len(rows), "of", len(syms), "missing", missing[:20], flush=True)
        if "VT" not in rows or "GBPUSD=X" not in rows:
            raise SystemExit("benchmark or FX unavailable - nothing published, previous call stays")
        P = _P(live=rows, history=False)
        last = record.read(record_path)
        if last and last[-1]["day"] >= P.dates[-1] and not os.environ.get("SB_FORCE"):
            print("no new session since", last[-1]["day"], "- nothing to do")
            return
        prev_row = (record.read(record_path) or [None])[-1]
        out = run_night(P, len(P.dates) - 1, None, paper_path, record_path, enrich=True, watch=watch)
        import alerts
        alerts.nightly(out, prev_row, watch)
        hist = [{"day": r["day"], "call": r["call"]} for r in record.read(record_path)][-90:]
        json.dump(hist, open(os.path.join(STATE, "history.json"), "w"))
    elif a.live:
        P = Panel(live=json.load(open(a.live)), history=False)
        out = run_night(P, len(P.dates) - 1, holdings, paper_path, record_path)
    else:
        P = Panel()
        days = []
        for t in range(len(P.dates) - a.replay, len(P.dates)):
            Q = P.truncate(t)
            o = run_night(Q, t, holdings, paper_path, record_path)
            days.append(o)
            print(o["as_of_close"], o["call"].ljust(5), o["headline"], "|", " / ".join(i["headline"] for i in o["happening"]))
        json.dump(days, open(os.path.join(STATE, "replay.json"), "w"))
        out = days[-1]
    ok, bad = record.verify(record_path)
    print("record chain", "intact" if ok else f"BROKEN at row {bad}")


if __name__ == "__main__":
    main()
