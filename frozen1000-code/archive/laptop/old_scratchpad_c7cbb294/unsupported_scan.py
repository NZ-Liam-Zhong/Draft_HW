import json, glob, os, collections
c = collections.Counter(); scenes = collections.Counter(); task_hit = 0; n = 0; examples = {}
for st in glob.glob(os.path.expanduser("~/rss/results/*/status.json")):
    d = os.path.dirname(st); m = os.path.join(d, "isaac", "manifest.json")
    if not os.path.exists(m): continue
    n += 1
    u = json.load(open(m)).get("unsupported") or {}
    if not u: continue
    for k, v in u.items():
        key = k.split(":")[0].split("(")[0].strip()[:60]
        c[key] += v if isinstance(v, int) else 1; scenes[key] += 1; examples.setdefault(key, os.path.basename(d)[:50])
    # does the task name any object the export left visual-only? (rods / particles)
    try:
        t = json.load(open(os.path.expanduser("~/rss/robosimstudio/examples/live/twins/" + os.path.basename(d) + "/task.json")))
        mats = {o.get("material") for o in t.get("objects", []) if o.get("role") in ("manipulated", "tool")}
        if mats & {"rope", "cable", "granular", "liquid"}: task_hit += 1
    except Exception: pass
print(f"{n} exported scenes")
for k, v in scenes.most_common(): print(f"  {v:4d} scenes  ({c[k]} items)  {k}   e.g. {examples[k]}")
print("scenes whose task manipulates a rope/cable/granular thing:", task_hit)
