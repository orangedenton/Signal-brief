"""Offline data layer for the Signal Brief engine.

Loads the v27 review pack: joins the historical (2021-12 to 2024-12) and live
(2024-12 to 2026-12) price files per symbol, aligns everything to VT's trading
calendar, and converts USD to GBP with carried-forward FX (max 4 calendar days).

Field 4 ("analysis price") is used for returns. In this pack it equals the raw
close for the symbols checked, so returns are PRICE-ONLY (dividends excluded)
for both stocks and the fund comparator.
"""
import json
import os
from datetime import date

PACK = os.environ.get("SB_PACK", "/home/claude/sb/pack/Signal-Brief-v27")
HERE = os.path.dirname(os.path.abspath(__file__))
JOIN_TOL = 0.01  # older segment rescaled if overlap closes differ by more than 1%


def _load(path):
    with open(path) as f:
        return json.load(f)


class Panel:
    def __init__(self, pack=PACK, live=None, history=True):
        """live: optional {symbol: rows} from the site (/api/quotes). Without it,
        the pack's live.json is used. history=False skips the pack's older files."""
        self.pack = pack
        self.history = history
        self.live = live if live is not None else _load(f"{pack}/inputs/live.json")
        self.listings = _load(f"{HERE}/ref/listings.json")
        self.join_log = {}
        vt = self.series("VT")
        self.dates = sorted(vt)
        self.index = {d: k for k, d in enumerate(self.dates)}
        self._fx = self._fx_on_dates()

    # ---------- raw series ----------
    def series(self, sym):
        if not hasattr(self, "_cache"):
            self._cache = {}
        if sym not in self._cache:
            self._cache[sym] = self._series(sym)
        return self._cache[sym]

    def _series(self, sym):
        """Return {date: (close, volume, adj)} joined across files, or {} if missing."""
        hist_path = f"{self.pack}/inputs/historical/{sym}.json"
        old = {r[0]: r for r in _load(hist_path)} if self.history and os.path.exists(hist_path) else {}
        new = {r[0]: r for r in self.live.get(sym, [])}
        if old and new:
            overlap = sorted(set(old) & set(new))
            if overlap:
                d0 = overlap[0]
                ratio = new[d0][3] / old[d0][3] if old[d0][3] else 1.0
                if abs(ratio - 1) > JOIN_TOL:
                    self.join_log[sym] = ("rescaled", d0, ratio)
                    old = {d: [r[0], r[1] * ratio, r[2] / ratio if r[2] else r[2], r[3] * ratio] for d, r in old.items()}
            else:
                self.join_log[sym] = ("gap", max(old), min(new))
        merged = {**old, **new}
        out = {}
        for d, r in merged.items():
            close, vol, adj = r[1], r[2], r[3]
            if close and adj and close > 0 and adj > 0:
                out[d] = (float(close), float(vol or 0), float(adj))
        return out

    def _fx_on_dates(self):
        fx = self.series("GBPUSD=X")
        keys = sorted(fx)
        out, j, last = {}, 0, None
        for d in self.dates:
            while j < len(keys) and keys[j] <= d:
                last = keys[j]
                j += 1
            if last is not None and (date.fromisoformat(d) - date.fromisoformat(last)).days <= 4:
                out[d] = fx[last][2]
        return out

    # ---------- aligned arrays ----------
    def truncate(self, t):
        """A copy of the panel that ends at session t (for replays and tests)."""
        import copy
        q = copy.copy(self)
        q.dates = self.dates[:t + 1]
        q.index = {d: k for k, d in enumerate(q.dates)}
        return q

    def aligned(self, sym, gbp=False):
        """Lists over self.dates: adj price (None if missing) and volume."""
        s = self.series(sym)
        px, vol = [], []
        for d in self.dates:
            r = s.get(d)
            if r is None:
                px.append(None)
                vol.append(None)
                continue
            p = r[2]
            if gbp:
                f = self._fx.get(d)
                p = p / f if f else None
            px.append(p)
            vol.append(r[1])
        return px, vol

    def dollar_volume(self, sym):
        s = self.series(sym)
        return [(s[d][0] * s[d][1]) if d in s else None for d in self.dates]

    def sector(self, sym):
        v = self.listings.get(sym)
        return v[1] if v else None

    def universe(self):
        return sorted(self.listings)
