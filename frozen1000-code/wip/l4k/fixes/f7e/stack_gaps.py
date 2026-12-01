import sys, numpy as np
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
P = {}
for p in st.Traverse():
    if p.GetTypeName()=='TetMesh' and 'packaged' in str(p.GetPath()):
        from pxr import UsdGeom
        xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        pts = np.array([xf.Transform(v) for v in p.GetAttribute('points').Get()])
        P[p.GetName()] = pts
for n, q in sorted(P.items(), key=lambda kv: kv[1][:,2].min()):
    c = q.mean(0)
    print(f"{n:14s} c=({c[0]:+.3f},{c[1]:.3f}) z[{q[:,2].min():.4f},{q[:,2].max():.4f}] h={np.ptp(q[:,2])*1000:.1f}mm")
# vertical gap: for each vertex of upper body, the top of any other body within 6mm xy below it
names = list(P)
print('pair gaps (upper bottom-ish vertices vs lower top vertices within 8 mm xy):')
for a in names:
    A = P[a]; bot = A[A[:,2] < A[:,2].min()+0.006]
    for b in names:
        if a==b: continue
        B = P[b]; top = B[B[:,2] > B[:,2].max()-0.006]
        if B[:,2].mean() >= A[:,2].mean(): continue
        d = np.linalg.norm(bot[:,None,:2]-top[None,:,:2],axis=2)
        m = d < 0.008
        if m.sum()==0: continue
        gz = (bot[:,None,2]-top[None,:,2])[m]
        print(f"  {a} on {b}: n={m.sum()} gap med {np.median(gz)*1000:.2f} min {gz.min()*1000:.2f} max {gz.max()*1000:.2f} mm")
