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
hulls=[]
import collections; print(collections.Counter(APX.values()))
for nm,P in tray:
    h=ConvexHull(P); hulls.append((nm,h.equations))
for k,L in sorted(rings.items()):
    P=np.vstack(L)
    def pen(dz,margin=.0003):
        Q=P+[0,0,dz]; w=-1
        for nm,E in hulls:
            d=Q@E[:,:3].T+E[:,3]
            ins=(d<=margin).all(1)
            if ins.any(): w=max(w,(margin-d[ins].max(1)).max())
        return w
    def who(dz,margin=0):
        Q=P+[0,0,dz]; r=[]
        for nm,E in hulls:
            d=Q@E[:,:3].T+E[:,3]; ins=(d<=margin).all(1)
            if ins.any(): r.append((nm.split("/")[-1],int(ins.sum()),round(1000*(margin-d[ins].max(1)).max(),2)))
        return r
    for z in (0,.001,.002,.003,.005): print(k,z,who(z))
    dz=0.0
    while pen(dz,0)>0 and dz<.01: dz+=.0001
    print("RING",k,"lift_mm %.1f"%(1000*dz),"pen0 %.2f"%(1000*max(0,pen(0,0))))
