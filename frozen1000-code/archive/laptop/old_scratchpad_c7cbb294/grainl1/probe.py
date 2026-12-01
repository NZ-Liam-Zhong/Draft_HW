import os, sys, json
os.environ.setdefault("PXR_WORK_THREAD_LIMIT","1")
sys.path.insert(0, os.path.expanduser("~/rss/grainl1/tk"))
from pathlib import Path
import numpy as np
from pxr import Usd
import doab_eval as de
b=Path(sys.argv[1]); t=Path(sys.argv[2])
m=json.loads((b/"manifest.json").read_text())
info=de.load_twin_info(t,bundle=b)
st=Usd.Stage.Open(str(b/m["stage"]))
sc=de.Scene(b,t,st,twin_info=info,physx=None,manifest=m)
print("surface", sc.surface, "granular", sc.granular)
checks=json.loads((t/"task.json").read_text())["success"]["checks"]
for c in checks:
    a=c["args"]
    if c["measure"]=="fill_fraction":
        print("box", sc.box(a["b"]))
        print("measure", sc.measure(c)["value"])
for g in sc.granular:
    P=sc.deform_points(g); print(g, len(P), P.min(0), P.max(0), P.mean(0))
for nm in sys.argv[3:]:
    try: print(nm, sc.prim_of(nm), sc.aabb(nm), sc.origin(nm))
    except Exception as e: print(nm, "ERR", e)
print("objects", [p for p in sc.index if True][:0], sorted(k for k,v in sc.index.items() if v.startswith("/root/Objects/") and v.count("/")==3))
