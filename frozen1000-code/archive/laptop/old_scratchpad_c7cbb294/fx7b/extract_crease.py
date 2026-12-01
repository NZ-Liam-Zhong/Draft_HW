"""extract_crease.py TWIN_DIR MANIFEST OUT_JSON: the crease values the exporter WOULD write (usd_export crease diff):
every PaperSpec entity (entity == "paper") with material.yield_angle > 0 -> {prim path: {yield, rate, recovery, flat}}."""
import sys, json, os, runpy
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/rss/robosimstudio"))
twin, man, out = Path(sys.argv[1]).resolve(), json.load(open(sys.argv[2])), sys.argv[3]
os.chdir(twin); sys.path.insert(0, str(twin))
g = runpy.run_path(str(twin / "scene.py"), run_name="__crease_extract__")
scene = g["scene"]
cloth = man.get("cloth") or {}
res, miss = {}, []
for spec in scene._specs:
    m = getattr(spec, "material", None)
    y = float(getattr(m, "yield_angle", 0.0) or 0.0)
    if not any(c.__name__ == "PaperSpec" for c in type(spec).__mro__) or y <= 0.0:
        continue
    paths = [p for p in cloth if p.rsplit("/", 1)[-1] == spec.name]
    if not paths:
        miss.append(spec.name); continue
    for p in paths:
        res[p] = dict(y=y, rate=float(m.plastic_rate), rec=float(m.plastic_recovery),
                      flat=bool((cloth[p].get("rss") or {}).get("zero_rest_angle", True)))
json.dump({"sheets": res, "unmatched": miss}, open(out, "w"), indent=0)
print("EXTRACT", len(res), "sheets, unmatched", miss)
