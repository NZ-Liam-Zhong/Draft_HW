"""colfix.py SCENE --bodies B... [--max 16] [--co 0.002] [--ro 0] [--iters N] [--kinematic B...] --note TEXT   (fixer2e, 2026-11-13)
Per-scene collider fix for parts that explode on contact (dynamic SDF-vs-SDF / hundreds of coarse hulls):
 * each listed dynamic body's collider pieces (collision_k meshes, in the body frame) are merged greedily into <= --max convex
   hulls: repeatedly merge the pair whose merged hull adds the least volume over the two hulls (so separate walls / blades stay
   separate pieces and concavities are not filled while cheaper merges exist);
 * the hulls are written as new Mesh colliders base_link/collision_f2e_k (approximation convexHull, contact/rest offsets set,
   same physics material binding as the old pieces); the old pieces get physics:collisionEnabled = false, approximation
   convexHull, and PhysxSDFMeshCollisionAPI removed from their apiSchemas (authored in the root layer; geometry untouched);
 * --iters sets physxRigidBody:solverPositionIterationCount on the listed bodies (backup only);
 * --hullonly bodies (containers whose wall pieces must not be merged) keep their pieces, each made convexHull without SDF + offsets;
 * --vhacd bodies: original pieces (concave, e.g. sdf) merged into one triangle-mesh collider with approximation convexDecomposition,
   maxConvexHulls --max, shrinkWrap (PhysX V-HACD keeps cavities that hull merging would fill); old pieces disabled as above;
 * --kinematic marks fixture bodies kinematic (only for fixtures that the task never moves).
Writes a JSON report of before/after piece counts and hull volumes to stdout."""
import sys, json, argparse, itertools
import numpy as np
from scipy.spatial import ConvexHull
from pxr import Usd, UsdGeom, Sdf, Gf, Vt

ap = argparse.ArgumentParser(); ap.add_argument("scene"); ap.add_argument("--bodies", nargs="*", default=[])
ap.add_argument("--max", type=int, default=16); ap.add_argument("--co", type=float, default=0.002); ap.add_argument("--ro", type=float, default=0.0)
ap.add_argument("--iters", type=int); ap.add_argument("--kinematic", nargs="*", default=[]); ap.add_argument("--note", required=True)
ap.add_argument("--dry", action="store_true"); ap.add_argument("--hullonly", nargs="*", default=[]); ap.add_argument("--tol", type=float, default=0.001)
ap.add_argument("--vhacd", nargs="*", default=[], help="bodies whose (concave) pieces are merged into ONE mesh collider, convexDecomposition <= --max hulls + shrinkWrap")
a = ap.parse_args()
st = Usd.Stage.Open(a.scene); xc = UsdGeom.XformCache(); L = st.GetRootLayer()

def api(p):
    m = p.GetMetadata("apiSchemas"); return list(m.GetAddedOrExplicitItems()) if m else []

def hull(P):
    try:
        h = ConvexHull(P); return P[h.vertices], h.volume
    except Exception:
        return P, 0.0

rep = {"note": a.note, "max": a.max, "contactOffset": a.co, "restOffset": a.ro, "guard_tol_m": a.tol, "bodies": {}}
# world-frame points of every enabled collider in the scene, per owning top-level asset (guard: merged hulls must not newly
# swallow geometry of other assets at the start pose, e.g. nested parts sitting in each other's cavities)
def owner(path): return "/".join(str(path).split("/")[:3])
WP = {}
for p in st.Traverse():
    if "PhysicsCollisionAPI" not in api(p) or not p.IsA(UsdGeom.Mesh): continue
    en = p.GetAttribute("physics:collisionEnabled")
    if en and en.HasAuthoredValue() and en.Get() is False: continue
    M = xc.GetLocalToWorldTransform(p); pts = UsdGeom.Mesh(p).GetPointsAttr().Get()
    if not pts: continue
    W = np.array([M.Transform(Gf.Vec3d(*v)) for v in pts], float)
    WP.setdefault(owner(p.GetPath()), []).append(W)
def depth(eqs, P):
    if len(P) == 0 or eqs is None: return 0.0
    d = -(P @ eqs[:, :3].T + eqs[:, 3]); return float(max(0.0, d.min(1).max()))
