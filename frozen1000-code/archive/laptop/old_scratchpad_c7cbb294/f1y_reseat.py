# fixer1y: lift each ring (layout pose, twin assets) until it clears every exported ring_tray collision hull by MARGIN
import sys,json,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
from scipy.spatial import ConvexHull
usd,assets=sys.argv[1:3]; MARGIN=.0003
st=Usd.Stage.Open(usd); X=UsdGeom.XformCache(); H=[]
for p in st.Traverse():
    if p.IsA(UsdGeom.Mesh) and "ring_tray" in str(p.GetPath()) and p.HasAPI(UsdPhysics.CollisionAPI):
        P=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(),float); W=np.array(X.GetLocalToWorldTransform(p))
        H.append(ConvexHull((np.c_[P,np.ones(len(P))]@W)[:,:3]).equations)
L=json.load(open(f"{assets}/recovered_layout.json"))
for k in range(1,8):
    V=np.array([[float(x) for x in l.split()[1:4]] for l in open(f"{assets}/ring_{k}.obj") if l.startswith("v ")])
    P=V+np.array(L[f"ring_{k}"]["origin"])+[0,0,.0004]
    def bad(dz):
        Q=P+[0,0,dz]
        return any(((Q@E[:,:3].T+E[:,3])<=MARGIN).all(1).any() for E in H)
    dz=0.0
    while bad(dz) and dz<.02: dz+=.0001
    print("RESEAT ring_%d dz_mm %.1f zlo_new %.4f"%(k,1000*dz,P[:,2].min()+dz))
