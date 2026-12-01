import sys, types, math
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
def quat_axis_angle(ax, ang):  # xyzw
    ax = np.asarray(ax, float) / np.linalg.norm(ax); s = math.sin(ang / 2)
    return [ax[0] * s, ax[1] * s, ax[2] * s, math.cos(ang / 2)]
def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return [w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2, w1*z2 + x1*y2 - y1*x2 + z1*w2, w1*w2 - x1*x2 - y1*y2 - z1*z2]
class S:
    def __init__(s, q): s.q, s.info, s._units, s.deform_ref = q, {}, "", {}
    def deformable_of(s, a): return None
    def body_of(s, a): return "/b"
    def prim_of(s, a): return "/b"
    def pose(s, b): return np.zeros(3), s.q
# disc thin axis local +x, yawed 10 deg about z, then leaned 40 deg about the yawed x... lean about world y
yaw = quat_axis_angle([0, 0, 1], math.radians(10)); lean = quat_axis_angle([0, 1, 0], math.radians(40))
q = qmul(lean, yaw)
args = {"a": "disc", "local_axis": [1, 0, 0], "world_axis": [1, 0, 0], "unsigned": True}
v0, _ = de.Scene._value(S(q), "upright", args)
v1, d1 = de.Scene._value(S(q), "upright", {**args, "horizontal_project": True})
R = de.qmat(q); h = R @ np.array([1.0, 0, 0]); h[2] = 0; want = abs(h[0] / np.linalg.norm(h))
print("HPROJTEST without the option the check is unchanged (lean lowers it)", "PASS" if abs(v0 - abs((R @ [1, 0, 0])[0])) < 1e-9 and v0 < 0.8 else f"FAIL {v0}")
print("HPROJTEST horizontal_project: yaw only, lean ignored", "PASS" if abs(v1 - want) < 1e-9 and v1 > math.cos(math.radians(15)) and d1.get("horizontal_project") else f"FAIL {v1} want {want}")
qv = quat_axis_angle([0, 1, 0], math.radians(90))  # local x -> world -z (vertical)
try:
    de.Scene._value(S(qv), "upright", {**args, "horizontal_project": True}); print("HPROJTEST vertical axis -> unmeasurable", "FAIL")
except de.Unmeasurable:
    print("HPROJTEST vertical axis -> unmeasurable", "PASS")
try:
    de.Scene._value(S(q), "upright", {**args, "b": "floor", "horizontal_project": True}); print("HPROJTEST with b -> unmeasurable", "FAIL")
except de.Unmeasurable:
    print("HPROJTEST with b -> unmeasurable", "PASS")
