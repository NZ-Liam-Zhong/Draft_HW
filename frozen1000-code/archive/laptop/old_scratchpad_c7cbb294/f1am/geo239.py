import json,sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); g=json.load(open(sys.argv[2]))
cache=UsdGeom.XformCache()
def wpts(path):
    p=st.GetPrimAtPath(path); pts=np.array(UsdGeom.PointBased(p).GetPointsAttr().Get()); M=np.array(cache.GetLocalToWorldTransform(p)).T
    return (M[:3,:3]@pts.T).T+M[:3,3]
def wpos(path):
    M=np.array(cache.GetLocalToWorldTransform(st.GetPrimAtPath(path))).T; return M[:3,3]
for sl in ["active_pink_sleeve","empty_pink_sleeve"]:
    P=wpts(f"/root/Deformables/{sl}"); off=np.array(g["poses"][sl][:3]); Pg=P+off
    print(sl,"start bbox",P.min(0).round(4),P.max(0).round(4),"goal bbox",Pg.min(0).round(4),Pg.max(0).round(4))
    # PCA axis
    c=Pg.mean(0); u,s,vt=np.linalg.svd(Pg[:,:2]-c[:2]); ax=vt[0]; print("  long axis",ax.round(3),"len",np.ptp((Pg[:,:2]-c[:2])@ax).round(4),"width",np.ptp((Pg[:,:2]-c[:2])@vt[1]).round(4))
    for i in range(3):
        for t in ["bottom","top"]:
            q=wpos(f"/root/Mechanisms/{sl}_seal/{t}_{i}")+off
            print("   strip",t,i,"goal",q.round(4),"along",((q[:2]-c[:2])@ax).round(4),"across",((q[:2]-c[:2])@vt[1]).round(4))
    for pen,pp in g["poses"].items():
        if "pen" in pen:
            q=np.array(pp[:3]); d=((q[:2]-c[:2])@ax, (q[:2]-c[:2])@vt[1])
            if abs(d[1])<0.04 and abs(d[0])<0.12: print("   pen",pen,np.round(d,4),"z",pp[2])
# what is under each sleeve at goal: bodies with xy inside goal bbox
