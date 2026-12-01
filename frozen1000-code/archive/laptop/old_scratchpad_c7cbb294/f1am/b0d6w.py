import json,sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); g=json.load(open(sys.argv[2])); d=json.load(open(sys.argv[3]))
def R(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
B=np.array(d["bag_1"]); c=B.mean(0); u,s,vt=np.linalg.svd(B-c); n=vt[2]
for k in ["band_01","band_02"]:
    p=st.GetPrimAtPath(f"/root/Deformables/{k}"); pts=np.array(UsdGeom.PointBased(p).GetPointsAttr().Get())
    M=np.array(UsdGeom.XformCache().GetLocalToWorldTransform(p)).T; W=(M[:3,:3]@pts.T).T+M[:3,3]
    pose=g["poses"][k]; Wg=(R(pose[3:])@W.T).T+np.array(pose[:3])
    r=Wg-c; print(k,"xform identity",np.allclose(M,np.eye(4)),"written centre",Wg.mean(0).round(4),"a",(r@vt[0]).min().round(3),(r@vt[0]).max().round(3),"b",(r@vt[1]).min().round(3),(r@vt[1]).max().round(3),"h",(r@n).min().round(4),(r@n).max().round(4))
    F=np.array(d[k]); print("   final centre",F.mean(0).round(4),"drop",(Wg.mean(0)-F.mean(0)).round(4))
p=st.GetPrimAtPath("/root/Deformables/bag_1"); pts=np.array(UsdGeom.PointBased(p).GetPointsAttr().Get())
pose=g["poses"]["bag_1"]; Bw=(R(pose[3:])@pts.T).T+np.array(pose[:3]); cw=Bw.mean(0); u,s,vt2=np.linalg.svd(Bw-cw); n2=vt2[2]
print("bag_1 written centre",cw.round(4),"n",n2.round(3),"film h",((Bw-cw)@n2).min().round(4),((Bw-cw)@n2).max().round(4),"settled centre",c.round(4),"shift",(c-cw).round(4))
for k in ["band_01","band_02","band_03","band_04"]:
    q=st.GetPrimAtPath(f"/root/Deformables/{k}"); W=np.array(UsdGeom.PointBased(q).GetPointsAttr().Get()); pz=g["poses"][k]; Wg=(R(pz[3:])@W.T).T+np.array(pz[:3])
    r=Wg-cw; fa=(Bw-cw)@vt2[0]; fb=(Bw-cw)@vt2[1]; fh=(Bw-cw)@n2; a=r@vt2[0]; b=r@vt2[1]; h=r@n2; ins=0
    for j in range(len(Wg)):
        m=(abs(fa-a[j])<0.012)&(abs(fb-b[j])<0.012)
        if m.any() and (fh[m]>h[j]).any() and (fh[m]<h[j]).any(): ins+=1
    print(k,"vs written bag: h",h.min().round(4),h.max().round(4),"a",a.min().round(3),a.max().round(3),"film both sides",ins,"/",len(Wg))
