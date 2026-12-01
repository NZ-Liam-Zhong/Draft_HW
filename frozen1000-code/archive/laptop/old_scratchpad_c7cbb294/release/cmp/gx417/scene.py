# SPDX-License-Identifier: Apache-2.0
"""egoinfinity__GX011417_5238ab1466f4: flip an upside-down roller unit, tuck an LED module's battery and leads
into its central slot and seat the display board on the housing.

World frame (cell "void"): z up, conveyor belt top at z = 0.75 m; x = right in the clip's top-down view,
y = up in the clip (away from the worker). The worker (and the robot) stand at -y.

roller_unit_1 body frame ("frame"): origin at the centre of the central slot, slot floor top z = -0.0140,
housing top face z = +0.0115, unit bottom z = -0.085, pad tops z = +0.025.
module_bay (task.json) = x +-0.016, y +-0.026, z -0.015 .. +0.012 in that frame.

GOAL = True builds the goal state (unit upright, board snapped at `mated`, battery in the bay, leads routed in the
bay with slack) so it can be settled and checked; delivery is GOAL = False.
"""

import math
import os
from dataclasses import replace

import robosimstudio as rss
from robosimstudio.core.render.room import LAB

import parts

from pathlib import Path

GOAL = os.environ.get("RSS_GOAL", "0") == "1" or (Path(__file__).resolve().parent / "GOAL").exists()

Z0 = 0.75  # conveyor belt top
BLACK = (0.012, 0.012, 0.014)
DRUM = (0.07, 0.072, 0.075)
RIB = (0.035, 0.036, 0.038)
GREEN_BELT = (0.04, 0.30, 0.20)
PCB = (0.08, 0.45, 0.22)
LCD = (0.88, 0.90, 0.95)
POUCH = (0.85, 0.72, 0.25)
RED = (0.80, 0.08, 0.06)
WIRE_BLACK = (0.04, 0.04, 0.04)

physics = rss.MUJOCO_500HZ
scene = rss.Scene(
    cell="void",
    name="egoinfinity__GX011417_5238ab1466f4",
    physics=physics,
    render=replace(LAB, scenery="", light_direction=(0.2, 0.3, -1), key_intensity=1.0, ambient=(0.6, 0.6, 0.6),
                   background=(0.30, 0.28, 0.24)),
)


def yaw(a):
    return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))


# ---------------------------------------------------------------- the room, the conveyor and the robot
scene.add(rss.slab(name="floor", half=(3, 3, 0.005), at=(0, 0, -0.006), color=(0.14, 0.24, 0.19)))
# Wooden rack beams on the floor beyond the belt (top right of the clip), seen far below the belt.
for k, (x, y, a) in enumerate([(0.85, 0.80, 0.5), (1.05, 0.72, 0.5), (0.95, 0.95, -0.9)]):
    scene.add(rss.slab(name=f"rack_beam_{k}", half=(0.30, 0.03, 0.03), at=(x, y, 0.40) + yaw(a), color=(0.55, 0.36, 0.20)))
CONV_YAW = -0.17
scene.add(rss.slab(name="conveyor_belt", half=(1.4, 0.36, 0.03), at=(0.0, 0.12, Z0 - 0.03) + yaw(CONV_YAW),
                   color=GREEN_BELT))
for k, dy in enumerate((-0.375, 0.375)):
    c, s = math.cos(CONV_YAW), math.sin(CONV_YAW)
    scene.add(rss.slab(name=f"conveyor_rail_{k}", half=(1.4, 0.015, 0.02),
                       at=(-s * dy, 0.12 + c * dy, Z0 - 0.01) + yaw(CONV_YAW), color=(0.72, 0.74, 0.74)))
scene.add(rss.slab(name="conveyor_frame", half=(1.4, 0.40, 0.33), at=(0.0, 0.12, 0.36) + yaw(CONV_YAW),
                   color=(0.45, 0.47, 0.47)))
