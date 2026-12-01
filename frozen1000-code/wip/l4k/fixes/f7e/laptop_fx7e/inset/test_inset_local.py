"""fixer 7e: soft-inset gap test. Two 6-tet-per-hex slabs (60 x 40 x 20 mm, 6x4x2 hexes) stacked with B's bottom 1.0 mm
inside A's top. Old shrink: both shrink by 0.7 mm per side -> the stack's top drops 1.0 mm... and A-B gap 0.4 mm but
B's top falls 1.4 mm and A's bottom lifts 0.7 mm off the floor. Local: no vertex inside the other, gap at the contact
<= clear + 1e-6, A's bottom and B's top unchanged, rest displaced like the points (strain-free)."""
import sys
import numpy as np
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else ".")
import soft_inset as si

def slab(z0, nx=6, ny=4, nz=2, L=.06, W=.04, H=.02):
    v = np.array([((i / nx - .5) * L, (j / ny - .5) * W, z0 + k / nz * H) for i in range(nx + 1) for j in range(ny + 1) for k in range(nz + 1)])
    ix = lambda i, j, k: (i * (ny + 1) + j) * (nz + 1) + k
    t = []
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                a, b, c, d, e, f, g, h = [ix(i + di, j + dj, k + dk) for di, dj, dk in [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1)]]
                t.extend([(a,b,d,h),(a,d,c,h),(a,c,g,h),(a,g,e,h),(a,e,f,h),(a,f,b,h)])
    return v, np.array(t)
A, ta = slab(0.0); B, tb = slab(0.019)
# B rotated 30 deg about z (so its vertices land inside A's faces, not on A's nodes)
c = np.cos(np.radians(30)); s = np.sin(np.radians(30)); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
B = B @ Rz.T
bodies = {"A": (A, ta), "B": (B, tb)}
rests = {"A": A.copy(), "B": (B - B.mean(0)) @ Rz + B.mean(0) + [1, 0, 0]}  # B's rest in another frame (rotated back, moved)
clear = 4e-4
old_p, old_r, old_rep = si.inset_overlaps(bodies, clear, rests)
new_p, new_r, rep = si.inset_local(bodies, clear, rests)
Ap, Bp = new_p.get("A", A), new_p.get("B", B)
fail = []
if si._inside(Ap, Bp, tb).any() or si._inside(Bp, Ap, ta).any():
    fail.append("vertices still inside")
if abs(Ap[:, 2].min() - 0.0) > 1e-9: fail.append(f"A bottom moved {Ap[:,2].min()}")
if abs(Bp[:, 2].max() - B[:, 2].max()) > 1e-9: fail.append(f"B top moved {Bp[:,2].max()-B[:,2].max()}")
gap_local = si.clearances({"A": (Ap, ta), "B": (Bp, tb)})["A"]
if gap_local > clear + 1e-6: fail.append(f"gap {gap_local}")
# strain-free: edge lengths of new points == edge lengths of new rest
for n, (P, T) in (("A", (Ap, ta)), ("B", (Bp, tb))):
    if n in new_r:
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 3]], T[:, [0, 3]]])
        lp = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); lr = np.linalg.norm(new_r[n][E[:, 0]] - new_r[n][E[:, 1]], axis=1)
        if np.abs(lp - lr).max() > 1e-9: fail.append(f"{n} strained {np.abs(lp-lr).max()}")
oA, oB = old_p.get("A", A), old_p.get("B", B)
print("old shrink: A bottom lift %.2f mm, B top drop %.2f mm, gap %.3f mm" % (oA[:, 2].min() * 1e3, (B[:, 2].max() - oB[:, 2].max()) * 1e3,
      si.clearances({"A": (oA, ta), "B": (oB, tb)})["A"] * 1e3))
print("local:      A bottom lift %.2f mm, B top drop %.2f mm, gap %.3f mm, report %s" % (Ap[:, 2].min() * 1e3, (B[:, 2].max() - Bp[:, 2].max()) * 1e3, gap_local * 1e3, rep["bodies"]))
print("PASS" if not fail else "FAIL " + "; ".join(fail))
sys.exit(1 if fail else 0)
