import sys,json,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
sd=sys.argv[1]; st=Usd.Stage.Open(sd+"/acc_bundle/isaac/scene.usda")
g=json.load(open(sd+"/i1/goal.json"))
bc=UsdGeom.BBoxCache(0,["default","render","proxy"])
cols=[p for p in st.Traverse() if p.HasAPI(UsdPhysics.CollisionAPI) and "/Robots/Object" not in str(p.GetPath()) and "/Robots/left" not in str(p.GetPath()) and "/Robots/right" not in str(p.GetPath())]
for i in (1,2,3):
    c=np.array(g["poses"]["case_%d"%i][:3]); f=np.load(sd+"/i1/bag_%d_points.npy"%i)
    m=(np.abs(f[:,0]-c[0])<0.025)&(np.abs(f[:,1]-c[1])<0.021)
    zb=np.sort(f[m,2]); print("case_%d bottom z %.4f  film under footprint z: min %.4f p10 %.4f p50 %.4f (n %d)"%(i,c[2],zb.min(),zb[len(zb)//10],np.median(zb),m.sum()))
    for p in cols:
        r=bc.ComputeWorldBound(p).ComputeAlignedRange(); lo,hi=np.array(r.GetMin()),np.array(r.GetMax())
        if lo[0]<c[0]+0.03 and hi[0]>c[0]-0.03 and lo[1]<c[1]+0.025 and hi[1]>c[1]-0.025 and hi[2]>0.70 and lo[2]<0.80:
            print("   under/near:",str(p.GetPath()),np.round(lo,4).tolist(),np.round(hi,4).tolist())
