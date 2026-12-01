import sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); pr=st.GetPrimAtPath(sys.argv[2])
r=np.array(pr.GetAttribute("omniphysics:restShapePoints").Get(),float)
p=np.array(UsdGeom.Mesh(pr).GetPointsAttr().Get(),float)
tri=np.array(pr.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1,3)
fvi=np.array(UsdGeom.Mesh(pr).GetFaceVertexIndicesAttr().Get())
print("tris",len(tri),"faces",len(UsdGeom.Mesh(pr).GetFaceVertexCountsAttr().Get()))
np.savez(sys.argv[3],rest=r,pts=p,tri=tri)
for nm,X in (("rest",r),("pts",p)):
    c=X-X.mean(0); w,v=np.linalg.eigh(c.T@c); L=c@v[:,::-1]
    print(nm,"pca extents",np.ptp(L,0).round(4))
    h=np.round(L[:,2]*1000).astype(int); u,cn=np.unique(h,return_counts=True); print(" z-hist mm",list(zip(u,cn))[:40])
    print(" unique x",len(np.unique(np.round(L[:,0],4))),"unique y",len(np.unique(np.round(L[:,1],4))))
e=np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]; l=np.linalg.norm(r[e[:,0]]-r[e[:,1]],axis=1); print("edge len mm min/med/max",(l.min()*1e3).round(2),(np.median(l)*1e3).round(2),(l.max()*1e3).round(2))
# boundary edges
from collections import Counter
E=Counter(tuple(sorted(x)) for x in e.tolist()); b=[k for k,v in E.items() if v==1]; print("boundary edges",len(b),"nonmanifold",sum(1 for v in E.values() if v>2))
import scipy.sparse as sp, scipy.sparse.csgraph as cg
A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(r),)*2); print("components",cg.connected_components(A,directed=False)[0])
