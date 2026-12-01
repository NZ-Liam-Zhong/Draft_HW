import primitives as P, json
for n in ("screw_1", "base_1", "screw_2"):
    log("POSE", n, world.pose(n), world.bbox(n))
sc = P.find_screw(world, "screw_1_fasten")
geo = P._ScrewGeo(world, sc)
log("GEO head", geo.head, "r", geo.r, "len", geo.length, "axis", geo.axis, "last", sc.last)
pa, qa = world.pose(sc.a)
log("seat", P._add(pa, P._rot(qa, tuple(sc.rel["p"]))))
for th in (0, 45, 90):
    import math
    tcp, q = geo.pose(0.0, math.radians(th), 0.002)
    log("hits th", th, P._hits(world, tcp, q, 2 * geo.r + 0.001, (sc.b,)))
r = P.screw_out(g, world, "screw_1_fasten")
log("RESULT", json.dumps(r))
