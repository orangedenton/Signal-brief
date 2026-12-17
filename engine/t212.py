"""Read-only link to your Trading 212 Stocks ISA, kept private with encryption.

GitHub reads your positions and cash with a READ-ONLY API key (secrets T212_API_KEY and
T212_API_SECRET), encrypts them with SB_VAULT_KEY (AES-256-GCM) and publishes only the
encrypted file. Your phone holds the same key (from your setup link) and decrypts it.
The public site never shows your holdings in readable form.

Docs: https://docs.trading212.com/api.md (Basic auth: key as username, secret as password).
"""
import base64
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone

BASE = "https://live.trading212.com/api/v0"
CORE = {s.strip().upper() for s in os.environ.get("SB_CORE", "VALL").split(",") if s.strip()}


def _get(path):
    key, secret = os.environ["T212_API_KEY"], os.environ["T212_API_SECRET"]
    auth = base64.b64encode(f"{key}:{secret}".encode()).decode()
    req = urllib.request.Request(BASE + path, headers={"Authorization": f"Basic {auth}", "Accept": "application/json"})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < 2:
                time.sleep(6)
                continue
            raise RuntimeError(f"Trading 212 {path}: HTTP {e.code}") from None


def symbol(t212_ticker):
    """'GOOGL_US_EQ' -> 'GOOGL'; London lines end in a lowercase 'l': 'VALLl_EQ' -> 'VALL'."""
    base = (t212_ticker or "").split("_")[0]
    return base[:-1] if base.endswith("l") and base[:-1].isupper() else base


def snapshot():
    acct = _get("/equity/account/summary")
    time.sleep(1.2)
    pos = _get("/equity/positions")
    cash = acct.get("cash") or {}
    rows = []
    for p in pos:
        ins, w = p.get("instrument") or {}, p.get("walletImpact") or {}
        sym = symbol(ins.get("ticker", ""))
        rows.append({"symbol": sym, "t212": ins.get("ticker"), "name": ins.get("name") or sym, "currency": ins.get("currency"),
                     "role": "core" if sym in CORE else "idea", "units": p.get("quantity"),
                     "avg_price": p.get("averagePricePaid"), "price": p.get("currentPrice"),
                     "value": w.get("currentValue"), "cost": w.get("totalCost"), "pnl": w.get("unrealizedProfitLoss"),
                     "fx_pnl": w.get("fxImpact"), "since": (p.get("createdAt") or "")[:10]})
    rows.sort(key=lambda r: -(r["value"] or 0))
    inv = acct.get("investments") or {}
    return {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "currency": acct.get("currency"),
            "total": acct.get("totalValue"), "cash": cash.get("availableToTrade"),
            "invested": inv.get("currentValue"), "cost": inv.get("totalCost"),
            "unrealized": inv.get("unrealizedProfitLoss"), "realized": inv.get("realizedProfitLoss"), "positions": rows}


# ---------- encryption (the phone decrypts with WebCrypto AES-GCM) ----------
def _key():
    k = os.environ.get("SB_VAULT_KEY", "").strip()
    raw = base64.urlsafe_b64decode(k + "=" * (-len(k) % 4))
    assert len(raw) == 32, "SB_VAULT_KEY must be 32 random bytes, base64url"
    return raw


def seal(obj):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    ct = AESGCM(_key()).encrypt(iv, json.dumps(obj, separators=(",", ":")).encode(), None)
    b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip("=")  # noqa: E731
    return {"v": 1, "iv": b(iv), "ct": b(ct)}


def unseal(box):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    d = lambda x: base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))  # noqa: E731
    return json.loads(AESGCM(_key()).decrypt(d(box["iv"]), d(box["ct"]), None))


def run(site_dir, state_dir, daily=False):
    """Fetch, encrypt and publish. With daily=True also add today's value to the encrypted history."""
    if not (os.environ.get("T212_API_KEY") and os.environ.get("T212_API_SECRET") and os.environ.get("SB_VAULT_KEY")):
        print("Trading 212 link not set up; skipping")
        return False
    snap = snapshot()
    hist_path = os.path.join(state_dir, "portfolio_history.enc.json")
    history = []
    if os.path.exists(hist_path):
        try:
            history = unseal(json.load(open(hist_path)))
        except Exception:
            history = []
    if daily:
        day = snap["updated"][:10]
        history = [h for h in history if h["day"] != day] + [{"day": day, "total": snap["total"], "cost": snap["cost"],
                                                               "cash": snap["cash"], "core": round(sum(
            (p["value"] or 0) for p in snap["positions"] if p["role"] == "core"), 2)}]
        json.dump(seal(history), open(hist_path, "w"))
    os.makedirs(site_dir, exist_ok=True)
    json.dump(seal({**snap, "history": history[-400:]}), open(os.path.join(site_dir, "vault.json"), "w"))
    print("Trading 212 portfolio updated:", len(snap["positions"]), "positions (encrypted)")
    return True


if __name__ == "__main__":
    import sys
    run(sys.argv[1] if len(sys.argv) > 1 else "site", os.path.join(os.path.dirname(os.path.abspath(__file__)), "state"),
        daily="--daily" in sys.argv)
