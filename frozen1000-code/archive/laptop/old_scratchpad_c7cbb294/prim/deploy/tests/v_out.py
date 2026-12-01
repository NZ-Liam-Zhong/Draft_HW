import primitives as P, json
log("MECHS", P.mechanisms(world))
r = P.screw_out(g, world, "seat_screw_right_thread")
log("RESULT", json.dumps(r))
log("MECHS_END", P.mechanisms(world))
