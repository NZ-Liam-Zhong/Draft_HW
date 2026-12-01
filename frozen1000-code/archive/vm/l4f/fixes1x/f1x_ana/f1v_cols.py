import sys
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    s=str(p.GetPath())
    if not s.startswith("/root/Robots/Object/"): continue
    tags=[]
    if p.HasAPI(UsdPhysics.RigidBodyAPI): tags.append("RIGID")
    if p.HasAPI(UsdPhysics.CollisionAPI): tags.append("COL")
    if p.HasAPI(UsdPhysics.MeshCollisionAPI): tags.append("approx="+str(UsdPhysics.MeshCollisionAPI(p).GetApproximationAttr().Get()))
    if p.IsA(UsdPhysics.Joint): tags.append("JOINT")
    ext=""
    if tags and p.IsA(UsdGeom.Boundable):
        e=UsdGeom.Boundable(p).ComputeExtent(0); ext=str([tuple(round(v,4) for v in x) for x in e]) if e else ""
        if p.IsA(UsdGeom.Mesh): ext+=" nverts=%d"%len(p.GetAttribute("points").Get())
    if tags: print(s,p.GetTypeName(),tags,ext)
