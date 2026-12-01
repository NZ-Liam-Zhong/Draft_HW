import sys, numpy as np, json
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); out = {}
for path in sys.argv[2:]:
    p = st.GetPrimAtPath(path); P = np.array(UsdGeom.PointBased(p).GetPointsAttr().Get())
    out[path.split('/')[-1]] = {'c': P.mean(0).tolist(), 'lo': P.min(0).tolist(), 'hi': P.max(0).tolist()}
print(json.dumps(out))
