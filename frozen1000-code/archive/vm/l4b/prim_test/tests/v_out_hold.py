import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, json
world._prim_notes = []
sc = P.find_screw(world, "seat_screw_right_thread")
h = P.hold(grippers[1], world, "seat_pan", away_from=world.pose(sc.b)[0])
log("HOLD", json.dumps(h), P.mechanisms(world))
r = P.screw_out(g, world, "seat_screw_right_thread")
log("RESULT", json.dumps(r))
log("NOTES", world._prim_notes)
log("MECHS_END", P.mechanisms(world))
grippers[1].open(wait=0.3)
