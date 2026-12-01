# per tie: worst link lateral distance (mm) to the nearest film pt above / below (pocket r=12 mm)
import sys,json,math
from pxr import Usd,UsdGeom,Gf
sys.path.insert(0,'/home/test/rss/agents/fg1/tk'); import npy
scene,goal=sys.argv[1:3]; pairs=sys.argv[3:]  # bag:npy:tie_a-tie_b
st=Usd.Stage.Open(scene); g=json.load(open(goal))
def W(p): return UsdGeom.Xformable(st.GetPrimAtPath(p)).ComputeLocalToWorldTransform(0)
for pr in pairs:
    bag,pts,ties=pr.split(':'); P=npy.load(pts)
    for t in ties.split(','):
        m0=W(f'/root/Rods/{t}/seg_000'); inv=m0.GetInverse()
        x,y,z,qx,qy,qz,qw=g['poses'][t]
        G=Gf.Matrix4d(Gf.Rotation(Gf.Quatd(qw,Gf.Vec3d(qx,qy,qz))),Gf.Vec3d(x,y,z))
        wa=wb=0
        for i in range(8):
            w=(W(f'/root/Rods/{t}/seg_{i:03d}')*inv*G).ExtractTranslation()
            da=min([math.hypot(p[0]-w[0],p[1]-w[1]) for p in P if p[2]>w[2]]+[1]); db=min([math.hypot(p[0]-w[0],p[1]-w[1]) for p in P if p[2]<w[2]]+[1])
            wa=max(wa,da); wb=max(wb,db)
        print(bag,t,f'above {wa*1000:.1f} below {wb*1000:.1f}', 'FRAGILE' if max(wa,wb)>0.008 else '')
