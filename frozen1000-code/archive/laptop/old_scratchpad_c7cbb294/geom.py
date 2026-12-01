"""Initial-overlap analysis of rod capsules in an exported stage: capsule-capsule (other chains + unfiltered same-chain)
and capsule vs box colliders. usage: python geom.py scene.usda [chain-prefix-filter]"""
import sys, collections
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial import cKDTree
st = Usd.Stage.Open(sys.argv[1]); cache = UsdGeom.XformCache(0)
caps = []  # (chain, body, p0, p1, r)
boxes = []  # (path, body_or_None, M(4x4 world), half)
for p in st.Traverse():
    if p.IsA(UsdGeom.Capsule) and p.HasAPI(UsdPhysics.CollisionAPI) and p.GetParent().GetParent().GetCustomDataByKey("rss:rod_chain"):
        c = UsdGeom.Capsule(p); h = c.GetHeightAttr().Get(); r = c.GetRadiusAttr().Get()
        M = np.array(cache.GetLocalToWorldTransform(p)).T
        a = (M @ [0, 0, -h / 2, 1])[:3]; b = (M @ [0, 0, h / 2, 1])[:3]
        caps.append((str(p.GetParent().GetParent().GetPath()), str(p.GetParent().GetPath()), a, b, r))
    elif p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI):
        M = np.array(cache.GetLocalToWorldTransform(p)).T
        s = UsdGeom.Cube(p).GetSizeAttr().Get() or 2.0
        boxes.append((str(p.GetPath()), M, s / 2))
print("capsules", len(caps), "boxes", len(boxes))
def segdist(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c = d1 @ r; b = d1 @ d2; den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    if t < 0: t, s = 0.0, np.clip(-c / a, 0, 1)
    elif t > 1: t, s = 1.0, np.clip((b - c) / a, 0, 1)
    return np.linalg.norm(p1 + d1 * s - (p2 + d2 * t))
mids = np.array([(c[2] + c[3]) / 2 for c in caps]); L = max(np.linalg.norm(c[3] - c[2]) for c in caps)
tree = cKDTree(mids); pen = collections.defaultdict(float); npairs = collections.Counter()
seg_index = {c[1]: int(c[1].rsplit("_", 1)[1]) for c in caps}
nseg = collections.Counter(c[0] for c in caps)
for i, j in tree.query_pairs(L + 0.01):
    ci, cj = caps[i], caps[j]
    if ci[0] == cj[0]:
        n = nseg[ci[0]]; g = abs(seg_index[ci[1]] - seg_index[cj[1]]); g = min(g, n - g)
        if g <= 2: continue
    d = segdist(ci[2], ci[3], cj[2], cj[3]); depth = ci[4] + cj[4] - d
    if depth > 0:
        for c in (ci, cj): pen[c[0]] = max(pen[c[0]], depth); npairs[c[0]] += 1
print("chains with capsule-capsule overlap:", len(pen), "of", len(nseg))
for k, v in sorted(pen.items(), key=lambda x: -x[1])[:15]: print("  cc", k, "depth_mm", round(v * 1e3, 3), "pairs", npairs[k])
# vs boxes: sample points along capsule axis, signed distance to box
bpen = collections.defaultdict(lambda: (0.0, None))
for path, M, half in boxes:
    Minv = np.linalg.inv(M)
    sc = np.linalg.norm(M[:3, :3], axis=0); hx = half * sc  # half extents in world units
    R = M[:3, :3] / sc
    for c in caps:
        for t in np.linspace(0, 1, 5):
            x = c[2] + t * (c[3] - c[2]); lp = R.T @ (x - M[:3, 3])
            q = np.abs(lp) - hx
            sd = np.linalg.norm(np.maximum(q, 0)) + min(q.max(), 0)
            depth = c[4] - sd
            if depth > bpen[c[0]][0]: bpen[c[0]] = (depth, path)
print("chains overlapping a box:", len(bpen))
for k, v in sorted(bpen.items(), key=lambda x: -x[1][0])[:15]: print("  box", k, "depth_mm", round(v[0] * 1e3, 3), v[1])
