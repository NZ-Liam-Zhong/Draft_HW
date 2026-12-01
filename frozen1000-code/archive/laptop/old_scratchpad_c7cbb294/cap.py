"""cap.py PKG: per part PCA extents (thin, mid, big) and goal compartment assignment (fixer2b)."""
import json, sys, re
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = sys.argv[1] + "/staged"; t = json.load(open(S + "/task_definition.json"))
st = Usd.Stage.Open(S + "/scene.usda"); xc = UsdGeom.XformCache()
B = t["native_object_bindings"]; body = {k: v["body_paths"][0] for k, v in B.items() if v and v.get("body_paths")}
def verts(path):
    Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(path)))); out = []
    for p in Usd.PrimRange(st.GetPrimAtPath(path)):
        if p.IsA(UsdGeom.Mesh) and p.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(p)) @ Minv))[:, :3])
    return np.vstack(out)
g = json.load(open(S + "/original/native_package/task.json"))["goal"]
want = {}
for x in g:
    want.setdefault((x["predicate"], x.get("object")), []).append(x["subject"])
names = [k for k in body if re.search(r"part|hub|impeller", k)]
dims = {}
for k in names:
    V = verts(body[k]); c = V.mean(0); ev, E = np.linalg.eigh(np.cov((V - c).T)); P = (V - c) @ E
    ext = P.max(0) - P.min(0); dims[k] = ext
    print(f"  {k:28s} pca ext {np.round(ext,4)}  thin-axis(body) {np.round(E[:,0],2)}")
for (pr, o), subs in want.items():
    if "compart" not in pr: continue
    th = sum(dims[s][0] for s in subs if s in dims)
    print(f" {pr}({o}): {len(subs)} parts, sum thickness {th:.3f}, max diam {max(dims[s][2] for s in subs if s in dims):.3f}")
