import json, os, urllib.request
key = None
for l in open(os.path.expanduser("~/.gemini/.env")):
    k, _, v = l.strip().partition("=")
    if k.strip() in ("GEMINI_API_KEY", "export GEMINI_API_KEY"):
        key = v.strip().strip('"').strip("'")
names, url = [], "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000"
while url:
    d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"x-goog-api-key": key}), timeout=60))
    names += [m["name"].split("/")[-1] for m in d.get("models", [])]
    t = d.get("nextPageToken"); url = (f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000&pageToken={t}" if t else None)
print("total models", len(names))
print([n for n in names if "carbon" in n.lower() or "gemini-4" in n.lower() or "argon" in n.lower()])
