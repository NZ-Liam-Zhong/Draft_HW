import json,sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
from scipy.spatial.transform import Rotation as R
from scipy.spatial import cKDTree
st=Usd.Stage.Open("staged/isaac/scene.usda"); xc=UsdGeom.XformCache()
rig=json.load(open(sys.argv[1])); G=np.load(sys.argv[2]); F=np.load(sys.argv[3])["pink_tube"] if len(sys.argv)>3 else None
BB=UsdGeom.BBoxCache(Usd.TimeCode.Default(),["default","proxy","guide","render"])
def samples(body):
    root=st.GetPrimAtPath(body); M0=np.array(xc.GetLocalToWorldTransform(root)).T; out=[]
    for p in Usd.PrimRange(root):
        if p!=root and p.HasAPI(UsdPhysics.RigidBodyAPI): continue
        if p.HasAPI(UsdPhysics.CollisionAPI) and p.IsA(UsdGeom.Gprim):
            b=BB.ComputeWorldBound(p); r=b.GetRange(); M=np.array(b.GetMatrix()).T; lo,hi=np.array(r.GetMin()),np.array(r.GetMax())
            n=[max(2,int((hi[i]-lo[i])/0.004)+1) for i in range(3)]
            g=np.array(np.meshgrid(*[np.linspace(lo[i],hi[i],n[i]) for i in range(3)])).reshape(3,-1).T
            out.append(g@M[:3,:3].T+M[:3,3])
    W=np.vstack(out); Rm=M0[:3,:3]/np.linalg.norm(M0[:3,:3],axis=0); L=(W-M0[:3,3])@Rm
    q=rig[body]; return L@R.from_quat(q[3:7]).as_matrix().T+np.array(q[:3])
for b in [k for k in rig if k.startswith("/root/Robots/Asset") or k.startswith("/root/Objects")]:
    S=samples(b); d=cKDTree(S).query(G)[0]; s=f"{b}: goal min {d.min()*1e3:.1f} mm, n<3mm {(d<0.003).sum()}"
    if F is not None: s+=f"; final min {cKDTree(S).query(F)[0].min()*1e3:.1f}"
    print(s)
