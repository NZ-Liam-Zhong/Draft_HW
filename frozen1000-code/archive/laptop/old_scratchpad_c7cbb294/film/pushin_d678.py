# Level-2 push-in test (filmtest, 2026-11-12): g1 pinches an end seal strip on bag 1's top lip and lifts it (mouth
# held open); g0 pinches the closed case (jaws along the insertion direction, so the palm stays narrow across the
# mouth), carries it level just above the bottom film, slides it through the mouth into the bag, releases, withdraws.
# Then g1 lowers and lets go; 2 s hands-off; logs where the case ended relative to the bag's two layers.
import math, os
import numpy as np
g0, g1 = grippers[0], grippers[1]
BAG = os.environ.get("PI_BAG", "plastic_bag_1"); SEAL = os.environ.get("PI_SEAL", "bag_seal_1")
CASE = os.environ.get("PI_CASE", "/root/Robots/base/base")
LIFT = float(os.environ.get("PI_LIFT", "0.07")); DEPTH = float(os.environ.get("PI_DEPTH", "0.07"))
def R(v): return [round(float(x), 4) for x in v]
def yawq(deg):
    a = math.radians(deg) / 2; return (0.0, 0.0, math.sin(a), math.cos(a))
def tcp(gr): return tuple(gr.tcp()[0])
def up(gr, z, sp=0.2):
    p = tcp(gr)
    if p[2] < z: gr.move_to((p[0], p[1], z), speed=sp)
B = np.asarray(world.points(BAG))
strips = []
for k in range(6):
    try: strips.append(np.asarray(world.pose(f"/root/Mechanisms/{SEAL}/top_{k}")[0], float))
    except Exception: break
S = np.array(strips); M = S.mean(0)
C = np.median(B, 0)
d = (C - M)[:2]; d /= np.linalg.norm(d)
perp = np.array([-d[1], d[0]])
# the strip farthest from the mouth's middle, on one side
side = max(range(len(S)), key=lambda k: abs((S[k][:2] - M[:2]) @ perp))
sp = S[side]; s_sign = 1.0 if (sp[:2] - M[:2]) @ perp > 0 else -1.0
near = B[np.linalg.norm(B[:, :2] - C[:2], axis=1) < 0.03]
z0 = float(np.percentile(near[:, 2], 10)) if len(near) else float(B[:, 2].min())
cp, cq = world.pose(CASE); lo, hi = (np.asarray(v, float) for v in world.bbox(CASE))
log("bag", BAG, "mouth", R(M), "inward", R(d), "centre", R(C), "bottom film z", round(z0, 4), "strips", [R(s) for s in S],
    "lift strip", side, "case", R(cp), "case bbox", R(lo), R(hi))
# --- g2 (with --grippers 3): pin the bag's closed end to the table with closed fingertips, so the lip pull and the
# sliding case do not drag the free-lying bag (a person holds the bag down too)
if len(grippers) > 2:
    g2 = grippers[2]
    far = B[np.argsort(-(B[:, :2] - M[:2]) @ d)][:20].mean(0)          # the bag's closed end (deepest along d)
    pin = far[:2] - d * 0.015
    g2.close(force=5.0, wait=0.3)
    g2.move_to((pin[0], pin[1], 0.85), yawq(math.degrees(math.atan2(d[1], d[0]))), speed=0.3)
    g2.move_to((pin[0], pin[1], float(B[:, 2].min()) + 0.015 + 0.006), speed=0.1)
    g2.move_to((pin[0], pin[1], float(B[:, 2].min()) + 0.015 + 0.0008), speed=0.005)
    log("g2 pinning closed end at", R(pin))
# --- g1: pinch the end strip (jaws across its 12 mm width), lift and pull it up/outward-sideways
yaw_d = math.degrees(math.atan2(d[1], d[0]))
sq = world.pose(f"/root/Mechanisms/{SEAL}/top_{side}")[1]
x, y, z, w = sq
strip_yaw = math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
Q1 = yawq(strip_yaw + 90.0)   # jaws across the strip's 12 mm x-width (as the scene's L2a bag pinch)
g1.move_to((sp[0], sp[1], 0.85), Q1, speed=0.3)
g1.open(width=0.016, wait=0.3)
tip = sp[2] - 0.00075 - 0.0015
g1.move_to((sp[0], sp[1], tip + 0.015 + 0.02), Q1, speed=0.1)
g1.move_to((sp[0], sp[1], tip + 0.015), Q1, speed=0.01)
g1.close(force=8.0, wait=0.6)
g1.move_to((sp[0], sp[1], tip + 0.015 + 0.02), Q1, speed=0.02)
log("g1 strip after first lift", R(world.pose(f"/root/Mechanisms/{SEAL}/top_{side}")[0]), "width", round(g1.width(), 4))
off = sp[:2] + perp * s_sign * float(os.environ.get("PI_SIDE", "0.0")) - d * 0.005   # straight up: a sideways pull drags the bag
g1.move_to((off[0], off[1], sp[2] + LIFT), Q1, speed=0.02)
Bt = np.asarray(world.points(BAG))
mouth = Bt[np.linalg.norm(Bt[:, :2] - (M[:2] + d * 0.01), axis=1) < 0.02]
log("mouth held: strip", R(world.pose(f"/root/Mechanisms/{SEAL}/top_{side}")[0]), "film z near mouth centre min/max",
    R([mouth[:, 2].min(), mouth[:, 2].max()]) if len(mouth) else None)