def eqs_of(P):
    try: return ConvexHull(P).equations
    except Exception: return None
for b in a.bodies:
    bp = st.GetPrimAtPath(b); assert bp and "PhysicsRigidBodyAPI" in api(bp), b
    BW = xc.GetLocalToWorldTransform(bp); inv = BW.GetInverse()
    pieces, olds, mat = [], [], None
    for p in Usd.PrimRange(bp):
        if p == bp: continue
        if "PhysicsRigidBodyAPI" in api(p): continue
        if "PhysicsCollisionAPI" not in api(p) or p.GetName().startswith("collision_f2e"): continue
        en = p.GetAttribute("physics:collisionEnabled")
        if en and en.HasAuthoredValue() and en.Get() is False: continue
        assert p.IsA(UsdGeom.Mesh), f"non-mesh collider {p.GetPath()}"
        M = xc.GetLocalToWorldTransform(p) * inv
        pts = np.array([M.Transform(Gf.Vec3d(*v)) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()], float)
        hv, vol = hull(pts); pieces.append([hv, vol]); olds.append(p)
        if mat is None:
            r = p.GetRelationship("material:binding:physics")
            if r and r.GetTargets(): mat = r.GetTargets()[0]
    n0 = len(pieces); v0 = sum(v for _, v in pieces)
    allp = np.vstack([q[0] for q in pieces]); lo, hi = allp.min(0) - 0.01, allp.max(0) + 0.01
    nb = [np.array([inv.Transform(Gf.Vec3d(*x)) for x in W], float) for o, Ws in WP.items() if o != owner(b) for W in Ws]
    NB = np.vstack(nb) if nb else np.zeros((0, 3)); NB = NB[np.all((NB > lo) & (NB < hi), 1)]
    # greedy merge by least added hull volume, refusing merges that newly swallow other assets' geometry (> tol)
    C = [[i] for i in range(n0)]; H = [p[0] for p in pieces]; V = [p[1] for p in pieces]
    D = [depth(eqs_of(h), NB) for h in H]; refused = 0
    cost = {}
    def pc(i, j):
        P = np.vstack([H[i], H[j]]); hv, vol = hull(P); dd = depth(eqs_of(hv), NB) if len(NB) else 0.0
        c = vol - V[i] - V[j] if dd <= max(D[i], D[j]) + a.tol else float("inf")
        return c, hv, vol, dd
    alive = set(range(n0))
    if len(alive) > a.max:
        for i, j in itertools.combinations(sorted(alive), 2): cost[(i, j)] = pc(i, j)
    while len(alive) > a.max:
        (i, j), (c, hv, vol, dd) = min(cost.items(), key=lambda kv: kv[1][0])
        if c == float("inf"): break
        k = len(H); H.append(hv); V.append(vol); D.append(dd); C.append(C[i] + C[j])
        alive -= {i, j}; cost = {pq: v for pq, v in cost.items() if i not in pq and j not in pq}
        for m in alive: cost[(m, k)] = pc(m, k)
        alive.add(k)
    v1 = sum(V[k] for k in alive)
    rep["bodies"][b] = {"pieces_before": n0, "pieces_after": len(alive), "hull_volume_sum_before_cm3": round(v0 * 1e6, 3),
                        "hull_volume_sum_after_cm3": round(v1 * 1e6, 3), "material": str(mat) if mat else None,
                        "guard_points": int(len(NB)), "max_swallow_depth_mm": round(1000 * max(D[k] for k in alive), 2)}
    if a.dry: continue
    for p in olds:
        p.GetAttribute("physics:collisionEnabled").Set(False) if p.GetAttribute("physics:collisionEnabled") else p.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(False)
        p.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexHull")
        items = [x for x in api(p) if x != "PhysxSDFMeshCollisionAPI"]
        p.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(items))
    for n, k in enumerate(sorted(alive)):
        P = H[k]; h = ConvexHull(P)
        m = UsdGeom.Mesh.Define(st, bp.GetPath().AppendChild(f"collision_f2e_{n}"))
        m.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, v)) for v in P]))
        m.GetFaceVertexCountsAttr().Set(Vt.IntArray([3] * len(h.simplices)))
        # orient triangles outward
        cen = P.mean(0); idx = []
        for s, eq in zip(h.simplices, h.equations):
            tri = P[s]; nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            idx += list(map(int, s if np.dot(nrm, eq[:3]) > 0 else s[::-1]))
        m.GetFaceVertexIndicesAttr().Set(Vt.IntArray(idx))
        m.CreatePurposeAttr().Set("guide"); m.CreateVisibilityAttr().Set("invisible")
        q = m.GetPrim(); q.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI", "PhysxCollisionAPI"]))
        q.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(True)
        q.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexHull")
        q.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(a.co)
        q.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(a.ro)
        q.SetCustomDataByKey("fixer2e", f"colfix: {len(C[k])} original pieces merged; {a.note}")
        if mat:
            q.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI", "PhysxCollisionAPI", "MaterialBindingAPI"]))
            q.CreateRelationship("material:binding:physics").SetTargets([mat])
    if a.iters: bp.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(a.iters)
