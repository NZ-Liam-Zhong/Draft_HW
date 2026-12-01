# goal link origins of rod ties (rigid with seg_000) + pocket test vs goal film pts
import sys,json,math
from pxr import Usd,UsdGeom,Gf
sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
scene,goal,pts,bag=sys.argv[1:5]; ties=sys.argv[5:]
st=Usd.Stage.Open(scene); g=json.load(open(goal)); P=npy.load(pts)
def W(p): return UsdGeom.Xformable(st.GetPrimAtPath(p)).ComputeLocalToWorldTransform(0)
for t in ties:
    m0=W(f'/root/Rods/{t}/seg_000'); inv=m0.GetInverse()
    x,y,z,qx,qy,qz,qw=g['poses'][t]
    G=Gf.Matrix4d().SetRotate(Gf.Quatd(qw,qx,qy,qz))*Gf.Matrix4d().SetTranslate(Gf.Vec3d(x,y,z)) if False else Gf.Matrix4d(Gf.Rotation(Gf.Quatd(qw,Gf.Vec3d(qx,qy,qz))),Gf.Vec3d(x,y,z))
    ok=0; out=[]
    for i in range(8):
        mi=W(f'/root/Rods/{t}/seg_{i:03d}')
        w=(mi*inv*G).ExtractTranslation()
        near=[p[2]-w[2] for p in P if math.hypot(p[0]-w[0],p[1]-w[1])<=0.012]
        pk=any(a>0 for a in near) and any(a<0 for a in near); ok+=pk
        out.append(f'{w[0]:.3f},{w[1]:.3f},{w[2]:.4f}{"" if pk else "X"}')
    print(t,ok,'/8',' '.join(out))
