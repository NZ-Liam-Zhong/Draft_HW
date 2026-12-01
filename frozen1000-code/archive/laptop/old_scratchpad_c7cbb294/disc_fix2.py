"""disc_fix2.py SCENE_USDA [--scale BODY=S ...] [--cap BODY ...] [--move BODY=dx,dy,dz ...] [--note TEXT]  (fixer2b, 2026-11-13)
--scale: thickness of a disc-like part x S along its THIN axis = the body axis nearest the PCA thin axis of its collision
         verts (must be within 12 deg, else refused: a tilted mesh would shear); thin parts of the source row (capacity fix).
--cap:   physxRigidBody:maxDepenetrationVelocity 0.3 (overlaps pushed out gently instead of firing the part 10-1500 m).
--move:  world-space translation of a (kinematic) body, written as one transform op on the body prim (start-state fix).
Backs up the root layer to <usda>.pre_f2b once."""
import sys, shutil, os, argparse
import numpy as np
from pxr import Usd, UsdGeom, Gf, Sdf, UsdPhysics
ap = argparse.ArgumentParser(); ap.add_argument("usda"); ap.add_argument("--scale", nargs="*", default=[]); ap.add_argument("--cap", nargs="*", default=[])
ap.add_argument("--move", nargs="*", default=[]); ap.add_argument("--note", default="")
a = ap.parse_args()
if not os.path.exists(a.usda + ".pre_f2b"): shutil.copy(a.usda, a.usda + ".pre_f2b")
st = Usd.Stage.Open(a.usda); xc = UsdGeom.XformCache()
def note(p, k, v):
    d = dict(p.GetCustomDataByKey("fixer2b") or {}); d[k] = v; p.SetCustomDataByKey("fixer2b", d)
def verts(p):
    Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); out = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    return np.vstack(out)
for spec in a.scale:
    bp, s = spec.split("="); s = float(s); p = st.GetPrimAtPath(bp); assert p, bp
    V = verts(p); ev, E = np.linalg.eigh(np.cov((V - V.mean(0)).T)); th = E[:, 0]; ax = int(np.argmax(np.abs(th)))
    ang = np.degrees(np.arccos(min(1.0, abs(th[ax])))); assert ang < 12, f"{bp}: thin axis {th.round(3)} is {ang:.1f} deg off body axis {ax}"
    x = UsdGeom.Xformable(p); v = [1.0, 1.0, 1.0]; v[ax] = s
    if "xformOp:scale:fixer2b" not in [o.GetOpName() for o in x.GetOrderedXformOps()]:
        x.AddScaleOp(UsdGeom.XformOp.PrecisionDouble, "fixer2b").Set(Gf.Vec3d(*v))
    else: st.GetAttributeAtPath(bp + ".xformOp:scale:fixer2b").Set(Gf.Vec3d(*v))
    note(p, "thickness", f"x{s} along body axis {ax} (PCA thin axis {ang:.1f} deg off); {a.note}"); print("scaled", bp, ax, s, f"{ang:.1f}deg")
for bp in a.cap:
    p = st.GetPrimAtPath(bp); assert p, bp
    p.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(0.3); note(p, "depenetration", "maxDepenetrationVelocity 0.3")
print("capped", len(a.cap))
for spec in a.move:
    bp, d = spec.split("="); d = np.array([float(z) for z in d.split(",")]); p = st.GetPrimAtPath(bp); assert p, bp
    x = UsdGeom.Xformable(p); W = np.array(xc.GetLocalToWorldTransform(p)); P = np.array(xc.GetParentToWorldTransform(p))
    W2 = W.copy(); W2[3, :3] += d; L2 = W2 @ np.linalg.inv(P)
    ops = [o.GetOpName() for o in x.GetOrderedXformOps()]
    if ops and ops != ["xformOp:transform:fixer2b"]:
        sys.exit(f"{bp} has ops {ops}: not moving (write a matching op by hand)")
    if not ops: x.AddTransformOp(UsdGeom.XformOp.PrecisionDouble, "fixer2b")
    st.GetAttributeAtPath(bp + ".xformOp:transform:fixer2b").Set(Gf.Matrix4d(L2.tolist()))
    note(p, "moved", f"world delta {d.round(4).tolist()}; {a.note}"); print("moved", bp, d)
st.GetRootLayer().Save(); print("saved")
