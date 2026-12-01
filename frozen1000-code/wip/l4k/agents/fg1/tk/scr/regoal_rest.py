"""Rebuild soft-body goal npy from goal poses applied to a (new) bundle's rest shape.
usage: regoal_rest.py OLD_USD NEW_USD GOAL_DIR OUT_DIR name1,name2,..  (checks old: pose(rest_old) ~= old npy, fits frame offset)"""
import sys, json, os, shutil, numpy as np
from pxr import Usd, UsdGeom
_S = {}
def rest(usd, n):
    st = _S.setdefault(usd, Usd.Stage.Open(usd)); p = st.GetPrimAtPath("/root/Deformables/" + n)
    R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
    X = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); return (np.c_[R, np.ones(len(R))] @ X)[:, :3]
def rot(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
old, new, gd, od, names = sys.argv[1:6]
g = json.load(open(gd + "/goal.json")); os.makedirs(od, exist_ok=True)
for f in os.listdir(gd):
    if not f.endswith(".npy"): shutil.copy(gd + "/" + f, od + "/" + f)
    elif f[:-len("_points.npy")] not in names.split(","): shutil.copy(gd + "/" + f, od + "/" + f)
for n in names.split(","):
    pz = g["poses"][n]; R = rot(pz[3:]); t = np.array(pz[:3])
    Ro, Rn = rest(old, n), rest(new, n); N0 = np.load(gd + f"/{n}_points.npy")
    A = Ro @ R.T + t; off = (N0 - A).mean(0); res = np.abs(N0 - A - off).max()
    print(n, "old n", len(Ro), "npy n", len(N0), "frame offset", off.round(4), "residual max mm", round(1000*res, 3))
    assert len(Ro) == len(N0) and res < 1e-4, "old npy is not a rigid xform of old rest"
    Nn = Rn @ R.T + t + off; np.save(od + f"/{n}_points.npy", Nn.astype(N0.dtype))
    print("  new n", len(Nn), "bbox", (Nn.max(0)-Nn.min(0)).round(4), "old bbox", (N0.max(0)-N0.min(0)).round(4), "centroid shift mm", (1000*(Nn.mean(0)-N0.mean(0))).round(2))
