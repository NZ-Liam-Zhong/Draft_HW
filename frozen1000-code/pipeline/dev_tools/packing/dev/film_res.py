import json, sys, numpy as np
from pxr import Usd, UsdGeom
W = sys.argv[1]
pl = json.load(open(W + "/plan.json")); st = Usd.Stage.Open(W + "/src/isaac/scene.usda")
def attrs(p, keys=("ffset", "hickness", "oung", "olver", "elfColl", "ollisionFilter", "riction", "ensity", "amping")):
    return {a.GetName(): (a.Get() if not hasattr(a.Get(), "__len__") or isinstance(a.Get(), str) else "arr") for a in p.GetAttributes() if any(k in a.GetName() for k in keys) and a.Get() is not None}
for b in pl["bags"][:2]:
    pr = st.GetPrimAtPath(b["bag_prim"]); P = np.array(pr.GetAttribute("points").Get(), float)
    m = UsdGeom.Xformable(pr).ComputeLocalToWorldTransform(0); M = np.array(m); Wp = P @ M[:3, :3] + M[3, :3]
    fc = list(pr.GetAttribute("faceVertexCounts").Get()); fi = list(pr.GetAttribute("faceVertexIndices").Get()); E = set(); k = 0
    for c in fc:
        f = fi[k:k + c]; k += c
        for i in range(c): E.add((min(f[i], f[(i + 1) % c]), max(f[i], f[(i + 1) % c])))
    E = np.array(sorted(E)); L = np.linalg.norm(Wp[E[:, 0]] - Wp[E[:, 1]], axis=1)
    print(b["bag"], "pts", len(Wp), "edge mm min/med/max", (np.percentile(L, [0, 50, 100]) * 1000).round(1).tolist(), "mouth x depth mm", round(b["mouth_width_m"] * 1000), round(b["bag_depth_m"] * 1000))
    print("  bag attrs", attrs(pr))
    r = pr.GetRelationship("material:binding:physics"); t = r.GetTargets() if r else []
    if t: print("  material", attrs(st.GetPrimAtPath(t[0]), keys=("",)))
    for it in b["items"][:3]:
        ip = st.GetPrimAtPath(it.get("body") or it["prim"])
        print("  item", it["name"], it["kind"], "ext mm", [round(x * 1000, 1) for x in (it.get("ext_sorted_m") or [])], attrs(ip))
        for c in Usd.PrimRange(ip):
            a = attrs(c, keys=("ffset", "approximation"))
            if a: print("     ", c.GetName(), a)
sc = [p for p in st.Traverse() if p.GetTypeName() == "PhysicsScene"]
for p in sc: print("scene", attrs(p, keys=("",)))
