"""Plain-English writer with a strict checker.

The language model only rewords facts the engine already decided. Every
sentence must pass check(); otherwise the fixed template is used. Without an
ANTHROPIC_API_KEY the template is always used.
"""
import json
import os
import re
import urllib.request

MODEL = os.environ.get("SB_WRITER_MODEL", "claude-haiku-5-5")
ACTIONS = {"No action", "Be aware", "See today's call"}
BANNED = re.compile(r"(buy|sell|purchas|dump|accumulat|load|exit|trim|add|consider|should|must|will|won't|'ll|"
                    r"guarantee|target|forecast|predict|recommend|surge|soar|plunge|crash|skyrocket|moon|"
                    r"opportunit|bargain|cheap|now)", re.I)
NUM = re.compile(r"[-+−]?\d+(?:[.,]\d+)?%?")
MAX_WORDS = 20


def short_name(name):
    """'Alphabet Inc. (Class A)' -> 'Alphabet'."""
    n = re.sub(r"\(.*?\)", "", name)
    n = re.sub(r",?\s+(Inc\.?|Corporation|Corp\.?|Company|Co\.|plc|Ltd\.?|Holdings|Group|N\.V\.|S\.A\.)$", "", n.strip())
    return n.strip().rstrip(",")


def pct(x):
    return f"{abs(x) * 100:.1f}%"


def allowed_numbers(facts):
    """The only numbers a sentence may contain, formatted as the app shows them."""
    out = set()
    for k, v in facts.items():
        if isinstance(v, float) and k in ("ret", "fall_from_high", "return_5d", "breadth", "weight"):
            out.add(pct(v))
    return out


def template(item):
    f = item
    if f["kind"] == "move":
        if abs(f["ret"]) < 0.0005:
            head = f"{f['name']} was flat"
        else:
            head = f"{f['name']} {'rose' if f['ret'] > 0 else 'fell'} {pct(f['ret'])}"
        if f.get("mine"):
            detail = "Bigger than its usual day." if f["sigma"] < 3 else "An unusually big move for it."
        else:
            detail = "One of the biggest moves among large US companies today."
        return {"headline": head, "detail": detail, "action": "No action"}
    if f["kind"] == "results":
        return {"headline": f"{f['name']} reported results", "detail": "The company published its latest results.",
                "action": "No action"}
    if f["kind"] == "market":
        return {"headline": f"Global shares down {pct(f['fall_from_high'])} from high",
                "detail": "Broad selling, not about your picks.", "action": "No action"}
    return {"headline": f.get("name", ""), "detail": "", "action": "No action"}


# The model may only reword the short "detail" line of a price-move item, using
# plain words from this list. Headlines (name, direction, number) always come from
# the template, so the model can never change a fact.
SAFE_WORDS = set("""
a an the this that it its you your yours own owned not no nothing only just still also and but or so
is was are were be been has had have
big bigger biggest small smaller large larger usual unusual unusually typical ordinary normal rare
move moved moves moving day days daily week session today swing swings range jump drop dip rise fall
than for of on in at to from by with about across after before
share shares stock stocks company market markets sector wide broad whole
context only aware worth noting note plan picks holdings holding outside part
calm quiet busy busier quieter sharp sharper steady larger-than-usual
much more less very fairly quite
one among us companies
""".split())
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"), None)


def _clean(text):
    import unicodedata
    return unicodedata.normalize("NFKC", text).translate(INVISIBLE)


def check_detail(detail):
    d = _clean(detail)
    if not d.isascii() or any(ch.isdigit() for ch in d) or BANNED.search(d):
        return False
    words = re.findall(r"[A-Za-z'-]+", d.lower())
    if not words or len(words) > 12:
        return False
    return all(w in SAFE_WORDS for w in words) and re.fullmatch(r"[A-Za-z' .,-]+", d) is not None


def check(text_item, facts):
    """True only if the headline is exactly the fact-built headline, the action is
    from the fixed set and the detail passes check_detail()."""
    if text_item.get("action") not in ACTIONS:
        return False
    if text_item.get("headline") != template(facts)["headline"]:
        return False
    return check_detail(text_item.get("detail", ""))


PROMPT = """You write one short line for a daily market app for a UK beginner investor.
Rewrite only the detail line so it is plain and calm. Rules:
- At most 12 words, no numbers, no names, no advice, no predictions.
- Say how big the move was compared with a normal day and whether the reader owns it.
Return JSON only: {"detail": "..."}

Facts: FACTS
Draft: DRAFT"""


def _call_model(facts, draft, key):
    body = {"model": MODEL, "max_tokens": 200,
            "messages": [{"role": "user", "content": PROMPT.replace("FACTS", json.dumps(facts)).replace("DRAFT", json.dumps(draft))}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                 headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.loads(r.read())
    text = "".join(b.get("text", "") for b in out.get("content", []))
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def for_you(f):
    """The 'what it means for you' line. The phone personalises it when you own the share."""
    if f["kind"] == "market":
        return "Keep your plan. Selling in a fall usually locks in losses."
    if f["kind"] == "results":
        return "Context only. No action."
    return ("You don't own it, so nothing to do. Tap to see what the company does and why it moved."
            if not f.get("mine") else "You own this. Tap for the news and the numbers before deciding anything.")


def write(facts, model_call=None):
    """Returns the item text and which path produced it ('model' or 'template')."""
    draft = template(facts)
    if facts.get("kind") != "move":
        return {**draft, "for_you": for_you(facts), "by": "template"}
    key = os.environ.get("ANTHROPIC_API_KEY")
    call = model_call or (lambda f, d: _call_model(f, d, key) if key else None)
    for _ in range(2):
        try:
            got = call(facts, draft)
            if not got:
                break
            item = {**draft, "detail": str(got["detail"]).strip()}
        except Exception:
            continue
        if check(item, facts):
            return {**item, "for_you": for_you(facts), "by": "model"}
    assert check(draft, facts), ("template failed its own check", draft)
    return {**draft, "for_you": for_you(facts), "by": "template"}
