"""sweep_list.py: CHECK DEFECT results in ~/rss/doab_level1/*/result.json (sid, finished time, held)."""
import glob, json, os
for f in sorted(glob.glob(os.path.expanduser("~/rss/doab_level1/*/result.json"))):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    if (r.get("verdict_line") or "").startswith("CHECK DEFECT"):
        print(r.get("scene") or f.split("/")[-2], r.get("finished") or r.get("started"), "held" if r.get("held") else "")
