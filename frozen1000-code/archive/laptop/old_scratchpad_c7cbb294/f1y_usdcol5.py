import sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
from scipy.spatial import ConvexHull
st=Usd.Stage.Open(sys.argv[1]); X=UsdGeom.XformCache()
def pts(p):
    m=UsdGeom.Mesh(p); P=np.array(m.GetPointsAttr().Get(),float); W=np.array(X.GetLocalToWorldTransform(p)).T
    return (np.c_[P,np.ones(len(P))]@W.T)[:,:3]
tray=[];rings={};APX={}
for p in st.Traverse():
    if not p.IsA(UsdGeom.Mesh): continue
    path=str(p.GetPath())
    col=p.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get() is not False
    if "ring_tray" in path and col:
        ap=p.GetAttribute("physics:approximation"); tray.append((path,pts(p))); APX[path]=ap.Get() if ap else None
    for k in range(1,8):
        if f"/ring_{k}" in path and "tray" not in path and col: rings.setdefault(k,[]).append(pts(p))
print("tray collision meshes",len(tray),[t[0].split("/")[-1] for t in tray][:12])
for nm,P in tray:
    n=nm.split("/")[-1]
    if n.endswith(("convex_5","convex_6","convex_19","component03","component04","component00")): print(n,"lo",P.min(0).round(4),"hi",P.max(0).round(4),len(P))
for k,L in sorted(rings.items()):
    P=np.vstack(L); print("ring",k,"lo",P.min(0).round(4),"hi",P.max(0).round(4))
