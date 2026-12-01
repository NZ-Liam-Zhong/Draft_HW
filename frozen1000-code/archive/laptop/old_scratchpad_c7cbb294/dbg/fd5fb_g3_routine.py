# Level 2 single operation: crack screw_08 (seated -> threaded) by contact.
# The seated weld (breakTorque 0.05 Nm) is anchored at the screw origin = underside of its 2.3 x 2.3 x 0.8 mm head.
# A closed gripper is placed so the X edge of its pads overhangs only a thin strip at one edge of the head, then
# pressed down briefly: the off-centre normal force (lever ~0.9 mm) tilts the head about the weld anchor -> the
# weld breaks in the loosening sense -> the runtime cracks it to `threaded`. Presses deepen until it cracks.
import os

TIP = 0.015
NAME, MECH = "screw_08", "screw_08_joint"
STRIP = float(os.environ.get("DOAB_STRIP", "0.0005"))      # head strip under the pad (m from the head edge)
DEPTHS = [float(v) for v in os.environ.get("DOAB_DEPTHS", "0.0002,0.0003,0.0004,0.0005,0.0006").split(",")]
SIDES = [float(v) for v in os.environ.get("DOAB_SIDES", "-1,1").split(",")]
PSPEED = float(os.environ.get("DOAB_PSPEED", "0.01"))


def mstate():
    return world.mechanism_state(MECH)


p, q = world.pose(NAME)
yaw = quat_yaw_deg(q)
lo, hi = world.bbox(NAME)
top = hi[2]
log("screw", p, "yaw", yaw, "bbox", lo, hi, "state", mstate())
Q = yaw_quat(yaw)
c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))


def tcp_xy(side):
    # pad x-edge at local x = side*(1.15mm - STRIP): pad body extends outward (away from the head centre)
    lx = side * (0.00115 - STRIP + 0.011)
    return (p[0] + lx * c, p[1] + lx * s)


g.close(force=5, wait=0.6)
log("closed width", g.width())
done = False
for side in SIDES:
    x, y = tcp_xy(side)
    g.move_to((x, y, top + TIP + 0.03), Q, speed=0.15)
    g.move_to((x, y, top + TIP + 0.002), Q, speed=0.03)
    for d in DEPTHS:
        g.move_to((x, y, top + TIP - d), Q, speed=PSPEED)
        g.move_to((x, y, top + TIP + 0.001), Q, speed=0.03)
        world.wait(0.1)
        st = mstate()
        pp, qq = world.pose(NAME)
        log("side", side, "depth", d, "state", st, "screw", pp, "yaw", quat_yaw_deg(qq))
        if st != "seated":
            done = True
            break
    g.move_to((x, y, top + TIP + 0.03), Q, speed=0.05)
    if done:
        break
log("final state", mstate())
