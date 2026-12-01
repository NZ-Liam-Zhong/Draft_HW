import sys, time, json, numpy as np
sys.path.insert(0, sys.argv[2]); import crease as C
from pxr import Usd, UsdGeom
D = sys.argv[1]
st = Usd.Stage.Open(D + "/staged/isaac/scene.usda"); p = st.GetPrimAtPath("/root/Deformables/cardboard_box")
R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get(), float); T = np.array(p.GetAttribute("omniphysics:restTriVtxIndices").Get(), int)
print("restBendAnglesDefault", p.GetAttribute("omniphysics:restBendAnglesDefault").Get())
Mw = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
Xw = np.load(D + "/goal_open/cardboard_box_points.npy"); X = (np.c_[Xw, np.ones(len(Xw))] @ np.linalg.inv(Mw))[:, :3]
t0 = time.time()
H = C.hinges(T); E = C.edges_of(T)
Rn, new, rep = C.crease_rest_shape(R, T, X, None, 0.25)
print("solve s", round(time.time() - t0, 1), rep)
b0, bx, bn = C.dihedral(R, H), C.dihedral(X, H), C.dihedral(Rn, H)
m = np.abs(C.wrap(bx - b0)) > 0.25
print("yielded hinges", m.sum(), "rest->goal deg", np.round(np.degrees(C.wrap(bx - b0)[m][:6]), 1), "new rest - goal deg", np.round(np.degrees(C.wrap(bn - bx)[m][:6]), 1))
np.save(D + "/goal_open/crease_rest_local.npy", Rn)