# Worker's wooden ledge in front of the belt (bottom of the clip) carrying the parts tray and the carton.
scene.add(rss.slab(name="work_ledge", half=(0.55, 0.16, 0.02), at=(-0.55, -0.52, Z0 - 0.04), color=(0.62, 0.47, 0.30)))
scene.add(rss.slab(name="robot_stand", half=(0.28, 0.14, 0.0275), at=(0.32, -0.57, Z0 - 0.0275), color=(0.25, 0.26, 0.27)))
scene.add(rss.robot("yam_bimanual", at=(0.32, -0.60, Z0, 0, 0, 0.70710678, 0.70710678)))

# ---------------------------------------------------------------- roller unit (free, compound)
ROLLER_PARTS = ([
    # the two foot pads (big rounded rectangles on top when upright), z -0.020 .. +0.025
    ("pad_l", (0.075, 0.11, 0.0225), (-0.1205, 0, 0.0025), BLACK),
    ("pad_r", (0.075, 0.11, 0.0225), (0.1205, 0, 0.0025), BLACK),
    # central housing with its open slot: floor block + 4 walls (slot x +-0.016, y +-0.026, floor z -0.0140)
    ("housing_floor", (0.045, 0.065, 0.0155), (0, 0, -0.0295), BLACK),
    ("housing_wall_xn", (0.0145, 0.065, 0.0135), (-0.0305, 0, -0.002), BLACK),
    ("housing_wall_xp", (0.0145, 0.065, 0.0135), (0.0305, 0, -0.002), BLACK),
    ("housing_wall_yn", (0.016, 0.0195, 0.0135), (0, -0.0455, -0.002), BLACK),
    ("housing_wall_yp", (0.016, 0.0195, 0.0135), (0, 0.0455, -0.002), BLACK),
    # drum contact boxes, each inscribed in its (visual) drum cylinder: the unit stands on them upright
    ("drum_box_ln", (0.064, 0.0146, 0.0306), (-0.1205, -0.055, -0.054), DRUM),
    ("drum_box_lp", (0.064, 0.0146, 0.0306), (-0.1205, 0.055, -0.054), DRUM),
    ("drum_box_rn", (0.064, 0.0146, 0.0306), (0.1205, -0.055, -0.054), DRUM),
    ("drum_box_rp", (0.064, 0.0146, 0.0306), (0.1205, 0.055, -0.054), DRUM),
    # pad top faces: slightly raised dark-grey cover plates (visual only)
    ("pad_top_l", (0.068, 0.103, 0.0008), (-0.1205, 0, 0.0253), (0.035, 0.035, 0.04), False),
    ("pad_top_r", (0.068, 0.103, 0.0008), (0.1205, 0, 0.0253), (0.035, 0.035, 0.04), False),
    # drum end brackets and the handle posts at the far side (visual only)
    ("bracket_l", (0.004, 0.10, 0.02), (-0.1935, 0, -0.04), BLACK, False),
    ("bracket_r", (0.004, 0.10, 0.02), (0.1935, 0, -0.04), BLACK, False),
    ("bracket_c", (0.04, 0.10, 0.015), (0, 0, -0.06), BLACK, False),
    ("post_l", (0.011, 0.011, 0.030), (-0.10, 0.122, -0.03), BLACK, False),
    ("post_r", (0.011, 0.011, 0.030), (0.10, 0.122, -0.03), BLACK, False),
], [
    # four ribbed drums under the pads (on top when the unit is upside down)
    ("drum_ln", 0.034, 0.066, (-0.1205, -0.055, -0.054), DRUM, "X"),
    ("drum_lp", 0.034, 0.066, (-0.1205, 0.055, -0.054), DRUM, "X"),
    ("drum_rn", 0.034, 0.066, (0.1205, -0.055, -0.054), DRUM, "X"),
    ("drum_rp", 0.034, 0.066, (0.1205, 0.055, -0.054), DRUM, "X"),
] + [  # raised grip ribs round each drum (the clip's wavy tread), visual only
    (f"rib_{i}_{j}", 0.0352, 0.0018, (cx + dx, cy, -0.054), RIB, "X")
    for i, (cx, cy) in enumerate([(-0.1205, -0.055), (-0.1205, 0.055), (0.1205, -0.055), (0.1205, 0.055)])
    for j, dx in enumerate((-0.05, -0.03, -0.01, 0.01, 0.03, 0.05))
])
ROLLER = parts.write("roller_unit", 1.6, *ROLLER_PARTS)
# Upright the unit stands on the drum boxes (bottom z -0.0846; the visual drums dip 3.4 mm below that).

