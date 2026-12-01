# diag_arm.py: does the scene robot's arm move? log right_link_6 / right_cam_col pose every 0.5 s while screw_out runs
import json as _json, os as _os, sys as _sys
_sys.path.insert(0, _os.path.expanduser("~/rss/isaac_doab/level2"))
import primitives as P  # noqa: E402
LINKS = ["/root/Robots/right_arm/right_link_6", "/root/Robots/right_arm/right_link_3"]
def snap(tag):
    out = {}
    for l in LINKS:
        try:
            out[l.split("/")[-1]] = [round(v, 4) for v in world.pose(l)[0]]  # noqa: F821
        except Exception as e:  # noqa: BLE001
            out[l.split("/")[-1]] = str(e)[:60]
    log("DIAGARM", tag, round(world.t, 2), _json.dumps(out), "palm_steps", g.palm_stats.get("steps"),  # noqa: F821
        "first", g.palm_stats.get("first_t"), str(g.palm_stats.get("first_bodies", ""))[:120])  # noqa: F821
snap("t0")
world.wait(3.0)  # noqa: F821
snap("idle3s")
orig = g.move_to  # noqa: F821
def mv(*a, **k):
    r = orig(*a, **k)
    snap("move->" + str([round(v, 3) for v in a[0]]) if a else "move")
    return r
g.move_to = mv  # noqa: F821
r = P.screw_out(g, world, _os.environ.get("DIAG_SCREW", "seat_thread_1"))  # noqa: F821
snap("end")
log("DIAGARM result", _json.dumps({k: r.get(k) for k in ("status", "reason", "plan")}, default=str))  # noqa: F821
