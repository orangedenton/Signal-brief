"""Check the free AI model from GitHub Actions (endpoint variants)."""
import os, json, urllib.request
tok = os.environ.get("GITHUB_TOKEN", "")
msg = [{"role": "user", "content": 'Reply with JSON {"ok": true}'}]
tries = [
    ("https://models.github.ai/inference/chat/completions", "openai/gpt-4.1-mini", {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}),
    ("https://models.github.ai/inference/chat/completions", "openai/gpt-4.1-mini", {"Accept": "*/*"}),
    ("https://models.inference.ai.azure.com/chat/completions", "gpt-4o-mini", {"Accept": "application/json"}),
    ("https://models.github.ai/catalog/models", None, {"Accept": "application/vnd.github+json"}),
]
for url, model, extra in tries:
    data = json.dumps({"model": model, "max_tokens": 60, "messages": msg}).encode() if model else None
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", **extra})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            print("OK", url, model, r.status, r.headers.get("content-type"), b[:300])
    except Exception as e:
        print("ERR", url, model, str(e)[:100], getattr(e, "read", lambda: b"")()[:300])
