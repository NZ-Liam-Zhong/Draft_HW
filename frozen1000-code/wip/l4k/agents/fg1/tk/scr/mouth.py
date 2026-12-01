import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for path in sys.argv[2:]:
    m = UsdGeom.Mesh(st.GetPrimAtPath(path)); P = np.array(m.GetPointsAttr().Get()); cnt = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get())
    E = {}; o = 0
    for c in cnt:
        f = idx[o:o + c]; o += c
        for i in range(c):
            e = tuple(sorted((f[i], f[(i + 1) % c]))); E[e] = E.get(e, 0) + 1
    bv = np.unique([v for e, n in E.items() if n == 1 for v in e])
    c0 = P.mean(0)
    print(path, 'n', len(P), 'boundary', len(bv), 'centre', c0.round(4), 'mouth centre', P[bv].mean(0).round(4) if len(bv) else None, 'lo', P.min(0).round(4), 'hi', P.max(0).round(4))
