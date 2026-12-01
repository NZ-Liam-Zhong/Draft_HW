# compare goal deformable points (world) with bundle initial points (world): python dpts.py BUNDLE_USDA RUNDIR
import sys,json,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); run=sys.argv[2]
g=json.load(open(run+"/goal.json"))
xc=UsdGeom.XformCache()
idx={p.GetName():p for p in st.Traverse() if p.IsA(UsdGeom.PointBased)}
for b,spec in sorted(g.get("deformable_points",{}).items()):
    P=np.load(run+"/"+spec["file"]); pr=idx.get(b)
    if pr is None: print(b,"no prim"); continue
    L=np.array(UsdGeom.PointBased(pr).GetPointsAttr().Get(),float)
    M=np.array(xc.GetLocalToWorldTransform(pr)); W=L@M[:3,:3]+M[3,:3]
    if len(W)!=len(P): print(b,"n mismatch",len(W),len(P)); continue
    d=P-W; n=np.linalg.norm(d,axis=1)
    print(f"{b:14s} n={len(P)} mean_d={np.round(d.mean(0)*1000,1)} std={np.round(d.std(0)*1000,1)} max={n.max()*1000:.1f}mm  z0[{W[:,2].min():.3f},{W[:,2].max():.3f}] z1[{P[:,2].min():.3f},{P[:,2].max():.3f}] xform_t={np.round(M[3,:3],3)}")