UNIT_XY = (0.26, 0.30)
UNIT_YAW = -0.25  # the unit lies turned along the belt in the first frame
if GOAL:
    UNIT_POSE = (0.20, 0.01, Z0 + 0.0851)
    UNIT_Q = (0.0, 0.0, 0.0, 1.0)
else:  # upside down, resting on its pad tops
    UNIT_POSE = (UNIT_XY[0], UNIT_XY[1], Z0 + 0.0255)
    UNIT_Q = (math.cos(UNIT_YAW / 2), math.sin(UNIT_YAW / 2), 0.0, 0.0)  # yaw * (180 deg about x)
scene.add(rss.body(name="roller_unit_1", asset=ROLLER, at=UNIT_POSE, quat=UNIT_Q, friction=0.6))

# ---------------------------------------------------------------- LED module: board + pouch battery + two leads
BOARD_H = (0.021, 0.016, 0.004)
BOARD = parts.write("led_board", 0.012, [
    ("pcb_body", BOARD_H, (0, 0, 0), PCB),
    ("lcd", (0.016, 0.007, 0.0006), (0, 0.002, 0.0046), LCD, False),
    ("button", (0.003, 0.003, 0.0006), (0, -0.010, 0.0046), (0.15, 0.30, 0.85), False),
], body="led_module_1")
BATT_H = (0.010, 0.014, 0.0025)
BATT = parts.write("pouch_battery", 0.008, [
    ("pouch", BATT_H, (0, 0, 0), POUCH),
    ("label", (0.008, 0.010, 0.0003), (0, 0.001, 0.0027), (0.92, 0.92, 0.90), False),
], body="led_module_1_battery")
MATED = (0.0, 0.0, 0.0168, 0.0, 0.0, 0.0, 1.0)  # board on the housing, in roller_unit_1's frame

# Solder points: board local (+-0.006, -0.0168, -0.0034) (just off its -y edge, low);
# battery terminals: battery local (+-0.006, -0.0148, 0) (just off its -y edge).
LEAD_X = {"led_module_1_wires_comp": 0.006, "led_module_1_return_wire": -0.006}
LEAD_COLOR = {"led_module_1_wires_comp": RED, "led_module_1_return_wire": WIRE_BLACK}
LEAD_R = 0.0007
LEAD_SEG = 9


def resample(pts, n):
    """n+1 nodes evenly spaced along the polyline pts."""
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    out = []
    for i in range(n + 1):
        s = L[-1] * i / n
        k = max(j for j in range(len(pts) - 1) if L[j] <= s + 1e-12) if s < L[-1] else len(pts) - 2
        t = (s - L[k]) / (L[k + 1] - L[k])
        out.append(tuple(pts[k][d] + (pts[k + 1][d] - pts[k][d]) * t for d in range(3)))
    return out, L[-1]


def goal_lead(x):
    """Goal route in the unit frame: from the solder point down the slot's -y end, along the floor, to the terminal."""
    return [(x, -0.0168, 0.0134), (x, -0.022, 0.004), (x, -0.022, -0.007), (x, -0.015, -0.0120),
            (x, -0.0048, -0.0110)]


GOAL_LEN = resample(goal_lead(0.006), LEAD_SEG)[1]

