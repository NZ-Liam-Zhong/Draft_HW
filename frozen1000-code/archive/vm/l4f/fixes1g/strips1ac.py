# L1 kabsch strip placement vs the goal's (in-session) strip poses: strips.py BUNDLE_USDA RUNDIR
import sys,json,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); run=sys.argv[2]; g=json.load(open(run+"/goal.json")); xc=UsdGeom.XformCache()
def kabsch(A,B):
    ca,cb=A.mean(0),B.mean(0); H=(A-ca).T@(B-cb); U,S,Vt=np.linalg.svd(H); d=np.sign(np.linalg.det(Vt.T@U.T))
    R=Vt.T@np.diag([1,1,d])@U.T; return R, cb-R@ca
m=json.load(open(sys.argv[1].rsplit("/",1)[0]+"/manifest.json"))
for d in m["mechanisms"]:
    if d["type"]!="seal": continue
    bag=d["params"]["bag"]; nm=bag.split("/")[-1]
    if nm not in g.get("deformable_points",{}): continue
    pr=st.GetPrimAtPath(bag); L=np.array(pr.GetAttribute("points").Get(),float); M=np.array(xc.GetLocalToWorldTransform(pr)); S0=L@M[:3,:3]+M[3,:3]
    W=np.load(run+"/"+g["deformable_points"][nm]["file"])
    for c in st.GetPrimAtPath("/root/Mechanisms/"+d["name"]).GetChildren():
        if c.GetTypeName()!="Xform": continue
        bp=np.array(xc.GetLocalToWorldTransform(c))[3,:3]
        idx=np.argsort(np.linalg.norm(S0-bp,axis=1))[:8]; R,t=kabsch(S0[idx],W[idx]); p1=R@bp+t
        key=str(c.GetPath()); gp=g["poses"].get(key)
        # where the strip sits relative to the nearest goal-film lip vertex
        dn=np.linalg.norm(W-p1,axis=1).min()
        print(f"{key:40s} L1pos={np.round(p1,4)} nearest_film={dn*1000:.1f}mm goalpose={'%.1fmm off' % (np.linalg.norm(np.array(gp[:3])-p1)*1000) if gp else 'none'}")
