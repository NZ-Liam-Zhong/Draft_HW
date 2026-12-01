# Mechanism-runtime test on egoinfinity__raw_81aae0002258: pinch the pouch's lip strips together with a gripper
# and see whether the seal's joints re-form (contact only; the runtime enables the scene's OWN seal joints).
import math
M = "/root/Mechanisms/pouch_seal"
def strips(i):
    return world.pose(f"{M}/bottom_{i}")[0], world.pose(f"{M}/top_{i}")[0]
for i in range(3):
    a, b = strips(i)
    log("point", i, "bottom", [round(v, 3) for v in a], "top", [round(v, 3) for v in b], "gap", round(math.dist(a, b), 4))
log("state at start", world.mechanism_state("pouch_seal"))
a, b = strips(1)
mid = tuple((x + y) / 2 for x, y in zip(a, b))
d = [y - x for x, y in zip(a, b)]; n = math.sqrt(sum(v * v for v in d)) or 1; d = [v / n for v in d]
# gripper Y along the lip separation, approach (local -Z) as close to world -Z as the separation allows
ap = [0, 0, -1]; k = sum(x * y for x, y in zip(ap, d)); ap = [x - k * y for x, y in zip(ap, d)]
an = math.sqrt(sum(v * v for v in ap))
if an < 0.3:
    ap = [1, 0, 0]; k = sum(x * y for x, y in zip(ap, d)); ap = [x - k * y for x, y in zip(ap, d)]; an = math.sqrt(sum(v * v for v in ap))
ap = [v / an for v in ap]
zc = [-v for v in ap]; yc = d
xc = [yc[1] * zc[2] - yc[2] * zc[1], yc[2] * zc[0] - yc[0] * zc[2], yc[0] * zc[1] - yc[1] * zc[0]]
# rotation matrix (columns x,y,z) -> quaternion xyzw
m00, m01, m02 = xc[0], yc[0], zc[0]; m10, m11, m12 = xc[1], yc[1], zc[1]; m20, m21, m22 = xc[2], yc[2], zc[2]
tr = m00 + m11 + m22
if tr > 0:
    s = math.sqrt(tr + 1) * 2; q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, s / 4)
elif m00 > m11 and m00 > m22:
    s = math.sqrt(1 + m00 - m11 - m22) * 2; q = (s / 4, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
elif m11 > m22:
    s = math.sqrt(1 + m11 - m00 - m22) * 2; q = ((m01 + m10) / s, s / 4, (m12 + m21) / s, (m02 - m20) / s)
else:
    s = math.sqrt(1 + m22 - m00 - m11) * 2; q = ((m02 + m20) / s, (m12 + m21) / s, s / 4, (m10 - m01) / s)
log("pinch at", [round(v, 3) for v in mid], "axis", [round(v, 2) for v in d], "approach", [round(v, 2) for v in ap])
g.open()
pre = tuple(m - 0.10 * v for m, v in zip(mid, ap))
g.move_to(pre, q, speed=0.4)
g.move_to(tuple(m + 0.005 * v for m, v in zip(mid, ap)), speed=0.05)
g.close(force=10)
for _ in range(6):
    g.wait(0.25)
    a, b = strips(1)
    log("t", round(world.t, 2), "width", round(g.width(), 4), "gap1", round(math.dist(a, b), 4), "state", world.mechanism_state("pouch_seal"),
        "units joined", world.mechanisms.report()["mechanisms"]["pouch_seal"]["units_joined"])
g.open()
g.move_to(pre, speed=0.2)
g.wait(0.5)
log("after release", world.mechanisms.report()["mechanisms"]["pouch_seal"])
