"""thin_scale.py SCENE_USDA --target MM BODY... [--note TEXT]  (fixer2k, 2026-11-13; disc_fix/disc_fix2 capacity precedent, 7b2a8919)
A disc-like part made thinner along its PCA THIN axis to a target thickness (mm, PCA extent of its collision verts), by
rewriting every mesh's points under the body (collision, incl. disabled pieces, and visual) about the collision centroid:
p' = p - (1 - s) ((p - c) . n) n in the body frame. Unlike a body scale op this does not shear meshes that sit tilted in
their body frame (here 13-17 deg; disc_fix2 refuses > 12 deg). Overrides are written in the root layer; backup <usda>.pre_f2k."""
import sys, os, shutil, argparse, json
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Vt, Gf
ap = argparse.ArgumentParser(); ap.add_argument("usda"); ap.add_argument("--target", type=float, required=True); ap.add_argument("bodies", nargs="+"); ap.add_argument("--note", default="")
a = ap.parse_args()
if not os.path.exists(a.usda + ".pre_f2k"): shutil.copy(a.usda, a.usda + ".pre_f2k")
st = Usd.Stage.Open(a.usda); xc = UsdGeom.XformCache(); out = {}
for bp in a.bodies:
    p = st.GetPrimAtPath(bp); assert p, bp
    Mb = np.array(xc.GetLocalToWorldTransform(p)); Mbi = np.linalg.inv(Mb)
    meshes = [q for q in Usd.PrimRange(p) if q.IsA(UsdGeom.Mesh)]
    assert not any(q.IsInstanceProxy() for q in meshes), f"{bp}: instance proxies"
    col = []
    for q in meshes:
        if q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); col.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Mbi))[:, :3])
    V = np.vstack(col); c = V.mean(0); ev, E = np.linalg.eigh(np.cov((V - c).T)); n = E[:, 0]
    t0 = float(np.ptp((V - c) @ n)) * 1000; s = a.target / t0
    assert 0.6 < s <= 1.0, f"{bp}: scale {s:.3f} out of range"
    for q in meshes:
        M = np.array(xc.GetLocalToWorldTransform(q)) @ Mbi; Mi = np.linalg.inv(M); m = UsdGeom.Mesh(q)
        P = np.array(m.GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ M)[:, :3]
        L = L - (1 - s) * np.outer((L - c) @ n, n)
        P2 = (np.c_[L, np.ones(len(L))] @ Mi)[:, :3]
        m.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, x)) for x in P2]))
        if m.GetExtentAttr().HasAuthoredValue() or True:
            m.GetExtentAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, P2.min(0))), Gf.Vec3f(*map(float, P2.max(0)))]))
    V2 = []
    for q in meshes:
        if q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V2.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Mbi))[:, :3])
    t1 = float(np.ptp((np.vstack(V2) - c) @ n)) * 1000
    p.SetCustomDataByKey("fixer2k_thickness", f"PCA thin-axis thickness {t0:.1f} -> {t1:.1f} mm (x{s:.3f}) along body-frame axis {np.round(n, 4).tolist()} about {np.round(c, 4).tolist()}, all {len(meshes)} meshes; {a.note}")
    out[bp] = {"from_mm": round(t0, 2), "to_mm": round(t1, 2), "scale": round(s, 4), "axis": np.round(n, 4).tolist(), "meshes": len(meshes)}
    print(bp, out[bp])
st.GetRootLayer().Save(); json.dump(out, open(a.usda + ".thin_scale_f2k.json", "w"), indent=1); print("saved")
