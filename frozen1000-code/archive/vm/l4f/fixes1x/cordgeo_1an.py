# fixer1an: 019ff5d7 geometry in the housing frame: housing/button colliders, cord element capsule samples, label points,
# joint anchors. Saves npz for the re-pose design. usage: cordgeo_1an.py scene.usda out.npz
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf
st = Usd.Stage.Open(sys.argv[1])
def M(prim):
    m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
    return np.array([[m[i][j] for j in range(4)] for i in range(4)]).T  # column-vector convention: world = M @ [p,1]
H = M(st.GetPrimAtPath("/root/Robots/Device/housing")); Hi = np.linalg.inv(H)
def tolocal(P): P = np.asarray(P, float); return (Hi[:3, :3] @ P.T).T + Hi[:3, 3]
out = {}
# box colliders of housing/button (cubes): 8 corners each
corners = []
names = []
for p in Usd.PrimRange(st.GetPrimAtPath("/root/Robots/Device")):
    if p.HasAPI(UsdPhysics.CollisionAPI) and p.IsA(UsdGeom.Gprim):
        en = p.GetAttribute("physics:collisionEnabled").Get()
        if en is False: continue
        Mp = M(p)
        if p.GetTypeName() == "Cube":
            s = p.GetAttribute("size").Get() or 2.0
            c = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s
        elif p.GetTypeName() == "Mesh":
            c = np.array(p.GetAttribute("points").Get(), float)
        else:
            print("skip", p.GetPath(), p.GetTypeName()); continue
        W = (Mp[:3, :3] @ c.T).T + Mp[:3, 3]
        L = tolocal(W); names.append(str(p.GetPath())); corners.append(L)
        print("COLL", p.GetPath(), p.GetTypeName(), np.round(L.min(0)*1000, 2), np.round(L.max(0)*1000, 2))
out["coll_names"] = np.array(names); out["coll_pts"] = np.array(corners, dtype=object)
# cord: per segment frame (world 4x4) and element axis samples (in segment frame)
segs = []
for i in range(24):
    sp = st.GetPrimAtPath(f"/root/Rods/spring_cord/seg_{i:03d}")
    Ms = M(sp); samp = []
    for c in sp.GetChildren():
        if c.GetTypeName() != "Capsule" or c.GetName() == "collider": continue
        if c.GetAttribute("physics:collisionEnabled").Get() is False: pass
        h = c.GetAttribute("height").Get(); Mc = M(c)
        for t in np.linspace(-h/2, h/2, max(2, int(h/0.0008)+1)):
            w = Mc @ np.array([0, 0, t, 1.0]); samp.append(w[:3])
    col = sp.GetChild("collider")
    print("SEG", i, "elements samples", len(samp), "collider enabled", col.GetAttribute("physics:collisionEnabled").Get() if col else None,
          "elem coll", [c.GetAttribute("physics:collisionEnabled").Get() for c in sp.GetChildren() if c.GetTypeName()=="Capsule"][:3])
    segs.append((Ms, np.array(samp)))
out["seg_M"] = np.array([s[0] for s in segs]); out["seg_samples"] = np.array([s[1] for s in segs], dtype=object)
# joints
J = []
for p in Usd.PrimRange(st.GetPrimAtPath("/root/Rods/spring_cord")):
    if p.IsA(UsdPhysics.Joint):
        j = UsdPhysics.Joint(p)
        b0 = str(j.GetBody0Rel().GetTargets()[0]); b1 = str(j.GetBody1Rel().GetTargets()[0])
        J.append((int(b0[-3:]), int(b1[-3:]), np.array(j.GetLocalPos0Attr().Get(), float), np.array(j.GetLocalPos1Attr().Get(), float)))
        print("JOINT", p.GetName(), J[-1][0], J[-1][1], np.round(J[-1][2]*1000, 2), np.round(J[-1][3]*1000, 2))
out["joints"] = np.array([[a, b, *p0, *p1] for a, b, p0, p1 in J])
lab = st.GetPrimAtPath("/root/Deformables/adhesive_label"); Ml = M(lab)
LP = np.array(lab.GetAttribute("points").Get(), float); LW = (Ml[:3, :3] @ LP.T).T + Ml[:3, 3]
out["label_world"] = LW; out["H"] = H
print("LABEL local", np.round(tolocal(LW).min(0)*1000, 1), np.round(tolocal(LW).max(0)*1000, 1), "centroid", np.round(tolocal(LW).mean(0)*1000, 1))
np.savez(sys.argv[2], **out)
