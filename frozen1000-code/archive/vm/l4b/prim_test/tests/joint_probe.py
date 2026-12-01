import sys, os, math; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P
for body in os.environ.get("JP_BODIES", "").split(","):
    prim, is1 = P._joint_of(world, body)
    jg = P._JointGeo(world, prim, is1)
    ax, piv = jg.axis_w()
    p, q = world.pose(body)
    lo, hi = world.local_extent(body)
    log("JOINT", body, prim.GetPath(), jg.kind, "value", round(jg.value(), 4), "limits", jg.limits, "axis", [round(v, 3) for v in ax], "pivot", [round(v, 4) for v in piv])
    log("BODY", body, "pose", [round(v, 4) for v in p], [round(v, 4) for v in q], "ext", lo, hi, "bbox", world.bbox(body))
    b0 = jg.b0
    if b0:
        log("PARENT", b0, world.bbox(b0), world.local_extent(b0))
    # what is around the body's faces
    ctr = P._add(p, P._rot(q, tuple((l + h) / 2 for l, h in zip(lo, hi))))
    for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        c, e = P._push_point(world, body, d)
        hits = world.overlap(P._add(c, P._mul(d, -0.012)), (0.008, 0.008, 0.008), ignore=("/World/Doab", body))
        log("FACE push", d, "contact", [round(v, 4) for v in c], "blocked_by", sorted({h.split('/')[-2] for h in hits})[:4])
