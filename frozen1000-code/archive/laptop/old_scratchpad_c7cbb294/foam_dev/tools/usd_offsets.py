import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if p.GetTypeName() != "TetMesh": continue
    pts = np.asarray(UsdGeom.TetMesh(p).GetPointsAttr().Get(), float)
    rest = np.asarray(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
    vel = p.GetAttribute("velocities").Get() if p.GetAttribute("velocities") else None
    print(p.GetName(), "rest", p.GetAttribute("physxCollision:restOffset").Get(), "contact", p.GetAttribute("physxCollision:contactOffset").Get(),
          "z %.4f-%.4f" % (pts[:,2].min()*1e3, pts[:,2].max()*1e3), "rest_th %.4f" % ((rest[:,2].max()-rest[:,2].min())*1e3),
          "cur_th %.4f" % ((pts[:,2].max()-pts[:,2].min())*1e3), "xy %.3f %.3f" % tuple(pts[:,:2].mean(0)*1e3), "vel", None if vel is None else np.abs(np.asarray(vel)).max())
