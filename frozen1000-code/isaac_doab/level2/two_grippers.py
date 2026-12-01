# Two-gripper concurrency test: gripper 0 holds product_box_06 still (clamped in place) while gripper 1 pushes
# product_box_08 across the top layer towards it, both moving at the same time (non-blocking moves).
import math
g0, g1 = grippers[0], grippers[1]
held, pushed = "product_box_06", "product_box_08"
hp, hq = world.pose(held); hlo, hhi = world.bbox(held)
pp, pq = world.pose(pushed); plo, phi = world.bbox(pushed)
log("held", [round(v, 3) for v in hp], "pushed", [round(v, 3) for v in pp])
# both approach concurrently
g0.open(wait=False); g1.close(wait=False)          # g1 pushes with closed fingers
g0.move_to((hp[0], hp[1], hhi[2] + 0.10), yaw_quat(quat_yaw_deg(hq)), speed=0.4, wait=False)
d = [hp[0] - pp[0], hp[1] - pp[1]]; n = math.hypot(*d); d = [d[0] / n, d[1] / n]
start = (pp[0] - 0.12 * d[0], pp[1] - 0.12 * d[1])
g1.move_to((start[0], start[1], phi[2] + 0.10), yaw_quat(math.degrees(math.atan2(d[1], d[0]))), speed=0.4, wait=False)
run_until_done()
log("t", round(world.t, 2), "both above; concurrent approach done")
g0.move_to((hp[0], hp[1], hp[2] + 0.004), speed=0.1, wait=False)
g1.move_to((start[0], start[1], pp[2] - 0.005), speed=0.1, wait=False)
run_until_done()
g0.close()
h0 = world.pose(held)[0]
# push: g1 drives the box toward the held one until 2 cm short of the held box's centre distance, while g0 holds
g1.move_to((hp[0] - 0.20 * d[0], hp[1] - 0.20 * d[1], pp[2] - 0.005), speed=0.05, wait=False)
k = 0
while g1.busy:
    world.step(50); k += 1
    if k % 4 == 0:
        log("t", round(world.t, 2), "held moved", round(math.dist(world.pose(held)[0], h0), 4),
            "pushed at", [round(v, 3) for v in world.pose(pushed)[0]], "g0 width", round(g0.width(), 4))
p1 = world.pose(pushed)[0]
log("pushed box moved", round(math.dist(p1[:2], pp[:2]), 3), "m; held box moved", round(math.dist(world.pose(held)[0], h0), 4),
    "m; centre gap now", round(math.dist(p1[:2], world.pose(held)[0][:2]), 3))
g0.open(wait=False)
g0.move_to((hp[0], hp[1], 0.6), speed=0.3, wait=False)
g1.move_to((p1[0], p1[1], 0.6), speed=0.3, wait=False)
run_until_done()
