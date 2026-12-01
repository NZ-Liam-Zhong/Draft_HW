import json, os
from collections import Counter
os.chdir(os.path.expanduser("~/rss/filmtest/patch_eval"))
c = json.load(open("compare.json"))
def a(x): return "-" if not x else ("ok" if x["ok"] else "FAIL") + "/" + str(x["soft_peak_mm"]) + "mm"
def l1(x): return "-" if not x else ("P" if x["pass"] else "f") + x["checks"]
def bag(x):
    out = []
    for m in ("goal", "drop", "inside"):
        if m in x:
            cnt = Counter(v.get("class") for v in x[m].values() if isinstance(v, dict))
            out.append(m[0] + ":" + ",".join(f"{k}{n}" for k, n in cnt.items()))
    return " ".join(out) or "-"
import sys
only = sys.argv[1:]  # optional scene-id prefixes
for s, r in c.items():
    if only and not any(s.startswith(o) for o in only): continue
    if not (r["base"]["a"] or r["patched"]["a"]): continue
    print(s[:34])
    for v in ("base", "patched", "cap0.5", "cap0.2", "capnear0.02"):
        if v in r:
            x = r[v]; fx = x.get("b_fixeval")
            print(f"   {v:12s} rest {a(x['a'])} | L1 {l1(x['b'])} | L1fix {l1(fx)} | bag {bag(x['c'])}")
