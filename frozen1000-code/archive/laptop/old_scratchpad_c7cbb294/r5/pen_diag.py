"""pen_diag.py BUNDLE TWIN GOALJSON DOAB ITEM BAG: which draped film points are inside ITEM (solid collider vs enclosed hollow)."""
import json, sys
from pathlib import Path
bundle, twin, gj, doab, item, bag = sys.argv[1:7]
sys.path.insert(0, doab)
import level1 as L1
app = L1.start_app(None)
import numpy as np
import doab_eval as de
bundle, twin = Path(bundle), Path(twin)
man = json.loads((bundle / "manifest.json").read_text())
g = json.loads(Path(gj).read_text()); g["_dir"] = str(Path(gj).parent)
st = L1.open_stage(bundle / man["stage"], False)
info = de.load_twin_info(twin, bundle=bundle)
sc = de.Scene(bundle, twin, st, twin_info=info, physx=None, manifest=man)
L1.apply_goal(st, man, g, sc)
W = sc.deform_points(sc.deformable_of(bag))
print("n_pen", sc._film_inside_item(item, W))
obbs = sc._collider_obbs(item)
fr = sc.body_of(item) or sc.prim_of(item); fp, fq = sc.pose(fr); R = de.qmat(fq)
print("colliders", len(obbs), [(np.round(hi - lo, 4).tolist()) for lo, hi, p, q in obbs][:12])
for i, x in enumerate(W):
    if sc._film_inside_item(item, W[i:i + 1]):
        sol = []
        for k, (lo, hi, p, q) in enumerate(obbs):
            xl = (x - p) @ de.qmat(q)
            if np.all((xl > lo) & (xl < hi)):
                sol.append((k, round(float(np.min(np.minimum(xl - lo, hi - xl))), 5)))
        print(i, "item-frame", np.round((x - fp) @ R, 4), "solid(collider,depth)" if sol else "hollow", sol)
app.close()
