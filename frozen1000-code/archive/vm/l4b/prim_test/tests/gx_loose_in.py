# loose bolt dropped 6 mm above the thread start -> runtime threads it (deployed fix) -> screw_in seats it
import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, json
sc = P.find_screw(world, "thread_12")
world.wait(0.3)
log("AFTER_DROP", sc.state, sc.last, [e for e in sc.events][-3:])
r = P.screw_in(g, world, "thread_12", max_cycles=260)
log("RESULT", json.dumps(r))
log("EVENTS", sc.events[-4:])
