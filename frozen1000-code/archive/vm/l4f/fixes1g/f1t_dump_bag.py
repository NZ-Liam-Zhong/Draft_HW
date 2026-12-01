import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); out = {}
for b in ("plastic_bag_1", "plastic_bag_2"):
    p = st.GetPrimAtPath(f"/root/Deformables/{b}")
    out[b+"_rest"] = np.asarray(p.GetAttribute("omniphysics:restShapePoints").Get())
    out[b+"_pts"] = np.asarray(UsdGeom.Mesh(p).GetPointsAttr().Get())
    out[b+"_tri"] = np.asarray(p.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
np.savez(sys.argv[2], **out)
