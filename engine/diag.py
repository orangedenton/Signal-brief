"""Check the free AI model from GitHub Actions."""
import os, sys, json, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
tok = os.environ.get("GITHUB_TOKEN", "")
print("token present:", bool(tok))
for model in ("openai/gpt-4.1", "openai/gpt-4.1-mini", "openai/gpt-4o-mini"):
    body = {"model": model, "max_tokens": 60, "messages": [{"role": "user", "content": 'Reply with JSON {"ok": true}'}]}
    req = urllib.request.Request("https://models.github.ai/inference/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(model, r.status, r.read()[:400])
    except Exception as e:
        body = getattr(e, "read", lambda: b"")()[:300]
        print(model, "ERR", str(e)[:100], body)
