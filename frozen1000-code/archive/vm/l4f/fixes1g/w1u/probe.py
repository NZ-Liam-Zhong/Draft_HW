import sys, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); out = sys.argv[2]
def M(p):
    m = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0), float); return m
bag = st.GetPrimAtPath("/root/Deformables/plastic_bag")
for c in bag.GetChildren(): print("bagchild", c.GetPath(), c.GetTypeName())
print("bag attrs", [a.GetName() for a in bag.GetAttributes() if "physx" in a.GetName() or "omni" in a.GetName()][:60])
mesh = UsdGeom.Mesh(bag); m = M(bag)
pts = np.array(mesh.GetPointsAttr().Get(), float); rest = np.array(bag.GetAttribute("omniphysics:restShapePoints").Get(), float)
fvi = np.array(mesh.GetFaceVertexIndicesAttr().Get()); fvc = np.array(mesh.GetFaceVertexCountsAttr().Get())
tri = bag.GetAttribute("omniphysics:restTriVtxIndices").Get()
W = pts @ m[:3,:3] + m[3,:3]; Rw = rest @ m[:3,:3] + m[3,:3]
print("npts", len(pts), "faces", len(fvc), set(fvc.tolist()), "tri", None if tri is None else len(tri))
print("xf", m.round(4).tolist())
for a in ("physxCollision:contactOffset","physxCollision:restOffset"): print(a, bag.GetAttribute(a).Get())
strips = {}
for p in st.GetPrimAtPath("/root/Mechanisms/bag_seal").GetChildren():
    n = p.GetName()
    if p.GetTypeName()=="Xform":
        mm = M(p); col = p.GetChild("collider"); sc = col.GetAttribute("xformOp:scale").Get()
        strips[n] = {"m": mm.tolist(), "half": list(sc)}
    elif "attachment" in n:
        strips[n] = {"idx": list(p.GetAttribute("omniphysics:vtxIndicesSrc0").Get()), "loc": np.array(p.GetAttribute("omniphysics:localPositionsSrc1").Get()).tolist()}
# roller and carton colliders
geo = {}
for root in ("/root/Objects",):
    for p in Usd.PrimRange(st.GetPrimAtPath(root)):
        if p.HasAPI(UsdPhysics.CollisionAPI) or p.HasAPI(UsdPhysics.RigidBodyAPI) or p.IsA(UsdPhysics.Joint):
            path = str(p.GetPath())
            if "roller" in path or "carton" in path or "cardboard" in path:
                d = {"type": p.GetTypeName(), "m": M(p).tolist()}
                for a in ("radius","height","axis","size"):
                    if p.GetAttribute(a) and p.GetAttribute(a).Get() is not None: d[a] = str(p.GetAttribute(a).Get())
                if p.IsA(UsdPhysics.Joint):
                    j = UsdPhysics.Joint(p); d["b0"]=[str(x) for x in j.GetBody0Rel().GetTargets()]; d["b1"]=[str(x) for x in j.GetBody1Rel().GetTargets()]
                    d["lp0"]=list(j.GetLocalPos0Attr().Get()); d["lr0"]=str(j.GetLocalRot0Attr().Get()); d["lp1"]=list(j.GetLocalPos1Attr().Get()); d["lr1"]=str(j.GetLocalRot1Attr().Get())
                    for a in ("physics:axis","physics:lowerLimit","physics:upperLimit"):
                        if p.GetAttribute(a): d[a]=str(p.GetAttribute(a).Get())
                if p.IsA(UsdGeom.Mesh):
                    pp = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(), float); mm=M(p); pw = pp@mm[:3,:3]+mm[3,:3]
                    d["n"]=len(pp); d["wmin"]=pw.min(0).tolist(); d["wmax"]=pw.max(0).tolist()
                    d["approx"]=str(p.GetAttribute("physics:approximation").Get())
                geo[path] = d
np.savez(out+"/probe.npz", W=W, Rw=Rw, fvi=fvi, fvc=fvc, tri=np.array(tri if tri is not None else []), m=m)
json.dump({"strips": strips, "geo": geo}, open(out+"/probe.json","w"), indent=0)
print("geo", len(geo)); [print(k, v["type"], v.get("radius"), v.get("height"), v.get("axis"), v.get("size"), v.get("n")) for k,v in geo.items()]
