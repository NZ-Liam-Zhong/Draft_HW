import sys,numpy as np
from pxr import Usd,UsdGeom
xc=UsdGeom.XformCache()
for f in sys.argv[1:]:
    st=Usd.Stage.Open(f); xc=UsdGeom.XformCache()
    for pr in st.Traverse():
        if pr.IsA(UsdGeom.PointBased) and pr.GetName().startswith(("stock_bag","bag_")):
            L=np.array(UsdGeom.PointBased(pr).GetPointsAttr().Get(),float); M=np.array(xc.GetLocalToWorldTransform(pr)); W=L@M[:3,:3]+M[3,:3]
            print(f[-40:-11] if False else f.split("/")[-3], pr.GetName(), "x[%.3f,%.3f] y[%.3f,%.3f] z[%.4f,%.4f] zp90 %.4f"%(W[:,0].min(),W[:,0].max(),W[:,1].min(),W[:,1].max(),W[:,2].min(),W[:,2].max(),np.percentile(W[:,2],90)))
