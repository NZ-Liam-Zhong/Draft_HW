"""Run film agent's stackcollapse scan (film_reexport/diag/stackcollapse/scan.py logic, unchanged thresholds) on a start_change:
points := start npy (world -> mesh local). usage: scan_start.py BUNDLE_DIR START_DIR LABEL [--export] (--export: scan the export start instead)"""
import sys, json, numpy as np
from pxr import Usd, UsdGeom
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
bd, sd, label = sys.argv[1:4]; exp = "--export" in sys.argv
st = Usd.Stage.Open(bd + "/scene.usda")
sf = {} if exp else json.load(open(sd + "/start_film.json"))["deformable_points"]
out = []
for p in st.Traverse():
    r = p.GetAttribute("omniphysics:restShapePoints"); a = p.GetAttribute("points"); fi = p.GetAttribute("faceVertexIndices")
    if not (r and a and fi) or not r.Get() or not a.Get() or not fi.Get(): continue
    P = np.array(a.Get(), float); R = np.array(r.Get(), float)
    if P.shape != R.shape: continue
    if not exp:
        ps = str(p.GetPath()); n = p.GetName()
        key = n if n in sf else next((k for k in sf if len(ps.split("/")) > 3 and ps.split("/")[3] == k), None)
        if key is None: print("no start pts for", ps); continue
        W = np.load(sd + "/" + sf[key]["file"]).astype(float)
        X = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); Xi = np.linalg.inv(X)
        P = np.c_[W, np.ones(len(W))] @ Xi; P = P[:, :3]
    fc = p.GetAttribute("faceVertexCounts").Get(); idx = np.array(fi.Get())
    rows = []; cols = []; k = 0
    for c in fc:
        f = idx[k:k+c]; k += c; rows += list(f[:-1]); cols += list(f[1:])
    n = len(P); g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    nc, lab = connected_components(g, directed=False)
    if nc < 2: continue
    comps = [np.where(lab == i)[0] for i in range(nc)]; comps = [c for c in comps if len(c) >= 20]
    bad = 0; pairs = 0; worst = (0, 0); mind = 1
    for i in range(len(comps)):
        for j in range(i+1, len(comps)):
            ci, cj = comps[i], comps[j]
            a0, a1 = P[ci, :2].min(0), P[ci, :2].max(0); b0, b1 = P[cj, :2].min(0), P[cj, :2].max(0)
            ov = np.clip(np.minimum(a1, b1) - np.maximum(a0, b0), 0, None).prod()
            ar = min((a1-a0).prod(), (b1-b0).prod())
            if ar <= 0 or ov / ar < 0.5: continue
            rdz = abs(R[ci, 2].mean() - R[cj, 2].mean()); pdz = abs(P[ci, 2].mean() - P[cj, 2].mean())
            if rdz <= 0.0015: continue
            pairs += 1; mind = min(mind, pdz)
            if pdz < 0.3 * rdz:
                bad += 1
                if rdz - pdz > worst[0] - worst[1]: worst = (rdz, pdz)
    if pairs: out.append("%s\t%d\t%d\t%d\t%.4f\t%.4f\tmin_pdz=%.4f" % (p.GetPath().pathString, len(comps), pairs, bad, worst[0], worst[1], mind))
for o in out: print("%s\t%s" % (label, o))
if not out: print("%s\tNONE" % label)
