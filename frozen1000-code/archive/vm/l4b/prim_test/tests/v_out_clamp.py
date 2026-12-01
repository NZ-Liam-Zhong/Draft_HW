import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, json
sc = P.find_screw(world, "seat_screw_right_thread")
c = P.clamp(grippers[1], world, "seat_pan", force=20.0, away_from=world.pose(sc.b)[0])
log("CLAMP", json.dumps(c), P.mechanisms(world))
r = P.screw_out(g, world, "seat_screw_right_thread")
log("RESULT", json.dumps(r))
log("CLAMP_F", grippers[1].contact_force())
log("MECHS_END", P.mechanisms(world))
grippers[1].stop()
p = grippers[1].tcp()[0]
grippers[1].move_to((p[0], p[1], p[2] + 0.08), speed=0.05)
