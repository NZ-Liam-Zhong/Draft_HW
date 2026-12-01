# fixer1am: re-pose bands (translation only) onto their bag's local mid-plane, cluster centred along the bag long axis
import json,sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); g=json.load(open(sys.argv[2])); t=json.load(open(sys.argv[3])); out=sys.argv[4]
def R(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def posed(name):
    p=st.GetPrimAtPath(f"/root/Deformables/{name}"); W=np.array(UsdGeom.PointBased(p).GetPointsAttr().Get()); pz=g["poses"][name]
    return (R(pz[3:])@W.T).T+np.array(pz[:3])
pairs={}
for c in t["success"]["checks"]:
    a=c["args"]; 
    if c["measure"]=="containment" and a.get("a","").startswith("band_"): pairs.setdefault(a["b"],[]).append(a["a"])
rep={}
for bag,bands in pairs.items():
    B=posed(bag); cw=B.mean(0); u,s,vt=np.linalg.svd(B-cw); A,Bv,n=vt[0],vt[1],vt[2]
    fa,fb,fh=(B-cw)@A,(B-cw)@Bv,(B-cw)@n
    BP={k:posed(k) for k in bands}
    allp=np.vstack(list(BP.values())); da=-(((allp-cw)@A).min()+((allp-cw)@A).max())/2  # centre cluster along long axis
    db=-(((allp-cw)@Bv).min()+((allp-cw)@Bv).max())/2
    for k,W in BP.items():
        r=W-cw; ac=(r@A).mean()+da; bc=(r@Bv).mean()+db
        m=(abs(fa-ac)<0.015)&(abs(fb-bc)<0.015); hs=np.sort(fh[m]); mid=(hs.min()+hs.max())/2; gap=hs.max()-hs.min()
        dh=mid-(r@n).mean()
        d=da*A+db*Bv+dh*n; pz=g["poses"][k]; pz[0]+=float(d[0]); pz[1]+=float(d[1]); pz[2]+=float(d[2])
        r2=W+d-cw; rep[k]={"bag":bag,"shift_m":np.round(d,4).tolist(),"local_film_gap_m":round(float(gap),4),"band_h_span":[round(float((r2@n).min()),4),round(float((r2@n).max()),4)],"film_h_local":[round(float(hs.min()),4),round(float(hs.max()),4)],"a_span":[round(float((r2@A).min()),3),round(float((r2@A).max()),3)],"bag_a_half":round(float(np.ptp(fa)/2),3)}
        print(k,rep[k])
g["_fixer1am"]={"what":"bands re-posed by translation only onto their bag's local film mid-plane (rebased flat film), each bag's band cluster centred along the bag axes; rotations unchanged","per_band":rep}
json.dump(g,open(out,"w"),indent=1)
