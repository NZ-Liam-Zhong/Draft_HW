import json, os, sys, urllib.request
def key(p):
    for l in open(p):
        k, _, v = l.strip().partition("=")
        if k.strip() in ("ANTHROPIC_API_KEY", "export ANTHROPIC_API_KEY"):
            return v.strip().strip('"').strip("'")
os.environ["HTTPS_PROXY"] = "http://127.0.0.1:18898"
for f in ("k1.env", "k2.env"):
    req = urllib.request.Request("https://api.anthropic.com/v1/models?limit=100",
        headers={"x-api-key": key(os.path.expanduser("~/.claude-rss/" + f)), "anthropic-version": "2023-06-01"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=60))
        ids = [m["id"] for m in d.get("data", [])]
        print(f, "ok:", [i for i in ids if "fable" in i or "mythos" in i], "| total", len(ids))
    except Exception as e:
        print(f, "error:", type(e).__name__, str(e)[:120])
