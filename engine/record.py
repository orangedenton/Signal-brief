"""Append-only daily record with a hash chain.

Each line is one JSON object. 'hash' = sha256 of the previous line's hash plus
this entry's canonical JSON (without 'hash'). Rows are never edited; a
correction is a new row with "corrects": <day>.
"""
import hashlib
import json
import os


def _digest(prev, entry):
    body = json.dumps(entry, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev + body).encode()).hexdigest()


def read(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def append(path, entry, force=False):
    rows = read(path)
    if not force and any(r["day"] == entry["day"] and "corrects" not in r for r in rows):
        return None  # already recorded; a rerun never rewrites history
    if force and any(r["day"] == entry["day"] for r in rows):
        entry = {**entry, "corrects": entry["day"]}
    prev = rows[-1]["hash"] if rows else "genesis"
    entry = {**entry, "prev": prev}
    entry["hash"] = _digest(prev, {k: v for k, v in entry.items() if k != "hash"})
    with open(path, "a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def preview(path, entry):
    """The hash this entry would get (or already has) without writing anything."""
    rows = read(path)
    for x in rows:
        if x["day"] == entry["day"] and "corrects" not in x:
            return x["hash"]
    prev = rows[-1]["hash"] if rows else "genesis"
    e = {**entry, "prev": prev}
    return _digest(prev, e)


def verify(path):
    prev = "genesis"
    for k, r in enumerate(read(path)):
        if r["prev"] != prev or _digest(prev, {a: b for a, b in r.items() if a != "hash"}) != r["hash"]:
            return False, k
        prev = r["hash"]
    return True, None


def inputs_hash(panel, t, symbols):
    """Fingerprint of the closes the call was based on."""
    h = hashlib.sha256()
    for s in sorted(symbols):
        px, _ = panel.aligned(s)
        h.update(f"{s}:{px[t]};".encode())
    return h.hexdigest()[:16]
