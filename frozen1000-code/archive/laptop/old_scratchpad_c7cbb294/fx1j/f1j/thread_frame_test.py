"""Regression case (fixer 1j, 2026-11-13): a screw's threaded_turn must agree with its slide when the screw is ON ITS
AXIS, whatever pose it was exported in. With the screw at its seat moved t along the axis and the carrier on the
slide at that travel, the turn's two frames must coincide in position (< 0.1 mm) and their X axes (the screw axis)
agree (< 0.5 deg), and (not exported threaded) the slide must read the travel out of the seat. 019fe5ee screw_2 (exported loose): 83 mm off -> the turn tore against the slide.
    python thread_frame_test.py BUNDLE      (usd-core; exit 0 = pass)"""
import sys, json, math
import numpy as np
from pxr import Usd, UsdPhysics
B = sys.argv[1]; m = json.load(open(B + "/manifest.json")); st = Usd.Stage.Open(B + "/" + m["stage"])
def q2m(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def fr(J, i):
    p = getattr(J, f"GetLocalPos{i}Attr")().Get(); r = getattr(J, f"GetLocalRot{i}Attr")().Get()
    im = r.GetImaginary(); return np.array(list(p), float), q2m((im[0], im[1], im[2], r.GetReal()))
out, ok = {}, True
for d in m["mechanisms"]:
    if d.get("type") != "screw": continue
    sc = "/root/Mechanisms/" + d["name"]; seat = d["params"]["rel_pose"]
    ax = np.array(d["params"]["axis"], float); ax /= np.linalg.norm(ax)
    Ps, Rs = np.array(seat["p"], float), q2m(seat["q"])
    sl = UsdPhysics.Joint(st.GetPrimAtPath(sc + "/threaded_slide")); tu = UsdPhysics.Joint(st.GetPrimAtPath(sc + "/threaded_turn"))
    ps0, Rs0 = fr(sl, 0)   # slide frame on the hole (a's frame, or world when the hole is static: compare in a's frame)
    if not sl.GetBody0Rel().GetTargets():
        out[d["name"]] = "static hole: skipped"; continue
    worst = (0.0, 0.0); slide_err = 0.0
    for t in (0.0, 0.5 * float(d["params"]["thread_len_m"]), float(d["params"]["thread_len_m"])):
        Pb, Rb = Ps + t * ax, Rs                       # screw on its axis, t out of the seat (a's frame)
        x = float((Pb - ps0) @ (Rs0[:, 0]))            # the slide coordinate where the screw now is
        if d.get("initial_state") != "threaded":
            # the rack-and-pinion is absolute (turn angle 0 at the seat orientation <-> slide 0): the slide must read
            # the screw's travel out of its seat (019fe5ee screw_2 read 0.143 m at the seat and wound out)
            slide_err = max(slide_err, abs(abs(x) - t))
        Pc, Rc = ps0 + x * Rs0[:, 0], Rs0              # carrier on the slide (its frame = slide frame 1 = identity)
        p0, R0 = fr(tu, 0); p1, R1 = fr(tu, 1)         # turn: body0 = carrier, body1 = screw
        w0p, w0R = Pc + Rc @ p0, Rc @ R0
        w1p, w1R = Pb + Rb @ p1, Rb @ R1
        dp = float(np.linalg.norm(w0p - w1p)); da = math.degrees(math.acos(max(-1, min(1, float(w0R[:, 0] @ w1R[:, 0])))))
        worst = (max(worst[0], dp), max(worst[1], da))
    good = worst[0] < 1e-4 and worst[1] < 0.5 and slide_err < 1e-4
    ok &= good
    out[d["name"]] = {"initial": d.get("initial_state"), "max_pos_m": round(worst[0], 6), "max_axis_deg": round(worst[1], 3), "slide_vs_travel_m": round(slide_err, 6), "pass": good}
print(json.dumps({"pass": ok, "screws": out}))
sys.exit(0 if ok else 1)
