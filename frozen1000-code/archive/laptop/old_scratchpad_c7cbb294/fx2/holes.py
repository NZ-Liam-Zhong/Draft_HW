"""holes.py USDA PRIMROOT... : boundary loops of each mesh under the roots (a hang hole = an interior boundary loop), plus
whether the mesh has a collision / deformable API. (fixer2)"""
import sys, collections
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
for root in sys.argv[2:]:
    for p in Usd.PrimRange(st.GetPrimAtPath(root)):
        if not p.IsA(UsdGeom.Mesh): continue
        m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); cnt = m.GetFaceVertexCountsAttr().Get(); idx = m.GetFaceVertexIndicesAttr().Get()
        E = collections.Counter(); k = 0
        for c in cnt:
            f = idx[k:k + c]; k += c
            for i in range(c): E[tuple(sorted((f[i], f[(i + 1) % c])))] += 1
        bnd = [e for e, n in E.items() if n == 1]
        adj = collections.defaultdict(list)
        for a, b in bnd: adj[a].append(b); adj[b].append(a)
        seen = set(); loops = []
        for v in adj:
            if v in seen: continue
            stack = [v]; comp = []
            while stack:
                u = stack.pop()
                if u in seen: continue
                seen.add(u); comp.append(u); stack += adj[u]
            loops.append(comp)
        info = []
        for L in loops:
            Q = P[L]; info.append((len(L), np.round(Q.mean(0), 3).tolist(), round(float(np.ptp(Q[:, 0])), 3), round(float(np.ptp(Q[:, 2])), 3)))
        print(p.GetPath(), "verts", len(P), "apis", [a for a in p.GetAppliedSchemas() if "Physics" in a or "Deform" in a or "Collision" in a][:4], "boundary loops", len(loops), info[:4])
