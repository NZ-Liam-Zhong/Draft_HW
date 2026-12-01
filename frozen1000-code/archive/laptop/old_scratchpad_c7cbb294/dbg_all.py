"""Roundtrip with every body's drift, summarised per rod."""
import json, sys, types
from collections import defaultdict
import rss_isaac_export.roundtrip as rt
src = open(rt.__file__).read().replace("reverse=True)[:5]", "reverse=True)[:100000]")
mod = types.ModuleType("rt2"); mod.__file__ = rt.__file__
exec(compile(src, rt.__file__, "exec"), mod.__dict__)
r = mod.roundtrip(sys.argv[1], 1.0)
per = defaultdict(list)
for w in r["worst_drift"]:
    b = w["body"]
    key = b.rsplit("/", 1)[0] if "/Rods/" in b else "other"
    per[key].append((w["drift_m"], b.rsplit("/", 1)[-1]))
for k, v in sorted(per.items(), key=lambda kv: -max(kv[1])[0]):
    v.sort(reverse=True)
    print(k, "max", v[0], "n", len(v), "median", sorted(x[0] for x in v)[len(v) // 2])
