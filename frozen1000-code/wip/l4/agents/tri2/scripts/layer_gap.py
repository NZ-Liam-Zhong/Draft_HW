"""layer_gap.py <scene.usda> <prim name>: closest approach between sheet points that are >2 edges apart (layer gap)."""
import sys, numpy as np
from collections import deque
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if p.GetName() == sys.argv[2] and p.GetTypeName() == "Mesh":
        m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); F = np.array(m.GetFaceVertexIndicesAttr().Get()); C = np.array(m.GetFaceVertexCountsAttr().Get())
        xf = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); P = P @ xf[:3, :3] + xf[3, :3]
        adj = [set() for _ in P]; i = 0
        for c in C:
            f = F[i:i + c]; i += c
            for a in range(c):
                adj[f[a]].add(f[(a + 1) % c]); adj[f[(a + 1) % c]].add(f[a])
        from scipy.spatial import cKDTree
        t = cKDTree(P); pairs = t.query_pairs(0.01, output_type="ndarray")
        best = []
        for a, b in pairs:
            # BFS depth <= 2
            near = adj[a] | set().union(*[adj[x] for x in adj[a]])
            if b in near: continue
            best.append((np.linalg.norm(P[a] - P[b]), a, b))
        best.sort()
        for d, a, b in best[:40:4]: print(round(1000*d,2), np.round(P[a],4), np.round(P[b],4), len(adj[a]), len(adj[b]))
        print(p.GetPath(), len(P), "pts; closest non-neighbour pairs [mm]:", [round(1000 * d, 2) for d, _, _ in best[:8]],
                          "n<1mm", sum(1 for d, _, _ in best if d < 1e-3), "n<2mm", sum(1 for d, _, _ in best if d < 2e-3))
