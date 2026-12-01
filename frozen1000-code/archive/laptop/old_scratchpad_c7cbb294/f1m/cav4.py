import json,numpy as np
from pxr import Usd
from scipy.spatial.transform import Rotation as Rr
D="/home/test/rss/fixes1c/egoinfinity__7ea35b0d99a940c7837851d9715e0339"
st=Usd.Stage.Open(D+"/film/isaac/scene.usda")
ti=json.load(open(D+"/twin/twin_info.json"))["bodies"]; g=json.load(open(D+"/ref_doab/goal.json"))["poses"]
cav=np.array(json.load(open(D+"/twin/twin_info_overrides.json"))["bodies"]["case_01"]["cavity"])
V=np.load(D+"/twin/assets/case_tets.npz")["vertices"]
def T(p,q): M=np.eye(4); M[:3,:3]=Rr.from_quat(q).as_matrix(); M[:3,3]=p; return M
def kab(A,B):
    ca,cb=A.mean(0),B.mean(0); U,_,Vt=np.linalg.svd((A-ca).T@(B-cb)); D_=np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); R=Vt.T@D_@U.T
    F=np.eye(4); F[:3,:3]=R; F[:3,3]=cb-R@ca; return F
for i in range(1,9):
    c=f"case_{i:02d}"; n=f"insert_{i:02d}"
    pts=np.array(st.GetPrimAtPath(f"/root/Deformables/{c}").GetAttribute("points").Get(),float)
    S=T(ti[c]["pose"],ti[c]["quat"]); posed=V@S[:3,:3].T+S[:3,3]
    rms=np.sqrt(((posed-pts)**2).sum(1).mean())
    F0=kab(V,pts)  # fitted start frame
    P=T(g[c][:3],g[c][3:]) if c in g else np.eye(4); cur=pts@P[:3,:3].T+P[:3,3]
    F=kab(V,cur)
    L=(np.linalg.inv(F)@np.r_[g[n][:3],1])[:3]
    print(c,"order-rms mm %.2f"%(rms*1e3),"fit-start dz vs spec mm %.2f"%((F0[2,3]-S[2,3])*1e3),"ins local (fitted frame)",(L*1e3).round(2),"IN" if np.all((L>=cav[:3]-1e-3)&(L<=cav[3:]+1e-3)) else "OUT")
