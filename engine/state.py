"""Market state: calm / normal / stressed, exactly as in the engine spec.

Every value at session t uses data up to and including t only.
"""
import math

FALL_STRESS = 0.07      # fall from 63-session high
R5_STRESS = -0.05       # 5-session return
SWING_STRESS = 0.90     # swing percentile vs trailing 3 years
SWING_CALM = 0.50
BREADTH_CALM = 0.50
EXIT_STREAK = 2         # sessions outside the stressed rule needed to leave rust
SWING_WINDOW = 756      # 3 years
SWING_MIN = 250         # need at least 1 year of swing history to rank


def _pct_rank(hist, x):
    if not hist:
        return None
    return sum(1 for h in hist if h <= x) / len(hist)


def measures(px, breadth):
    """px: index prices (no gaps expected); breadth: share above 50-day avg or None.
    Returns a list of per-session dicts of raw measures."""
    n = len(px)
    out = []
    swings = []
    falls = []
    for t in range(n):
        m = {"t": t}
        if t >= 62:
            m["fall"] = 1 - px[t] / max(px[t - 62:t + 1])
        if t >= 5:
            m["r5"] = px[t] / px[t - 5] - 1
        if t >= 20:
            rets = [px[k] / px[k - 1] - 1 for k in range(t - 19, t + 1)]
            m["swing"] = math.sqrt(sum(r * r for r in rets) / 20)
            hist = swings[-SWING_WINDOW:]
            m["swing_pct"] = _pct_rank(hist, m["swing"]) if len(hist) >= SWING_MIN else None
            swings.append(m["swing"])
        if t >= 199:
            m["trend_up"] = px[t] > sum(px[t - 199:t + 1]) / 200
        m["breadth"] = breadth[t] if breadth else None
        if "fall" in m:
            m["severity"] = _pct_rank(falls, m["fall"]) if len(falls) >= SWING_MIN else None
            falls.append(m["fall"])
        out.append(m)
    return out


SWING_NEEDS_FALL = 0.04  # big swings alone only count as stress with a real fall
# (added after the first backfill: swings at the 90th percentile with a 2-3% fall
#  turned the card rust in June 2026, which would read as a false alarm)


def raw_stressed(m):
    return (m.get("fall", 0) >= FALL_STRESS
            or m.get("r5", 0) <= R5_STRESS
            or (m.get("swing_pct") is not None and m["swing_pct"] >= SWING_STRESS
                and m.get("fall", 0) >= SWING_NEEDS_FALL))


def classify(ms):
    """Apply hysteresis and calm rule. Returns list of 'stressed'|'calm'|'normal'|None."""
    states, in_stress, clean = [], False, 0
    for m in ms:
        if "fall" not in m or "swing" not in m:
            states.append(None)
            continue
        if raw_stressed(m):
            in_stress, clean = True, 0
        elif in_stress:
            clean += 1
            if clean >= EXIT_STREAK:
                in_stress = False
        if in_stress:
            states.append("stressed")
        elif (m.get("trend_up") and m.get("swing_pct") is not None and m["swing_pct"] < SWING_CALM
              and m.get("breadth") is not None and m["breadth"] > BREADTH_CALM):
            states.append("calm")
        else:
            states.append("normal")
    return states


def breadth_series(panel, symbols, window=50):
    """Share of symbols whose price is above their own 50-session average, per session."""
    cols = []
    for s in symbols:
        px, _ = panel.aligned(s)
        cols.append(px)
    n = len(panel.dates)
    out = []
    for t in range(n):
        up = tot = 0
        if t >= window - 1:
            for px in cols:
                w = px[t - window + 1:t + 1]
                if any(v is None for v in w):
                    continue
                tot += 1
                up += px[t] > sum(w) / window
        out.append(up / tot if tot >= 100 else None)
    return out
