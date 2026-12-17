"""Shared pieces: cost model, liquidity gate, statistics."""
import random
import statistics as st

COST_STOCK = 0.002 + 0.0015   # spread/slippage + FX conversion, per side
COST_FUND = 0.001             # UK-listed global fund, per side (assumption)
EXCLUDED = {"IQV"}
EXCLUDED_SECTORS = {"Healthcare"}
MIN_DOLLAR_VOL = 20e6
MIN_PRICE = 5.0

import json as _json
import os as _os
_ADM = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "ref", "admissions.json")))


def admitted(sym, day):
    """Point-in-time fix (partial): a name added to the index later is not
    eligible before its admission date. Names removed from the index are still
    missing from the data, so some survivor bias remains."""
    a = _ADM.get(sym)
    return a is None or a <= day


def net_return(p_in, p_out, cost):
    return (p_out * (1 - cost)) / (p_in * (1 + cost)) - 1


def liquid(dvol, close, t, window=20):
    w = dvol[max(0, t - window + 1):t + 1]
    if len(w) < window or any(v is None for v in w) or close[t] is None:
        return False
    return sum(w) / window >= MIN_DOLLAR_VOL and close[t] >= MIN_PRICE


def block_bootstrap_mean(groups, n=10000, seed=7):
    """groups: list of lists (e.g. trade excess returns per calendar month).
    Resamples whole groups with replacement; returns mean and 2.5/97.5% bounds
    of the pooled mean."""
    rng = random.Random(seed)
    groups = [g for g in groups if g]
    pooled = [x for g in groups for x in g]
    if not pooled:
        return None
    means = []
    k = len(groups)
    for _ in range(n):
        s = c = 0.0
        for _ in range(k):
            g = groups[rng.randrange(k)]
            s += sum(g)
            c += len(g)
        means.append(s / c)
    means.sort()
    return {"mean": st.mean(pooled), "lo": means[int(0.025 * n)], "hi": means[int(0.975 * n) - 1],
            "n": len(pooled), "groups": k}


def max_drawdown(values):
    peak, mdd = values[0], 0.0
    for v in values:
        peak = max(peak, v)
        mdd = max(mdd, 1 - v / peak)
    return mdd
