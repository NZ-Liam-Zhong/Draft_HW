# Pick product boxes from the blue bin and place each on top of a basket stock carton, by contact only.
# Transit height is planned with world.path_clear (the scene's own parked YAM arm reaches z~0.8 near the basket).
import os
BOXES = os.environ.get("BOXES", "product_box_05,product_box_07").split(",")
SPOTS = ["basket_stock_01", "basket_stock_02", "basket_stock_05", "basket_stock_06"]

def transit_z(a, b, box, half=(0.1, 0.1, 0.06)):
    ign = ("/World/Doab", world.paths[box])
    for z in (0.72, 0.76, 0.80, 0.90, 1.0, 1.1):
        if world.path_clear((a[0], a[1], z), (b[0], b[1], z), half, ignore=ign):
            return z
    return 1.1

def pick_place(box, spot):
    p, q = world.pose(box)
    yaw = quat_yaw_deg(q)
    lo, hi = world.bbox(box)
    log(box, "at", [round(v, 3) for v in p], "yaw", round(yaw, 1), "top", round(hi[2], 3))
    g.open()
    tz = transit_z(g.target_pos, p, box)  # go over at a clear height, then descend (the palm must touch nothing)
    g.move_to((g.target_pos[0], g.target_pos[1], max(tz, g.target_pos[2])), speed=0.3)
    g.move_to((p[0], p[1], max(tz, g.target_pos[2])), yaw_quat(yaw), speed=0.3)
    g.move_to((p[0], p[1], hi[2] + 0.12), speed=0.4)
    g.move_to((p[0], p[1], p[2] + 0.004), speed=0.1)
    g.close()
    log("closed width", round(g.width(), 4))
    sp, sq = world.pose(spot)
    slo, shi = world.bbox(spot)
    z = transit_z(p, sp, box)
    log("transit z", z)
    g.move_to((p[0], p[1], z), speed=0.15)
    g.move_to((p[0], p[1], z), yaw_quat(quat_yaw_deg(sq)))  # rotate in place first
    g.move_to((sp[0], sp[1], z), speed=0.15)
    half_h = (hi[2] - lo[2]) / 2
    g.move_to((sp[0], sp[1], shi[2] + half_h + 0.004 + 0.01), speed=0.08)
    bp, _ = world.pose(box)
    log("before release box", [round(v, 3) for v in bp], "width", round(g.width(), 4))
    g.open()
    g.move_to((sp[0], sp[1], z), speed=0.2)
    g.wait(1.2)
    bp, bq = world.pose(box)
    region_c, region_h = world.region_world("destination_interior")
    log(box, "final", [round(v, 3) for v in bp], "basket region centre", [round(v, 3) for v in region_c],
        "half", [round(v, 3) for v in region_h], "in destination_interior:", world.in_region(box, "destination_interior"))

for box, spot in zip(BOXES, SPOTS):
    pick_place(box, spot)
g.move_to((g.target_pos[0], g.target_pos[1], 1.0), speed=0.3)
