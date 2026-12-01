# exported bag mesh: points extent, connected components, boundary loops (an open pouch has 1 loop = its mouth;
# a single sheet has 1 loop around its whole rim and ~zero thickness)
import sys, numpy as np
from collections import defaultdict
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); names = sys.argv[2:]
for p in st.Traverse():
    if not p.IsA(UsdGeom.Mesh) or not any(n == p.GetName() or ("/" + n + "/") in str(p.GetPath()) or str(p.GetPath()).endswith("/" + n) for n in names):
        continue
    m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); c = np.array(m.GetFaceVertexCountsAttr().Get()); I = np.array(m.GetFaceVertexIndicesAttr().Get())
    edges = defaultdict(int); k = 0
    for n in c:
        f = I[k:k + n]; k += n
        for a, b in zip(f, np.roll(f, -1)): edges[tuple(sorted((a, b)))] += 1
    bnd = [e for e, v in edges.items() if v == 1]
    # PCA thickness
    X = P - P.mean(0); s = np.linalg.svd(X, compute_uv=False) / np.sqrt(len(P))
    print(str(p.GetPath()), "pts", len(P), "faces", len(c), "boundary_edges", len(bnd), "extent", np.round(P.max(0) - P.min(0), 4), "pca_sd", np.round(s, 4))