if GOAL:
    ux, uy, uz = UNIT_POSE
    board_at = (ux + MATED[0], uy + MATED[1], uz + MATED[2])
    board_q = (0.0, 0.0, 0.0, 1.0)
    batt_at = (ux, uy + 0.010, uz - 0.0110)
    batt_q = (0.0, 0.0, 0.0, 1.0)
    leads = {n: [(ux + p[0], uy + p[1], uz + p[2]) for p in goal_lead(x)] for n, x in LEAD_X.items()}
else:
    # The board lies LCD-down on the belt UNDER the upside-down unit's housing, square to the unit and 3.7 mm off
    # its `mated` pose (pos_tol 2 mm: it reads separate). The leads run out from under the housing's -y end
    # (unit frame) along the belt in gentle arcs to the battery lying beyond the unit.
    # (Isaac's mated self-check teleports only the board to `mated`; the soldered leads must then stretch
    # millimetres, not the 0.5 m they did with the module on the open belt.)
    def qrot(q, v):
        x, y, z, w = q
        tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
        return (v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx)

    ux, uy, uz = UNIT_POSE
    board_z = Z0 + BOARD_H[2] + 0.0005
    board_at = (ux, uy, board_z)  # unit-frame (0, 0, uz - board_z) = (0, 0, 0.0205): mated is 0.0168
    board_q = UNIT_Q
    d = qrot(UNIT_Q, (0.0, -1.0, 0.0))  # the board's local -y in the world (horizontal)
    side_w = qrot(UNIT_Q, (1.0, 0.0, 0.0))  # the board's local +x in the world
    chord = 0.028
    zb = Z0 + BATT_H[2] + 0.0005
    batt_at = (ux + d[0] * (0.0168 + chord + 0.0148), uy + d[1] * (0.0168 + chord + 0.0148), zb)
    ang = math.atan2(d[1], d[0])  # battery local -y must point back at the board: local +y along d
    batt_q = yaw(ang - math.pi / 2)
    zl = Z0 + LEAD_R + 0.0005
    leads = {}
    for n, x in LEAD_X.items():
        sp = tuple(board_at[i] + qrot(UNIT_Q, (x, -0.0168, -0.0034))[i] for i in range(3))  # solder point
        bl = qrot(batt_q, (x, -0.0148, 0.0))
        tp = (batt_at[0] + bl[0], batt_at[1] + bl[1], batt_at[2])  # terminal
        ow = qrot(UNIT_Q, (x, 0.0, 0.0))
        on = math.hypot(ow[0], ow[1]) or 1.0
        out = (ow[0] / on, ow[1] / on)  # bulge away from the board's centre line
        best = None
        for i in range(400):
            h = i * 0.0001
            pts = []
            for k in range(41):
                t = k / 40
                b = h * math.sin(math.pi * t)
                z = sp[2] + (tp[2] - sp[2]) * min(1.0, t * 4)  # drops to the belt within the first quarter
                pts.append((sp[0] + (tp[0] - sp[0]) * t + out[0] * b, sp[1] + (tp[1] - sp[1]) * t + out[1] * b,
                            max(z, zl)))
            L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            if best is None or abs(L - GOAL_LEN) < abs(best[0] - GOAL_LEN):
                best = (L, pts)
        leads[n] = best[1]

scene.add(rss.body(name="led_module_1", asset=BOARD, at=board_at, quat=board_q, friction=0.6))
scene.add(rss.body(name="led_module_1_battery", asset=BATT, at=batt_at, quat=batt_q, friction=0.6))
for n, pts in leads.items():
    nodes, _ = resample(pts, LEAD_SEG)
    scene.add(rss.rod(name=n, nodes=tuple(nodes), segments=LEAD_SEG, radius=LEAD_R,
                      attach=(("start", "led_module_1"), ("end", "led_module_1_battery")),
                      young_modulus=5e6, density=1500, bend_ke=0.0005, contact_gap=0.0005,
                      color=LEAD_COLOR[n], allow_grasp_latch=False, filter_fingertip_scenery=False))

