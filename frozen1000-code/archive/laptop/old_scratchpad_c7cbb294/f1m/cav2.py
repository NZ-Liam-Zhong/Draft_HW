import json,numpy as np
from pxr import Usd,UsdGeom
from scipy.spatial.transform import Rotation as Rr
D="/home/test/rss/fixes1c/egoinfinity__7ea35b0d99a940c7837851d9715e0339"
st=Usd.Stage.Open(D+"/film/isaac/scene.usda")
ti=json.load(open(D+"/twin/twin_info.json"))["bodies"]; ov=json.load(open(D+"/twin/twin_info_overrides.json"))["bodies"]
g=json.load(open(D+"/ref_doab/goal.json"))["poses"]
def T(p,q): M=np.eye(4); M[:3,:3]=Rr.from_quat(q).as_matrix(); M[:3,3]=p; return M
def yaw(M): return np.degrees(np.arctan2(M[1,0],M[0,0]))
for i in range(1,9):
    c=f"case_{i:02d}"; n=f"insert_{i:02d}"
    pts=np.array(st.GetPrimAtPath(f"/root/Deformables/{c}").GetAttribute("points").Get(),float)
    S=T(ti[c]["pose"],ti[c]["quat"])
    P=T(g[c][:3],g[c][3:]) if c in g else np.eye(4)
    cur=pts@P[:3,:3].T+P[:3,3]
    ca,cb=pts.mean(0),cur.mean(0); U,_,Vt=np.linalg.svd((pts-ca).T@(cur-cb)); Dg=np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); R=Vt.T@Dg@U.T
    F=np.eye(4); F[:3,:3]=R@S[:3,:3]; F[:3,3]=R@(S[:3,3]-ca)+cb
    cav=np.array(ov[c]["cavity"]); 
    io=np.array(g[n][:3]) if n in g else None
    L=np.linalg.inv(F)@np.r_[io,1]
    # insert extent check: insert skin points local
    inside=np.all((L[:3]>=cav[:3]-1e-3)&(L[:3]<=cav[3:]+1e-3))
    print(c,"frame",F[:3,3].round(4),"yaw%.1f"%yaw(F),"| ins",io.round(4),"yaw%.1f"%yaw(T(g[n][:3],g[n][3:])),"local",L[:3].round(4),"IN" if inside else "OUT","| case z",cur[:,2].min().round(4),cur[:,2].max().round(4))
