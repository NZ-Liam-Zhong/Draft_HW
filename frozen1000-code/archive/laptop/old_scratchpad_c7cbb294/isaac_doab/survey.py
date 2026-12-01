"""survey.py <dir of task.json files>: every (measure, arg shape) combination, counted."""
import collections, glob, json, sys
shapes = collections.Counter(); ex = {}
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    try:
        t = json.load(open(f))
    except Exception:
        continue
    for c in (t.get("success") or {}).get("checks") or []:
        args = c.get("args") or {}
        b = args.get("b")
        bk = ("dict:" + ",".join(sorted(b))) if isinstance(b, dict) else ("str" if isinstance(b, str) else type(b).__name__)
        key = (c.get("measure"), ",".join(sorted(k for k in args if k != "b")), bk, c.get("op"), type(c.get("value")).__name__)
        shapes[key] += 1
        ex.setdefault(key, (f.rsplit("/", 1)[-1][:40], json.dumps(c)[:200]))
for k, n in sorted(shapes.items(), key=lambda kv: (str(kv[0][0]), -kv[1])):
    print(n, k, ex[k][0], ex[k][1])
