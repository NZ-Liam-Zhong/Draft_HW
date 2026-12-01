INERTIA = True
DEPTH_FRAC = 0.25  # chains whose capsules overlap deeper than this x the smaller radius are filtered against each other


def edit(stage):
    import collections
    import numpy as np
    from pxr import Sdf, Usd, UsdGeom, UsdPhysics
    from scipy.spatial import cKDTree
    out = {}
    if INERTIA:
        ns = {}
        exec(open("/opt/rss/rodfix/exp/e_inertia.py").read(), ns)
        out["inertia"] = ns["edit"](stage)
    cache = UsdGeom.XformCache(0)
    caps = []
    for p in stage.Traverse():
        if p.IsA(UsdGeom.Capsule) and p.HasAPI(UsdPhysics.CollisionAPI) and p.GetParent().GetParent().GetCustomDataByKey("rss:rod_chain"):
            c = UsdGeom.Capsule(p); h = c.GetHeightAttr().Get(); r = c.GetRadiusAttr().Get()
            M = np.array(cache.GetLocalToWorldTransform(p)).T
            caps.append((str(p.GetParent().GetParent().GetPath()), str(p.GetParent().GetPath()),
                         (M @ [0, 0, -h / 2, 1])[:3], (M @ [0, 0, h / 2, 1])[:3], r))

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
    pairs = set()
    for i, j in cKDTree(mids).query_pairs(L + 0.01):
        ci, cj = caps[i], caps[j]
        if ci[0] == cj[0]:
            continue
        if ci[4] + cj[4] - segdist(ci[2], ci[3], cj[2], cj[3]) > DEPTH_FRAC * min(ci[4], cj[4]):
            pairs.add(tuple(sorted((ci[0], cj[0]))))
    bodies = collections.defaultdict(list)
    for c in caps:
        bodies[c[0]].append(c[1])
    extra = collections.defaultdict(list)
    for a, b in pairs:
        for x in bodies[a]:
            extra[x] += bodies[b]
    for x, others in extra.items():
        rel = UsdPhysics.FilteredPairsAPI.Apply(stage.GetPrimAtPath(x)).CreateFilteredPairsRel()
        rel.SetTargets(list(rel.GetTargets()) + [Sdf.Path(o) for o in others])
    out["chain_pairs_filtered"] = len(pairs)
    out["chains_involved"] = len({c for p in pairs for c in p})
    return out
