"""lipclear.py stage manifest: per closed seal point, its lip nodes' clearance to the table top and to the nearest point
of any other deformable (mm), and the deformables' rest offsets."""
import json
import sys

import numpy as np
from pxr import Usd, UsdGeom

st = Usd.Stage.Open(sys.argv[1])
man = json.load(open(sys.argv[2]))
cache = UsdGeom.XformCache(0)
tab = st.GetPrimAtPath("/root/Static/table")
M = np.array(cache.GetLocalToWorldTransform(tab))
top_z = M[3, 2] + np.linalg.norm(M[2, :3]) * UsdGeom.Cube(tab).GetSizeAttr().Get() / 2
defs = {str(p.GetPath()): np.array(p.GetAttribute("points").Get()) for p in Usd.PrimRange(st.GetPrimAtPath("/root/Deformables"))
        if p.IsA(UsdGeom.Mesh) and p.GetAttribute("omniphysics:restShapePoints")}
ro = {k: st.GetPrimAtPath(k).GetAttribute("physxCollision:restOffset").Get() for k in defs}
print("table top z", round(float(top_z), 5), "rest offsets", {k.rsplit("/", 1)[1]: ro[k] for k in defs})
for d in man["mechanisms"]:
    if d["type"] != "seal" or d["initial_state"] != "closed":
        continue
    bag = d["params"]["bag"]
    P = defs[bag]
    row = []
    for k in range(len(d["params"]["points"])):
        out = []
        for s in ("bottom", "top"):
            att = st.GetPrimAtPath(f"/root/Mechanisms/{d['name']}/{s}_{k}_attachment")
            v = np.array(att.GetAttribute("omniphysics:vtxIndicesSrc0").Get())
            X = P[v]
            tz = (X[:, 2] - top_z).min()
            near = min((np.linalg.norm(defs[o][None] - X[:, None], axis=2).min(), o.rsplit("/", 1)[1])
                       for o in defs if o != bag)
            out.append(f"{s[0]} tab{tz * 1e3:+.1f} {near[1]}@{near[0] * 1e3:.1f}")
        row.append(f"p{k}[" + ", ".join(out) + "]")
    print(d["name"], " ".join(row))
