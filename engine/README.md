# Signal Brief engine (offline build, 17 Dec 2026)

Runs on the v27 review pack. Set SB_PACK to the extracted pack folder
(default /home/claude/sb/pack/Signal-Brief-v27).

    python3 test_engine.py   # regression tests
    python3 run_state.py     # market state backfill -> out_state.json
    python3 rule_a.py        # medium momentum rebuild -> out_rule_a.json
    python3 rule_b.py        # earnings surprise rebuild -> out_rule_b.json
    python3 today.py         # nightly call -> today.json

Files: data.py (prices, FX, joins), state.py (calm/normal/stressed),
common.py (costs, liquidity, admission dates, bootstrap), rule_a.py,
rule_b.py, today.py.

Known limits: price-only returns (no dividends); index leavers missing from
the data (survivor bias); admission dates for 81 names only; sentence writer
is a template until the language-model writer and checker are wired in.
Note: common.py reads admissions.json from the pack path; adjust if moved.
