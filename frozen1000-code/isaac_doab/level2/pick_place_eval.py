# Level-2 routine for Isaac-native eval packages: pick object A and place it so its origin lands in the region of
# the task's first containment check on A (OnTop / Inside), with one floating gripper, contact only.
#   env L2_TASK = path to task_rss.json   (L2_ATTEMPTS = re-tries if the object is not in the region)
import json
import os

task = json.load(open(os.environ["L2_TASK"]))
chk = next(c for c in task["success"]["checks"] if c["measure"] == "containment")
A, R = chk["args"]["a"], chk["args"]["b"]
FRAME = R["frame"]
xy, zr = R["xy_ranges"], R["z_range"]
log("task:", task.get("task"), "| object", A, "| region frame", FRAME, xy, zr)


def upright_q(q):
    """Keep only the yaw of a body quaternion."""
    return yaw_quat(quat_yaw_deg(q))


def grasp_frame():
    """(yaw deg, width) across the object's narrower horizontal body axis."""
    p, q = world.pose(A)
    lo, hi = world.local_extent(A)
    ex, ey = hi[0] - lo[0], hi[1] - lo[1]
    yaw = quat_yaw_deg(q)
    # gripper Y (closing axis) along the narrower body axis
    if ex < ey:
        return yaw - 90.0, ex
    return yaw, ey


def in_region():
    fp, _ = world.pose(FRAME)
    p, _ = world.pose(A)
    rel = [p[i] - fp[i] for i in range(3)]
    return xy[0] <= rel[0] <= xy[2] and xy[1] <= rel[1] <= xy[3] and zr[0] <= rel[2] <= zr[1]


def clear_z(a, b, ign):
    for z in (0.95, 1.0, 1.1, 1.2):
        if world.path_clear((a[0], a[1], z), (b[0], b[1], z), (0.06, 0.06, 0.08), ignore=ign):
            return z
    return 1.3


def attempt(k):
    p, q = world.pose(A)
    lo, hi = world.bbox(A)
    yaw, w = grasp_frame()
    log(f"attempt {k}: object at", [round(v, 3) for v in p], "bbox z", round(lo[2], 3), round(hi[2], 3),
        "grip width", round(w, 3), "yaw", round(yaw, 1))
    if w > STROKE - 0.005:
        log("object wider than the stroke across both axes:", round(w, 3))
    gq = yaw_quat(yaw)
    ign = ("/World/Doab", A)
    z_tr = clear_z(g.target_pos, p, ign)
    cur = g.target_pos
    g.move_to((cur[0], cur[1], max(cur[2], z_tr)), speed=0.3)
    g.move_to((p[0], p[1], max(cur[2], z_tr)), gq, speed=0.3)
    g.open(width=min(STROKE, w + 0.03))
    cz = (lo[2] + hi[2]) / 2
    # palm bottom is 45 mm above the TCP: keep it >= 12 mm clear of the object's top; fingertips (15 mm below
    # the TCP) stay above the support
    tcp_z = max(cz, hi[2] - 0.045 + 0.012, lo[2] + 0.022)
    g.move_to((p[0], p[1], hi[2] + 0.06), speed=0.2)
    g.move_to((p[0], p[1], tcp_z), speed=0.06)
    g.close()
    log("closed width", round(g.width(), 4), "palm clear", world.palm_clear(g))
    tp = g.tcp()[0]
    op, _ = world.pose(A)
    off = [tp[i] - op[i] for i in range(3)]    # TCP relative to the object origin while held
    g.move_to((tp[0], tp[1], tp[2] + 0.12), speed=0.08)
    op2, _ = world.pose(A)
    held = abs((op2[2] - op[2]) - 0.12) < 0.03
    log("lifted: object dz", round(op2[2] - op[2], 3), "held", held, "width", round(g.width(), 4))
    if not held:
        g.open(width=min(STROKE, w + 0.03))
        g.move_to((tp[0], tp[1], tp[2] + 0.15), speed=0.2)
        return False
    fp, _ = world.pose(FRAME)
    goal = [fp[0] + (xy[0] + xy[2]) / 2, fp[1] + (xy[1] + xy[3]) / 2, fp[2] + (zr[0] + zr[1]) / 2]
    z_tr = clear_z(g.target_pos, goal, ign)
    cur = g.target_pos
    g.move_to((cur[0], cur[1], max(cur[2], z_tr)), speed=0.12)
    g.move_to((goal[0] + off[0], goal[1] + off[1], max(cur[2], z_tr)), speed=0.12)
    # lower until the object's origin is 1.5 cm above the region centre height, then release
    g.move_to((goal[0] + off[0], goal[1] + off[1], goal[2] + off[2] + 0.06), speed=0.08)
    g.move_to((goal[0] + off[0], goal[1] + off[1], goal[2] + off[2] + 0.015), speed=0.03)
    op3, _ = world.pose(A)
    log("before release object", [round(v, 3) for v in op3], "goal", [round(v, 3) for v in goal])
    g.open(width=min(STROKE, g.width() + 0.012))
    g.wait(0.3)
    tp = g.tcp()[0]
    g.move_to((tp[0], tp[1], tp[2] + 0.15), speed=0.1)
    g.wait(1.0)
    ok = in_region()
    op4, _ = world.pose(A)
    log("after release object", [round(v, 3) for v in op4], "in region:", ok)
    return ok


for k in range(int(os.environ.get("L2_ATTEMPTS", "3"))):
    if attempt(k):
        break
