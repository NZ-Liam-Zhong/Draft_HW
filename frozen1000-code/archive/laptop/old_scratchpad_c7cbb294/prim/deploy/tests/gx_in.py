import primitives as P, json
log("MECHS", P.mechanisms(world))
r = P.screw_in(g, world, "thread_12")
log("RESULT", json.dumps(r))
log("MECHS_END", P.mechanisms(world))
