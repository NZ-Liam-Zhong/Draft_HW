import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, json
log("MECHS", P.mechanisms(world))
r = P.snap(g, world, "box_latch_1")
log("RESULT", json.dumps(r))
log("MECHS_END", P.mechanisms(world))
