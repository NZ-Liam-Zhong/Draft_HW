import os, sys, json
os.environ.setdefault("PXR_WORK_THREAD_LIMIT","1")
sys.path.insert(0, os.path.expanduser("~/rss/grainl1/tk"))
from pathlib import Path
import numpy as np
from pxr import Usd
import doab_eval as de, newton_level1 as nl
b=Path(sys.argv[1]); t=Path(sys.argv[2])
m=json.loads((b/"manifest.json").read_text()); info=de.load_twin_info(t,bundle=b)
st=Usd.Stage.Open(str(b/m["stage"])); sc=de.Scene(b,t,st,twin_info=info,physx=None,manifest=m)
print("added", nl._granular_adapter(sc, st)); print("surface", sc.surface)
for c in json.loads((t/"task.json").read_text())["success"]["checks"]:
    if c["measure"]=="fill_fraction": print("box", sc.box(c["args"]["b"]), "a->", sc._deformable_or_none(c["args"]["a"]))
for g in sorted(sc.granular):
    P=sc.deform_points(g); print(g, len(P), P.min(0).round(3), P.max(0).round(3))
for nm in sys.argv[3:]:
    try: print(nm, sc.prim_of(nm), [x.round(3) for x in sc.aabb(nm)])
    except Exception as e: print(nm,"ERR",e)
