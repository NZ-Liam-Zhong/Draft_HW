"""gv_scan.py: GOAL VALID results whose own level1_result says pass False / unstable / non-finite."""
import glob, json, os
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for f in sorted(glob.glob(os.path.expanduser("~/rss/doab_level1/*/result.json"))):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    if not (r.get("verdict_line") or "").startswith("GOAL VALID"):
        continue
    sid = r.get("scene") or f.split("/")[-2]
    if r.get("level") not in (None, "level1") and "level1" not in f:
        pass
    lr = os.path.join(W, sid + "__level1", "doability", "level1", "level1_result.json")
    if not os.path.exists(lr):
        print(sid, "| no level1_result.json"); continue
    l = json.load(open(lr))
    bad = (l.get("pass") is not True) or (l.get("stable") is False) or (l.get("finite") is False)
    if bad:
        print(sid, "| pass", l.get("pass"), "checks_pass", l.get("checks_pass"), "stable", l.get("stable"), "finite", l.get("finite"),
              "| L2", l.get("needs_level2_history"), "| result", f)
