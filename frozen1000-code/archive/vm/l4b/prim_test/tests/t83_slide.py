import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, json
log("MECHS", P.mechanisms(world))
r = P.slide(g, world, "/root/Robots/Cabinet/drawer_1_0", target=-0.10)
log("RESULT", json.dumps(r))
log("MECHS_END", P.mechanisms(world))
