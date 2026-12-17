# Signal Brief

A five-minute daily market brief for one UK investor: one call per day (go about your
day, worth a look, hold steady, or couldn't check), what happened, and how your own plan
compares with its target.

- `engine/`: the call. Runs on GitHub Actions after the US close (`nightly.yml`) using free
  price feeds. Every call is appended to a hash-chained record in `engine/state/`.
- `live.yml`: delayed prices every 15 minutes while London or New York is open.
- `web/`: the phone app (one page). Holdings are stored on the phone only.

Information, not personal advice. Past results do not predict future returns.
