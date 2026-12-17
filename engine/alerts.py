"""Alerts on change only, sent to the ntfy app (https://ntfy.sh).
The private channel name is the NTFY_TOPIC secret; with no secret, nothing is sent.
Every alert follows the app's shape: title = the insight; body = why + what it means for you."""
import json
import os
import urllib.request
from datetime import date, timedelta

APP = "https://orangedenton.github.io/Signal-brief/"


def send(title, body, priority="default", tags="chart_with_upwards_trend"):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("alert (not sent, no NTFY_TOPIC):", title)
        return False
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode("utf-8"), method="POST",
                                 headers={"Title": title.encode("utf-8").decode("latin-1", "ignore"),
                                          "Priority": priority, "Tags": tags, "Click": APP})
    try:
        with urllib.request.urlopen(req, timeout=15):
            print("alert sent:", title)
            return True
    except Exception as e:
        print("alert failed:", str(e)[:80])
        return False


def next_business_day(day):
    d = date.fromisoformat(day) + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


FOR_YOU = {"green": "Nothing to do today.", "rust": "Keep your plan. No need to sell.",
           "gold": "Quarterly paper-trial picks are in. Paper only.", "grey": "The app shows the previous call."}


def nightly(out, prev, watch):
    """prev: the previous record row (or None). watch: tickers you own (from the WATCH setting)."""
    sent = 0
    call, prev_call = out["call"], (prev or {}).get("call")
    if prev_call and call != prev_call:
        sent += send(f"Today's call: {out['headline']}", f"{out['summary']}\nFor you: {FOR_YOU[call]}",
                     priority="high" if call in ("rust", "gold") else "default",
                     tags={"green": "white_check_mark", "rust": "shield", "gold": "sparkles", "grey": "grey_question"}[call])
    if out.get("shift") and not (prev or {}).get("shift"):
        s = out["shift"]
        sent += send(s["headline"], f"{s['detail']}\nFor you: {s['for_you']}", priority="high", tags="warning")
    tomorrow = next_business_day(out["as_of_close"])
    for sym, d in out.get("earnings_calendar", []):
        if sym in watch and d == tomorrow:
            sent += send(f"{sym} reports results tomorrow", "Results days often bring bigger moves than usual.\n"
                         "For you: You own this. No action needed; just expect a bigger swing.", tags="calendar")
    return sent


def intraday(quotes, watch, state_path):
    """Big intraday fall (5%+) in something you own: once per share per day."""
    today = date.today().isoformat()
    try:
        state = json.load(open(state_path))
    except Exception:
        state = {}
    if state.get("day") != today:
        state = {"day": today, "sent": []}
    for s in watch:
        q = quotes.get(s)
        if not q or not q.get("prev_close") or s in state["sent"]:
            continue
        ch = q["price"] / q["prev_close"] - 1
        if ch <= -0.05:
            if send(f"{s} is down {abs(ch) * 100:.1f}% today", "A bigger fall than usual for one day.\n"
                    "For you: You own this. Check the news in the app before deciding anything.", tags="small_red_triangle_down"):
                state["sent"].append(s)
    json.dump(state, open(state_path, "w"))
