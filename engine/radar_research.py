"""Builds ref/baserates.json: what happened to shares after each Radar warning.
Runs on GitHub (needs FRED and the Ken French data library). Monthly is plenty."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import radar  # noqa: E402
import sources  # noqa: E402

if __name__ == "__main__":
    market = sources.french_daily()
    series = {k: sources.fred(k) for k in ("VIXCLS", "BAA10Y", "T10Y2Y")}
    res = radar.build_baserates(market, series)
    json.dump(res, open(radar.BASE_PATH, "w"), indent=1)
    for k, v in res.items():
        if isinstance(v, dict) and "h63" in v:
            print(k, "since", v.get("since"), "n", v.get("n"), "3m up", v["h63"]["up"], "/", v["h63"]["n"],
                  "median", v["h63"]["median"], "| 12m up", v["h252"]["up"], "/", v["h252"]["n"], "median", v["h252"]["median"])
    print("shift dates", res["shift"].get("dates"))
