"""probe_support.py <scene.usda> <body>: world bbox of body's colliders, colliders beneath it, filters/groups touching it."""
import sys
from pxr import Usd, UsdPhysics, UsdGeom, Gf
s = Usd.Stage.Open(sys.argv[1])
bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "guide", "proxy", "render"])
def colls(root):
    return [c for c in Usd.PrimRange(root) if c.HasAPI(UsdPhysics.CollisionAPI)]
body = s.GetPrimAtPath(sys.argv[2])
bb = Gf.Range3d()
for c in colls(body):
    r = bc.ComputeWorldBound(c).ComputeAlignedRange(); bb.UnionWith(r)
    sz = c.GetAttribute("size").Get() if c.GetAttribute("size") else None
    print("  coll", c.GetName(), "size", sz, "range", [round(v, 4) for v in (*r.GetMin(), *r.GetMax())])
print("body bbox", bb)
mn, mx = bb.GetMin(), bb.GetMax()
for p in s.Traverse():
    if not p.HasAPI(UsdPhysics.CollisionAPI) or str(p.GetPath()).startswith(sys.argv[2] + "/"): continue
    r = bc.ComputeWorldBound(p).ComputeAlignedRange()
    if r.IsEmpty(): continue
    a, b = r.GetMin(), r.GetMax()
    if a[0] <= mx[0] and b[0] >= mn[0] and a[1] <= mx[1] and b[1] >= mn[1] and a[2] <= mx[2] + 0.01:
        # find owning body
        q = p
        while q and not q.HasAPI(UsdPhysics.RigidBodyAPI) and q.GetPath() != q.GetPath().absoluteRootPath: q = q.GetParent()
        own = q.GetPath() if q and q.HasAPI(UsdPhysics.RigidBodyAPI) else "static"
        print("  under/overlap", p.GetPath(), p.GetTypeName(), "top z %.4f" % b[2], "owner", own,
              "enabled", p.GetAttribute("physics:collisionEnabled").Get(), "approx", p.GetAttribute("physics:approximation").Get())
for p in s.Traverse():
    if p.HasAPI(UsdPhysics.FilteredPairsAPI):
        t = [str(x) for x in p.GetRelationship("physics:filteredPairs").GetTargets()]
        if sys.argv[2] in t or str(p.GetPath()) == sys.argv[2]:
            print("  filtered", p.GetPath(), "->", t[:8], len(t))
    if p.IsA(UsdPhysics.CollisionGroup):
        inc = UsdPhysics.CollisionGroup(p).GetCollidersCollectionAPI().ComputeMembershipQuery()
        if inc.IsPathIncluded(sys.argv[2]):
            print("  group", p.GetPath(), "filters", p.GetRelationship("physics:filteredGroups").GetTargets())
