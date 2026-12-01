"""facedist.py STAGED : per task part, distance from the body origin to its collision-hull faces along the thin (upright-check) axis, both sides."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"], float) for c in tr["success"]["checks"] if c["measure"] == "upright" and "local_axis" in c["args"]}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); allm = []
for nm in sorted(la):
    p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    V = np.vstack(V); l = la[nm] / np.linalg.norm(la[nm]); h = V @ l
    print(nm, "origin->face -%.4f +%.4f thick %.4f" % (-h.min(), h.max(), np.ptp(h))); allm += [-h.min(), h.max()]
print("min origin->face %.4f" % min(allm))