# --- g0: pinch the case with jaws along d (palm narrow across the mouth)
Q0 = yawq(yaw_d - 90.0)
ch = hi[2] - lo[2]; cc = 0.5 * (lo + hi)
g0.open(width=0.08, wait=0.3)
g0.move_to((cc[0], cc[1], 0.85), Q0, speed=0.3)
g0.move_to((cc[0], cc[1], lo[2] + 0.004 + 0.015 + 0.03), Q0, speed=0.15)
g0.move_to((cc[0], cc[1], lo[2] + 0.004 + 0.015), Q0, speed=0.03)
g0.close(force=10.0, wait=0.6)
g0.move_to((cc[0], cc[1], lo[2] + 0.004 + 0.015 + 0.05), Q0, speed=0.05)
p2, _ = world.pose(CASE)
log("case lifted", R(p2), "width", round(g0.width(), 4))
# --- carry: outside the mouth, level with the bottom film, slide in
dz = (cc[2] - lo[2])          # case centre above its bottom
grip_dz = (lo[2] + 0.004 + 0.015) - lo[2]  # TCP above case bottom when grasped
z_in = z0 + float(os.environ.get("PI_CLEAR", "0.006")) + grip_dz   # case bottom this far above the bottom film: sliding on it drags the free-lying bag along
out = M[:2] - d * (0.5 * (hi[0] - lo[0]) + 0.03)
g0.move_to((out[0], out[1], z_in + 0.05), Q0, speed=0.1)
g0.move_to((out[0], out[1], z_in), Q0, speed=0.03)
for k in range(1, 11):
    tgt = M[:2] + d * (DEPTH * k / 10.0) - d * 0.0
    g0.move_to((tgt[0], tgt[1], z_in), Q0, speed=0.02)
p3, _ = world.pose(CASE)
Bi = np.asarray(world.points(BAG))
log("case inserted", R(p3), "bag bbox now", R(Bi.min(0)), R(Bi.max(0)))
g0.open(width=0.085, wait=0.6)
log("case released", R(world.pose(CASE)[0]))
p = tcp(g0)
# lift the pads clear of the case top before backing out (jaws along d: the inner pad would drag it out)
g0.move_to((p[0], p[1], p[2] + (hi[2] - lo[2]) + 0.002), Q0, speed=0.01)
p = tcp(g0)
back = np.array(p[:2]) - d * (DEPTH + 0.08)
g0.move_to((back[0], back[1], p[2]), Q0, speed=0.03)
Bw = np.asarray(world.points(BAG))
log("g0 withdrawn, case", R(world.pose(CASE)[0]), "bag bbox now", R(Bw.min(0)), R(Bw.max(0)))
up(g0, 0.9)
# --- g1 lowers the lip and lets go
g1.move_to((sp[0], sp[1], sp[2] + 0.01), Q1, speed=0.02)
g1.open(width=0.03, wait=0.5)
up(g1, 0.9)
if len(grippers) > 2:
    up(grippers[2], 0.9)
world.wait(2.0)
pe, _ = world.pose(CASE); lo2, hi2 = (np.asarray(v, float) for v in world.bbox(CASE))
Bf = np.asarray(world.points(BAG))
m = (Bf[:, 0] > lo2[0]) & (Bf[:, 0] < hi2[0]) & (Bf[:, 1] > lo2[1]) & (Bf[:, 1] < hi2[1])
u = Bf[m, 2]
below = int((u <= lo2[2] + 0.001).sum()); above = int((u >= hi2[2] - 0.002).sum())
verdict = ("INSIDE (film below and above)" if below and above else "ON TOP / partly" if below else
           "UNDER the film" if above else "OUTSIDE (no film under it)") if len(u) else "OUTSIDE (no film under it)"
log("bag bbox end", R(Bf.min(0)), R(Bf.max(0)), "bag pts within 3 cm of case centre (xy):",
    int((np.linalg.norm(Bf[:, :2] - np.asarray(pe)[:2], axis=1) < 0.03).sum()))
log("RESULT case", R(pe), "bbox", R(lo2), R(hi2), "film pts under footprint", len(u), "below", below, "above", above,
    "film z min/max", R([u.min(), u.max()]) if len(u) else None, "->", verdict)
for gr in grippers:
    up(gr, 0.95)
