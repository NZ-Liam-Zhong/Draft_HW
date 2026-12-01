import sys, numpy as np
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); m = st.GetPrimAtPath("/root/Deformables/adhesive_label")
P = np.array(m.GetAttribute("points").Get()); R = np.array(m.GetAttribute("omniphysics:restShapePoints").Get())
T = np.array(m.GetAttribute("omniphysics:restTriVtxIndices").Get())
print("n pts", len(P), len(R), "max |P-R| mm", round(float(np.abs(P - R).max() * 1e3), 3))
def edges(X):
    e = set()
    for a, b, c in T: e |= {tuple(sorted(p)) for p in ((a, b), (b, c), (a, c))}
    e = np.array(sorted(e)); return e, np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1)
e, lp = edges(P); _, lr = edges(R)
s = lp / lr - 1; print("edge strain: max", round(float(np.abs(s).max()), 5), "mean", round(float(np.abs(s).mean()), 6))
n = lambda X: np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
nP, nR = n(P), n(R); nP /= np.linalg.norm(nP, axis=1)[:, None]; nR /= np.linalg.norm(nR, axis=1)[:, None]
print("tri normal z range P", round(float(nP[:, 2].min()), 3), round(float(nP[:, 2].max()), 3), "R", round(float(nR[:, 2].min()), 3), round(float(nR[:, 2].max()), 3))
