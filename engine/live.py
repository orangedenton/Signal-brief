"""Intraday refresh: delayed quotes for the index, FX, the core fund and any extra
tickers in the WATCH environment variable (comma-separated, e.g. "GOOGL,ASTS").
Writes site/live.json. The day's call itself only changes at the close."""
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch  # noqa: E402

BASE = ["VT", "GBPUSD=X", "VALL.L"]


def main(out_dir):
    extra = [s.strip().upper() for s in os.environ.get("WATCH", "").split(",") if s.strip()]
    syms = list(dict.fromkeys(BASE + extra))
    q = fetch.quotes(syms)
    payload = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "quotes": q}
    os.makedirs(out_dir, exist_ok=True)
    json.dump(payload, open(os.path.join(out_dir, "live.json"), "w"))
    print("live quotes", sorted(q), "missing", sorted(set(syms) - set(q)))
    import alerts
    alerts.intraday(q, extra, os.path.join(HERE, "..", "alert_state", "sent.json"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "site"))
