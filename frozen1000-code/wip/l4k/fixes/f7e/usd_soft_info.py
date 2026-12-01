import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if p.GetTypeName() != 'TetMesh': continue
    pts = np.array(p.GetAttribute('points').Get())
    rs = p.GetAttribute('omniphysics:restShapePoints')
    rs = np.array(rs.Get()) if rs and rs.Get() is not None else None
    a = {n: p.GetAttribute(n).Get() for n in p.GetPropertyNames() if any(k in n.lower() for k in ('offset','young','density','iteration','bindpose','purposes','damping'))}
    ex = lambda q: (q.max(0)-q.min(0))
    msg = f"{p.GetPath()} n={len(pts)} ext={np.round(ex(pts),4)}"
    if rs is not None:
        msg += f" rest_ext={np.round(ex(rs),4)} ratio={ex(pts).max()/ex(rs).max():.4f} rms={np.sqrt(((pts-pts.mean(0))-(rs-rs.mean(0)))**2).mean():.5f}"
    print(msg); 
    if '--attrs' in sys.argv: print('   ', a, [s for s in p.GetAppliedSchemas()])