scene.add(rss.snap("display_mount", "roller_unit_1/frame", "led_module_1", break_force=6.0,
                   **({"state": "snapped"} if GOAL else {"state": "separate"}), mated=MATED))

# ---------------------------------------------------------------- spare module tray (lower left) and carton
scene.add(rss.slab(name="spare_tray", half=(0.17, 0.15, 0.004), at=(-0.80, -0.50, Z0 - 0.016),
                   color=(0.80, 0.82, 0.84)))
SPARE = parts.write("spare_module", 0.02, [
    ("pcb_body", (0.016, 0.011, 0.002), (0, 0, 0), PCB),
    ("lcd", (0.012, 0.006, 0.0005), (0, 0.002, 0.0025), LCD, False),
    ("pouch", (0.006, 0.010, 0.002), (0.024, 0, 0), POUCH),
    ("lead_r", (0.002, 0.0004, 0.0004), (0.017, 0.003, 0), RED, False),
    ("lead_b", (0.002, 0.0004, 0.0004), (0.017, -0.003, 0), WIRE_BLACK, False),
])
SPARES = []
for i in range(5):
    for j in range(4):
        n = f"spare_module_{len(SPARES):02d}"
        scene.add(rss.body(name=n, asset=SPARE, at=(-0.92 + 0.062 * i, -0.62 + 0.065 * j, Z0 - 0.012 + 0.0025),
                           quat=yaw(0.4 * ((i + j) % 3 - 1)), friction=0.6))
        SPARES.append(n)
scene.add(rss.slab(name="carton_base", half=(0.13, 0.12, 0.004), at=(-0.45, -0.52, Z0 - 0.016), color=(0.78, 0.62, 0.42)))
for k, (dx, dy, hx, hy) in enumerate([(-0.13, 0, 0.004, 0.12), (0.13, 0, 0.004, 0.12), (0, -0.12, 0.13, 0.004),
                                      (0, 0.12, 0.13, 0.004)]):
    scene.add(rss.slab(name=f"carton_wall_{k}", half=(hx, hy, 0.02), at=(-0.45 + dx, -0.52 + dy, Z0 - 0.0),
                       color=(0.70, 0.55, 0.36)))
scene.add(rss.slab(name="carton_phone", half=(0.045, 0.08, 0.004), at=(-0.47, -0.50, Z0 - 0.008),
                   color=(0.06, 0.06, 0.07)))

# ---------------------------------------------------------------- background units (never touched: static)
for k, (x, y, a) in enumerate([(0.62, -0.25, -0.17), (1.06, -0.31, -0.17)]):
    scene.add(rss.articulated(name=f"bg_unit_upright_{k}", asset=ROLLER, at=(x, y, Z0 + 0.0851) + yaw(a), fixed_base=True))
for k, (x, y) in enumerate([(-0.72, 0.45), (-1.14, 0.50)]):
    scene.add(rss.articulated(name=f"bg_unit_flipped_{k}", asset=ROLLER, at=(x, y, Z0 + 0.0255, 1.0, 0.0, 0.0, 0.0),
                       fixed_base=True))

# ---------------------------------------------------------------- cameras
scene.add(rss.CameraSpec(name="clip", width=960, height=540, fov_y=68, eye=(0.0, -0.02, Z0 + 0.78),
                         look_at=(0.0, 0.0, Z0), up=(0, 1, 0)))
scene.add(rss.CameraSpec(name="side", width=960, height=540, fov_y=50, eye=(0.75, -0.75, 1.25),
                         look_at=(0.1, 0.1, 0.78)))
scene.add(rss.CameraSpec(name="bay", width=960, height=540, fov_y=40, eye=(0.45, -0.30, 1.05),
                         look_at=(0.2, 0.1, 0.78) if not GOAL else (0.20, 0.01, 0.83)))
FREE = ["roller_unit_1", "led_module_1", "led_module_1_battery", "led_module_1_wires_comp",
        "led_module_1_return_wire"] + SPARES
