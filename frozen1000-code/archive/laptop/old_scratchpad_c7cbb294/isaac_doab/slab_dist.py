"""slab_dist.py: twins with a distance check whose b is a support slab by the new rule (twin_info needed)."""
import glob, json, os
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for T in sorted(glob.glob(W + "/*__level1")):
    try:
        t = json.load(open(T + "/task.json")); info = json.load(open(T + "/twin_info.json"))
    except Exception:
        continue
    hits = []
    for c in (t.get("success") or {}).get("checks") or []:
        b = (c.get("args") or {}).get("b")
        if c.get("measure") != "distance" or not isinstance(b, str) or "point_a" in c["args"]:
            continue
        sp = (info.get("bodies") or {}).get(b) or {}
        if "Static" in str(sp.get("kind", "")) or (sp.get("static") and sp.get("half") and not sp.get("cavity")):
            hits.append((c["args"].get("a"), b, c.get("op"), c.get("value"), c.get("holds_at_start")))
    if hits:
        print(os.path.basename(T)[:-8], hits[:4])
