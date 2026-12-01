# runtime A/B test: a loose bolt 6 mm above the thread start drops along its axis through the entry window
import sys; sys.path.insert(0, "/home/test/rss/prim_test/lib")
import primitives as P, math, json
sc = P.find_screw(world, "thread_12")
log("START", sc.state, sc.last, world.pose("bolt_12"))
prev = world.pose("bolt_12")[0]; vmax = 0.0; t_thread = None
for k in range(150):
    world.wait(0.01)
    p = world.pose("bolt_12")[0]
    v = math.dist(p, prev) / 0.01; prev = p
    if sc.state == "threaded" and t_thread is None:
        t_thread = world.t
    if t_thread is not None:
        vmax = max(vmax, v)
    if k % 10 == 0 or (t_thread and world.t - t_thread < 0.05):
        log("t", round(world.t, 3), sc.state, sc.last, "v", round(v, 3))
log("RESULT", json.dumps({"state": sc.state, "last": sc.last, "events": sc.events[-4:], "vmax_after_thread": round(vmax, 3),
    "pos": [round(x, 4) for x in world.pose("bolt_12")[0]]}))
