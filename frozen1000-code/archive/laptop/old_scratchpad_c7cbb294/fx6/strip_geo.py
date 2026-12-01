# strip_geo.py USDA BODYPATH : collision points of a body in its own frame; PCA axes, extents, centre
import sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); body=st.GetPrimAtPath(sys.argv[2])
bx=UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0); binv=bx.GetInverse()
P=[]
for p in Usd.PrimRange(body):
    if p.HasAPI(UsdPhysics.CollisionAPI) and p.IsA(UsdGeom.Mesh):
        m=UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)*binv
        for v in UsdGeom.Mesh(p).GetPointsAttr().Get(): P.append(list(m.Transform(v)))
P=np.array(P); print("n",len(P),"bbox lo",P.min(0).round(4),"hi",P.max(0).round(4))
c=P[:,:2].mean(0); X=P[:,:2]-c; w,V=np.linalg.eigh(X.T@X)
long=V[:,1]; long*=np.sign(long[1]); short=np.array([-long[1],long[0]])
print("xy centroid",c.round(4),"long axis",long.round(4),"angle deg from +y",np.degrees(np.arctan2(-long[0],long[1])).round(2))
pl=P[:,:2]@long; ps=P[:,:2]@short
print("long extent",pl.min().round(4),pl.max().round(4),"short extent",ps.min().round(4),ps.max().round(4),"half widths",((pl.max()-pl.min())/2).round(4),((ps.max()-ps.min())/2).round(4))
print("origin offset along short",(-(ps.min()+ps.max())/2).round(5),"along long",(-(pl.min()+pl.max())/2).round(5))
