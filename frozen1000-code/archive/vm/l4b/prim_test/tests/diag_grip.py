import sys, os, json, math
sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, gripper as G
from pxr import UsdPhysics, UsdGeom, Usd, PhysxSchema
NAME = os.environ.get("DIAG_SCREW", "screw_1_fasten")
sc = P.find_screw(world, NAME)
st = world._stage
body = st.GetPrimAtPath(sc.b)
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
for p in Usd.PrimRange(body):
    if p.HasAPI(UsdPhysics.CollisionAPI):
        r = cache.ComputeRelativeBound(p, body).ComputeAlignedRange()
        en = UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get()
        ap = p.GetAttribute("physics:approximation").Get() if p.GetAttribute("physics:approximation") else None
        co = p.GetAttribute("physxCollision:contactOffset").Get() if p.GetAttribute("physxCollision:contactOffset") else None
        log("COLL", p.GetPath(), p.GetTypeName(), "en", en, "approx", ap, "coff", co, "lo", [round(v, 4) for v in r.GetMin()], "hi", [round(v, 4) for v in r.GetMax()])
for p in [body, body.GetParent()]:
    if p.HasAPI(UsdPhysics.FilteredPairsAPI):
        log("FILTER", p.GetPath(), UsdPhysics.FilteredPairsAPI(p).GetFilteredPairsRel().GetTargets())
log("BODY api", body.GetAppliedSchemas(), "mass", body.GetAttribute("physics:mass").Get() if body.GetAttribute("physics:mass") else None)
geo = P._ScrewGeo(world, sc)
log("GEO head", [round(v, 4) for v in geo.head], "r", round(geo.r, 4), "len", round(geo.length, 4), "axis", geo.axis)
e1 = geo.e1
for dz in (0.0003, 0.001, 0.002, 0.003, 0.005, 0.008):
    row = []
    for rr in (0.0, 0.5, 0.9, 1.1):
        c = P._add(P._add(geo.head, P._mul(geo.axis, -dz)), P._mul(e1, rr * geo.r))
        h = world.overlap(c, (0.0003, 0.0003, 0.0003))
        row.append((rr, [x.split("/")[-1] for x in h][:3]))
    log("SCAN depth_mm", dz * 1000, row)
# real grasp at a few depths
for d in (0.0015, 0.003):
    tcp, q = geo.pose(0.0, 0.0, d)
    log("HITS at d", d, P._hits(world, tcp, q, 2 * geo.r + 0.001, (sc.b,)))
    g.open(width=0.04, wait=0.3)
    P._travel(g, world, P._add(tcp, P._rot(q, (0, 0, 0.05))), q, 0.04, (sc.b,))
    g.move_to(tcp, q, speed=0.03)
    fl = world._physx.get_rigidbody_transformation(g.path + "/finger_left")
    log("at grasp d", d, "tcp", [round(v, 4) for v in g.tcp()[0]], "finger_left", [round(v, 4) for v in fl["position"]], "width", round(g.width(), 4))
    g.open(width=2 * geo.r + 0.008, wait=0.4)
    log("open small width", round(g.width(), 4))
    fm = world._s.finger_mon
    g.close(force=15, wait=0.6)
    log("closed d", d, "width", round(g.width(), 5), "raw_peak", fm.raw_peak, "screw pose", world.pose(sc.b))
    g.open(width=0.04, wait=0.3)
    g.move_to(P._add(tcp, P._rot(q, (0, 0, 0.05))), q, speed=0.05)
