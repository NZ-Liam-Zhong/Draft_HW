import sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
from scipy.spatial import ConvexHull
st=Usd.Stage.Open(sys.argv[1]); X=UsdGeom.XformCache()
def pts(p):
    m=UsdGeom.Mesh(p); P=np.array(m.GetPointsAttr().Get(),float); W=np.array(X.GetLocalToWorldTransform(p)).T
    return (np.c_[P,np.ones(len(P))]@W.T)[:,:3]
tray=[];rings={}
for p in st.Traverse():
    if not p.IsA(UsdGeom.Mesh): continue
    path=str(p.GetPath())
    col=p.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get() is not False
    if "ring_tray" in path and col: tray.append((path,pts(p)))
    for k in range(1,8):
        if f"/ring_{k}" in path and "tray" not in path and col: rings.setdefault(k,[]).append(pts(p))
print("tray collision meshes",len(tray),[t[0].split("/")[-1] for t in tray][:12])
hulls=[]
for _,P in tray:
    h=ConvexHull(P); hulls.append(h.equations)
for k,L in sorted(rings.items()):
    P=np.vstack(L); worst=0
    for E in hulls:
        d=P@E[:,:3].T+E[:,3]; inside=(d<=0).all(1)
        if inside.any(): worst=max(worst,(-d[inside].max(1)).max())
    print(k,"ring verts",len(P),"zlo %.4f"%P[:,2].min(),"max pen into tray pieces %.2f mm"%(1000*worst))
