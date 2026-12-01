# overlap.py BUNDLE GOAL.json : goal-posed bodies (goal["poses"]) vs every other collider at its exported (start) pose.
# Colliders are convex (Cube/Cylinder/Capsule/Sphere/convex Mesh). Reports pairs whose hulls interpenetrate > 0.5 mm.
import sys, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf
from scipy.spatial import ConvexHull
B, G = sys.argv[1], json.load(open(sys.argv[2])); skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
m = json.load(open(B + "/manifest.json")); st = Usd.Stage.Open(B + "/" + m["stage"])
def M(p): return np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T  # column-vector 4x4
def pts(p):
    t = p.GetTypeName()
    if t == "Mesh": v = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(), float)
    elif t == "Cube": s = UsdGeom.Cube(p).GetSizeAttr().Get() / 2; v = np.array([[x, y, z] for x in (-s, s) for y in (-s, s) for z in (-s, s)])
    elif t in ("Cylinder", "Capsule"):
        g = UsdGeom.Cylinder(p) if t == "Cylinder" else UsdGeom.Capsule(p); r = g.GetRadiusAttr().Get(); h = g.GetHeightAttr().Get() / 2
        ax = "XYZ".index(g.GetAxisAttr().Get()); a = np.linspace(0, 2 * np.pi, 24, endpoint=False); v = []
        hh = [-h - r, -h, h, h + r] if t == "Capsule" else [-h, h]
        for z in hh:
            rr = r if abs(z) <= h + 1e-12 else r * 0.3
            for c in a:
                q = [rr * np.cos(c), rr * np.sin(c)]; q.insert(ax, z); v.append(q)
        v = np.array(v)
    elif t == "Sphere": r = UsdGeom.Sphere(p).GetRadiusAttr().Get(); v = np.random.default_rng(0).normal(size=(200, 3)); v = r * v / np.linalg.norm(v, axis=1)[:, None]
    else: return None
    T = M(p); return (np.c_[v, np.ones(len(v))] @ T.T)[:, :3]
bodies = {str(p.GetPath()): p for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)}
def owner(p):
    q = p
    while q and str(q.GetPath()) != "/":
        if str(q.GetPath()) in bodies: return str(q.GetPath())
        q = q.GetParent()
    return "static"
cols = []
for p in st.Traverse():
    if p.HasAPI(UsdPhysics.CollisionAPI) and p.IsActive():
        v = pts(p)
        if v is not None and len(v) >= 4: cols.append((owner(p), str(p.GetPath()), v))
def pose(x):
    T = np.eye(4); T[:3, :3] = np.array(Gf.Matrix3d(Gf.Rotation(Gf.Quatd(x[6], x[3], x[4], x[5])).GetQuat()).GetTranspose()) if False else np.array(Gf.Matrix4d().SetRotate(Gf.Quatd(x[6], Gf.Vec3d(x[3], x[4], x[5])))).T[:3, :3]
    T[:3, 3] = x[:3]; return T
moved = {}
for n, x in G["poses"].items():
    bp = next(b for b in bodies if b.endswith("/" + n)); moved[bp] = pose(x) @ np.linalg.inv(M(bodies[bp]))
def tx(o, v): return v if o not in moved else (np.c_[v, np.ones(len(v))] @ moved[o].T)[:, :3]
def depth(a, b):  # max penetration of hull(a) points into hull(b), sampling a's hull volume
    try: hb = ConvexHull(b)
    except Exception: return 0.0
    ha = ConvexHull(a); w = np.random.default_rng(1).dirichlet(np.ones(len(ha.vertices)), 3000) @ a[ha.vertices]
    s = np.vstack([a, w]); d = (s @ hb.equations[:, :3].T + hb.equations[:, 3]).max(1)
    return float(-d.min()) if d.min() < 0 else 0.0
res = []
for i, (oa, pa, va) in enumerate(cols):
    if oa not in moved: continue
    A = tx(oa, va); lo, hi = A.min(0), A.max(0)
    for ob, pb, vb in cols:
        if ob == oa or ob.rsplit("/", 1)[-1] in skip or oa.rsplit("/",1)[-1] in skip and False: continue
        Bv = tx(ob, vb)
        if (Bv.max(0) < lo).any() or (Bv.min(0) > hi).any(): continue
        d = max(depth(A, Bv), depth(Bv, A))
        if d > 5e-4: res.append((round(d * 1000, 2), oa, pa.rsplit("/", 2)[-2:], ob, pb.rsplit("/", 2)[-2:]))
for r in sorted(res, reverse=True)[:40]: print(r)
print("pairs >0.5mm:", len(res))
