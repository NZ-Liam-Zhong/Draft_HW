"""Transfer soft-body goal npy from an old film mesh to a finer re-export of the same rest shape:
each new rest vertex -> closest old rest triangle (rest space, world) -> barycentric interpolation of the old goal points.
usage: remesh_goal.py OLD_USD NEW_USD GOAL_DIR OUT_DIR name1,name2,.."""
import sys, os, shutil, numpy as np
from pxr import Usd, UsdGeom
_S = {}
def mesh(usd, n):
    st = _S.setdefault(usd, Usd.Stage.Open(usd)); p = st.GetPrimAtPath("/root/Deformables/" + n); m = UsdGeom.Mesh(p)
    R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
    X = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); R = (np.c_[R, np.ones(len(R))] @ X)[:, :3]
    c = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get()); T = []; k = 0
    for n_ in c:
        f = idx[k:k+n_]; k += n_
        for j in range(1, n_-1): T.append((f[0], f[j], f[j+1]))
    return R, np.array(T)
def closest_bary(P, A, B, C):
    # Ericson closest point on triangle, vectorised over triangles for one point P
    ab, ac, ap = B-A, C-A, P-A
    d1, d2 = (ab*ap).sum(1), (ac*ap).sum(1); bp = P-B; d3, d4 = (ab*bp).sum(1), (ac*bp).sum(1); cp = P-C; d5, d6 = (ab*cp).sum(1), (ac*cp).sum(1)
    va = d3*d6 - d5*d4; vb = d5*d2 - d1*d6; vc = d1*d4 - d3*d2
    den = va+vb+vc; den[den == 0] = 1e-30; v = vb/den; w = vc/den; u = 1-v-w
    bary = np.stack([u, v, w], 1)
    bary = np.clip(bary, 0, None); bary /= bary.sum(1, keepdims=True)  # approx clamp for outside cases
    Q = bary[:, :1]*A + bary[:, 1:2]*B + bary[:, 2:]*C
    return bary, np.linalg.norm(Q - P, axis=1)
old, new, gd, od, names = sys.argv[1:6]; os.makedirs(od, exist_ok=True)
for f in os.listdir(gd):
    if not (f.endswith("_points.npy") and f[:-11] in names.split(",")): shutil.copy(gd + "/" + f, od + "/" + f)
for n in names.split(","):
    Ro, To = mesh(old, n); Rn, _ = mesh(new, n); N0 = np.load(gd + f"/{n}_points.npy"); assert len(N0) == len(Ro)
    A, B, C = Ro[To[:, 0]], Ro[To[:, 1]], Ro[To[:, 2]]; GA, GB, GC = N0[To[:, 0]], N0[To[:, 1]], N0[To[:, 2]]
    out = np.zeros((len(Rn), 3)); dmax = 0
    for i, P in enumerate(Rn):
        bary, d = closest_bary(P, A, B, C); t = int(np.argmin(d)); dmax = max(dmax, d[t]); b = bary[t]
        out[i] = b[0]*GA[t] + b[1]*GB[t] + b[2]*GC[t]
    np.save(od + f"/{n}_points.npy", out.astype(N0.dtype))
    # sanity: old verts map back
    print(n, "old", len(Ro), "new", len(Rn), "max rest dist to old surface mm", round(1000*dmax, 2),
          "bbox new", (out.max(0)-out.min(0)).round(4), "old", (N0.max(0)-N0.min(0)).round(4), "centroid shift mm", (1000*(out.mean(0)-N0.mean(0))).round(2))