for b in a.vhacd:
    bp = st.GetPrimAtPath(b); inv = xc.GetLocalToWorldTransform(bp).GetInverse(); PT, FC, FI, n = [], [], [], 0
    for p in Usd.PrimRange(bp):
        if p == bp or "PhysicsCollisionAPI" not in api(p) or p.GetName().startswith("collision_f2e"): continue
        en = p.GetAttribute("physics:collisionEnabled")
        if en and en.HasAuthoredValue() and en.Get() is False: continue
        m = UsdGeom.Mesh(p); M = xc.GetLocalToWorldTransform(p) * inv; base = len(PT)
        PT += [Gf.Vec3f(*M.Transform(Gf.Vec3d(*v))) for v in m.GetPointsAttr().Get()]
        FC += list(m.GetFaceVertexCountsAttr().Get()); FI += [base + i for i in m.GetFaceVertexIndicesAttr().Get()]; n += 1
        if not a.dry:
            p.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(False)
            p.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexHull")
            p.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit([x for x in api(p) if x != "PhysxSDFMeshCollisionAPI"]))
    rep.setdefault("vhacd", {})[b] = f"{n} pieces ({len(PT)} verts) -> one mesh, convexDecomposition maxConvexHulls {a.max} + shrinkWrap"
    if a.dry: continue
    m = UsdGeom.Mesh.Define(st, bp.GetPath().AppendChild("collision_f2e_vh")); m.GetPointsAttr().Set(Vt.Vec3fArray(PT))
    m.GetFaceVertexCountsAttr().Set(Vt.IntArray(FC)); m.GetFaceVertexIndicesAttr().Set(Vt.IntArray(FI))
    m.CreatePurposeAttr().Set("guide"); m.CreateVisibilityAttr().Set("invisible"); q = m.GetPrim()
    q.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI", "PhysxCollisionAPI", "PhysxConvexDecompositionCollisionAPI"]))
    q.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    q.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexDecomposition")
    q.CreateAttribute("physxConvexDecompositionCollision:maxConvexHulls", Sdf.ValueTypeNames.Int).Set(a.max)
    q.CreateAttribute("physxConvexDecompositionCollision:shrinkWrap", Sdf.ValueTypeNames.Bool).Set(True)
    q.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(a.co); q.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(a.ro)
    q.SetCustomDataByKey("fixer2e", f"colfix vhacd: {n} original pieces; {a.note}")
for b in a.hullonly:
    n = 0
    for p in Usd.PrimRange(st.GetPrimAtPath(b)):
        if "PhysicsCollisionAPI" not in api(p): continue
        p.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexHull")
        p.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit([x for x in api(p) if x != "PhysxSDFMeshCollisionAPI"] + ([] if "PhysxCollisionAPI" in api(p) else ["PhysxCollisionAPI"])))
        p.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(a.co); p.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(a.ro); n += 1
    rep.setdefault("hullonly", {})[b] = f"{n} pieces -> convexHull each, SDF removed"
for k in a.kinematic:
    st.GetPrimAtPath(k).CreateAttribute("physics:kinematicEnabled", Sdf.ValueTypeNames.Bool).Set(True); rep.setdefault("kinematic", []).append(k)
if not a.dry: L.Save()
print(json.dumps(rep, indent=1))
