"""cloth_signed_gap.py <scene.usda> <cloth prim> [suffix]: signed distance of each TetMesh's bottom vertices to the
cloth's triangles (+ = above), with both restOffsets."""
import sys, numpy as np
sys.path.insert(0, "/home/rss/rss/dev/foam/dev_exp")
from rss_isaac_export.soft_inset import _closest_dist
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); suf = sys.argv[3] if len(sys.argv) > 3 else "_00"
cloth = [p for p in st.Traverse() if p.GetName() == sys.argv[2] and p.GetTypeName() == "Mesh"][0]
m = UsdGeom.Mesh(cloth); cp = np.asarray(m.GetPointsAttr().Get(), float)
fi = np.asarray(m.GetFaceVertexIndicesAttr().Get()); fc = np.asarray(m.GetFaceVertexCountsAttr().Get())
tris = []
k = 0
for c in fc:
    f = fi[k:k + c]; k += c
    for i in range(1, c - 1):
        tris.append((f[0], f[i], f[i + 1]))
tris = np.asarray(tris)
print("cloth", len(cp), "verts", len(tris), "tris; restOffset", cloth.GetAttribute("physxCollision:restOffset").Get())
for p in st.Traverse():
    if p.GetTypeName() != "TetMesh" or not (p.GetName().endswith(suf) or p.GetName() == "foam_insert"):
        continue
    x = np.asarray(UsdGeom.TetMesh(p).GetPointsAttr().Get(), float)
    lo = x[x[:, 2] <= x[:, 2].min() + 1e-3]
    g = []
    for v in lo:
        pp = np.repeat(v[None], len(tris), 0)
        d = _closest_dist(pp, cp[tris[:, 0]], cp[tris[:, 1]], cp[tris[:, 2]])
        j = int(d.argmin())
        n = np.cross(cp[tris[j, 1]] - cp[tris[j, 0]], cp[tris[j, 2]] - cp[tris[j, 0]]); n /= np.linalg.norm(n)
        n *= 1 if n[2] >= 0 else -1
        g.append(np.sign(np.dot(v - cp[tris[j, 0]], n)) * d[j])
    g = np.asarray(g)
    r = p.GetAttribute("physxCollision:restOffset").Get()
    print("%-24s restOffset %.3f mm  signed gap to cloth min %.3f med %.3f mm" % (p.GetName(), r * 1e3, g.min() * 1e3, np.median(g) * 1e3))
