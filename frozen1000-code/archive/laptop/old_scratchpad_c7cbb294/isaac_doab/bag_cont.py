"""bag_cont.py: finished twins (saved goal) with a containment whose b is a bag (twin_info kind *Bag*)."""
import glob, json, os
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for T in sorted(glob.glob(W + "/*__level1")):
    if not os.path.exists(T + "/doability/goal.json"):
        continue
    try:
        t = json.load(open(T + "/task.json")); info = json.load(open(T + "/twin_info.json"))
    except Exception:
        continue
    bags = {n for n, b in (info.get("bodies") or {}).items() if "bag" in str(b.get("kind", "")).lower()}
    if any(c.get("measure") == "containment" and (c.get("args") or {}).get("b") in bags
           for c in (t.get("success") or {}).get("checks") or []):
        print(os.path.basename(T)[:-8])
