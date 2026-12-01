# diag_twist.py: can a fingertip friction twist crack / unthread a flush screw (019fd5fb phone screws)?
# Closed pads on the head centre, force-limited axial press (g.press), then rotate about the screw axis in the
# loosening sense in 10 deg steps, re-pressing each step. Logs state, twist angle, pad force, guard violations.
import json as _json
import math as _m
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.expanduser("~/rss/isaac_doab/level2"))
import primitives as P  # noqa: E402

NAME = _os.environ.get("DIAG_SCREW", "screw_08_joint")
FORCES = [float(f) for f in _os.environ.get("DIAG_FORCES", "10,20,35").split(",")]
sc = P.find_screw(world, NAME)  # noqa: F821
geo = P._ScrewGeo(world, sc)  # noqa: F821
ax = geo.axis
ts = sc.tight_sign or -1.0
loosen = -ts                                  # twist sign about +axis that unscrews
guard = P._Guard(g, world)  # noqa: F821
fm = getattr(world._s, "finger_mon", None)  # noqa: F821
Z = ax                                         # gripper back axis = out of the hole (fingers point into it)
Y0 = geo.e1
X0 = P._cross(Y0, Z)
q0 = P._quat_from_cols(X0, Y0, Z)
tip0 = geo.head
tcp_up = P._add(tip0, P._mul(Z, 0.015 + 0.03))
g.close(force=5, wait=0.4)  # noqa: F821
ok = P._travel(g, world, tcp_up, q0, 0.0, (sc.b, sc.a))  # noqa: F821
res = {"screw": NAME, "state0": sc.state, "travel_ok": ok, "r_mm": round(geo.r * 1000, 2), "trials": []}
for F in FORCES:
    if sc.state != res["state0"]:
        break
    ang = 0.0
    tr = {"force": F, "steps": []}
    g.move_to(P._add(tip0, P._mul(Z, 0.015 + 0.002)), q0, speed=0.02)  # noqa: F821
    for k in range(18):                          # up to 180 deg in 10 deg steps
        g.press(P._mul(Z, -1.0), F, max_travel=0.004, speed=0.004)  # noqa: F821
        world.wait(0.15)  # noqa: F821
        f_now = g.contact_force()  # noqa: F821
        ang += loosen * _m.radians(10)
        q = P._qmul(P._aa(ax, ang), q0)
        p_now = g.target_pos  # noqa: F821
        # rotate the TCP about the screw axis line (through the head), keep the current depth
        rel = P._sub(p_now, tip0)
        p_new = P._add(tip0, P._rot(P._aa(ax, loosen * _m.radians(10)), rel))
        g.move_to(p_new, q, speed=0.005)  # noqa: F821
        st, last = sc.state, dict(sc.last)
        _, qb = world.pose(sc.b)  # noqa: F821
        tr["steps"].append({"deg": round(_m.degrees(ang), 1), "F": round(f_now, 1), "state": st,
                            "screw_twist_deg": round(_m.degrees(P._twist(qb, geo.qb, ax)), 1)})
        why = guard.check()
        if why:
            tr["guard"] = why
            break
        if st != res["state0"]:
            tr["at_change"] = {"state": st, "last": {k: (round(v, 5) if isinstance(v, float) else v) for k, v in last.items()}}
            p_ = g.target_pos  # noqa: F821
            g.move_to(P._add(p_, P._mul(Z, 0.004)), g.target_quat, speed=0.005)  # noqa: F821  lift pads off gently
            world.wait(1.5)  # noqa: F821
            tr["after_1p5s"] = {"state": sc.state, "last": {k: (round(v, 5) if isinstance(v, float) else v) for k, v in dict(sc.last).items()}}
            break
    res["trials"].append(tr)
    p_ = g.target_pos  # noqa: F821
    g.move_to(P._add(p_, P._mul(Z, 0.02)), g.target_quat, speed=0.02)  # noqa: F821
    if tr.get("guard"):
        break
res["state_end"] = sc.state
res["violations"] = (fm.violations[:3] if fm else None)
log("DIAGTWIST " + _json.dumps(res, default=str))  # noqa: F821
