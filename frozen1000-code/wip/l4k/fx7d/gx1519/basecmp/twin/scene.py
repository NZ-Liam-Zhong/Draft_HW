# SPDX-License-Identifier: Apache-2.0
"""egoinfinity__GX011519_24339eb3df01__claude: stamping DESLON warranty cards with a red self-inking stamp.

Frame: cell 'void' (z is height above the floor). The green conveyor workbench top is at z=0.75; its near
(operator) edge runs along +x at y=0, the bench extends to +y. The operator (and the YAM) sit at y<0.
Method: examples/live/AGENTS.md.
"""

import math
from dataclasses import replace

import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from pathlib import Path
from robosimstudio_materials.cloth import ClothSpec, ClothMaterialSpec

ASSETS = Path(__file__).resolve().parent / "assets"

Z = 0.75  # workbench top
GREEN = (0.03, 0.30, 0.12)
WHITE = (0.93, 0.93, 0.91)
GRAY_BOOK = (0.42, 0.42, 0.43)
RED = (0.75, 0.04, 0.05)
NAVY = (0.06, 0.08, 0.17)


def yaw(a):
    return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))


physics = rss.MUJOCO_500HZ.with_backend("cloth", rss.backend("vbd", iterations=12, particle_self_contact_radius=0.0011, particle_self_contact_margin=0.0017))
physics = physics.with_backend("*", rss.backend("mujoco", use_mujoco_cpu=True, use_mujoco_contacts=True, nconmax=4096, njmax=16384))
physics = replace(physics, coupling=rss.coupler("one_way"))
scene = rss.Scene(
    cell="void",
    name="egoinfinity__GX011519_24339eb3df01__claude",
    physics=physics,
    render=replace(LAB, scenery="", key_intensity=1.3, ambient=(0.8, 0.8, 0.8), background=(0.5, 0.5, 0.5)),
)

FREE = []

# ---------------------------------------------------------------- robot, where the operator sits
scene.add(rss.robot("yam_bimanual", at=(0.08, -0.62, 0.75, 0, 0, 0.70710678, 0.70710678)))
scene.add(rss.slab(name="robot_stand", half=(0.40, 0.13, 0.035), at=(0.08, -0.63, 0.715), color=(0.2, 0.22, 0.23)))
scene.add(rss.slab(name="robot_stand_post", half=(0.05, 0.05, 0.34), at=(0.08, -0.63, 0.34), color=(0.2, 0.22, 0.23)))

# ---------------------------------------------------------------- environment
scene.add(rss.slab(name="floor_1", half=(3.0, 3.0, 0.005), at=(0, 0, -0.005), color=(0.42, 0.41, 0.39)))
scene.add(rss.slab(name="wall_back_1", half=(3.0, 0.02, 1.5), at=(0, 1.6, 1.5), color=(0.78, 0.79, 0.80)))
scene.add(rss.slab(name="wall_left_1", half=(0.02, 3.0, 1.5), at=(-2.0, 0, 1.5), color=(0.76, 0.77, 0.78)))

# ---------------------------------------------------------------- workbench (green PVC conveyor table)
scene.add(rss.slab(name="workbench_1", half=(0.90, 0.50, 0.02), at=(0.0, 0.50, Z - 0.02), color=GREEN, friction=0.6))
scene.add(rss.slab(name="workbench_edge", half=(0.90, 0.006, 0.022), at=(0.0, -0.006, Z - 0.022), color=(0.88, 0.88, 0.86)))
# aluminium guide rail along the conveyor belt; it bends away to the right as the real bench curves
scene.add(rss.slab(name="workbench_rail", half=(0.60, 0.015, 0.012), at=(-0.30, 0.59, Z + 0.012), color=(0.70, 0.72, 0.73)))
for k in range(10):  # the bend as short segments (a slab cannot be turned)
    scene.add(rss.slab(name=f"workbench_rail_bend_{k}", half=(0.033, 0.015, 0.012), at=(0.333 + 0.066 * k, 0.575 - 0.0325 * k, Z + 0.012), color=(0.70, 0.72, 0.73)))
for i, x in enumerate((-0.85, 0.85)):
    for j, y in enumerate((0.04, 0.96)):
        scene.add(rss.slab(name=f"workbench_leg_{i}{j}", half=(0.02, 0.02, (Z - 0.04) / 2), at=(x, y, (Z - 0.04) / 2), color=(0.6, 0.62, 0.63)))

# ---------------------------------------------------------------- the stamp (self-inking, spring plunger)
SX, SY = 0.15, 0.04
FOOT_HH = 0.006
BODY_HH = 0.035
scene.add(rss.cylinder(name="stamp_1", radius=0.028, half_height=BODY_HH, at=(SX, SY, Z + 2 * FOOT_HH + BODY_HH), mass=0.12, color=RED, friction=0.7))
# The spring-loaded die/foot under the housing: pressing the stamp onto a card pushes it up into the housing.
scene.add(rss.cylinder(name="stamp_1_plunger", radius=0.026, half_height=FOOT_HH, at=(SX, SY, Z + FOOT_HH), mass=0.02, color=(0.85, 0.80, 0.80), friction=0.7))
scene.add(rss.button("stamp_press", "stamp_1_plunger", on="stamp_1", travel=0.010, press_force=12.0, axis=(0.0, 0.0, 1.0)))
scene.add(rss.latch("stamp_impressions", button="stamp_press", states=("even_presses", "odd_presses")))
FREE += ["stamp_1", "stamp_1_plunger"]
scene.add(rss.cylinder(name="stamp_cap_1", radius=0.031, half_height=0.02, at=(0.335, 0.285, Z + 0.02), mass=0.02, color=RED, friction=0.6))
FREE.append("stamp_cap_1")

# ---------------------------------------------------------------- cards
CARD = (0.025, 0.035, 0.0005)  # 50 x 70 mm, 1 mm card stock
CARD_M = 0.003
STAMPED_FIN = Finish(roughness=0.8, texture=str(ASSETS / "card_stamped.png"), uv_scale=(1 / 0.05, 1 / 0.07), uv_offset=(0.5, 0.5))
CARD_FIN = Finish(roughness=0.8, texture=str(ASSETS / "card_label.png"), uv_scale=(1 / 0.05, 1 / 0.07), uv_offset=(0.5, 0.5))
scene.add(rss.box(name="card_1", half=CARD, at=(0.08, 0.10, Z + CARD[2]), quat=yaw(-0.10), mass=CARD_M, color=WHITE, friction=0.5, finish=CARD_FIN))
FREE.append("card_1")
# unstamped_stack_1: 10 cards; its top card is card_2.
STX, STY = 0.05, 0.19
for k in range(10):
    name = "card_2" if k == 9 else f"unstamped_stack_1_{k:02d}"
    scene.add(rss.box(name=name, half=CARD, at=(STX + 0.0006 * (k % 3), STY, Z + CARD[2] * (2 * k + 1)), quat=yaw(-0.08), mass=CARD_M, color=WHITE, friction=0.5, finish=CARD_FIN))
    FREE.append(name)
scene.add(rss.box(name="card_loose_1", half=CARD, at=(-0.04, 0.16, Z + CARD[2]), quat=yaw(-0.18), mass=CARD_M, color=WHITE, friction=0.5, finish=CARD_FIN))
FREE.append("card_loose_1")
# stamped_pile_1: finished cards on the right (two already stamped); its top card is the pile's reference.
PILE = (0.46, 0.245)
for k in range(2):
    name = "stamped_pile_1" if k == 1 else "stamped_pile_1_base"
    scene.add(rss.box(name=name, half=CARD, at=(PILE[0], PILE[1], Z + CARD[2] * (2 * k + 1)), quat=yaw(0.25 + 0.05 * k), mass=CARD_M, color=(1, 1, 1), friction=0.5, finish=STAMPED_FIN))
    FREE.append(name)
scene.add(rss.box(name="stamped_card_loose", half=CARD, at=(0.47, 0.15, Z + CARD[2]), quat=yaw(0.30), mass=CARD_M, color=(1, 1, 1), friction=0.5, finish=STAMPED_FIN))
FREE.append("stamped_card_loose")

# test sheet with stamp trials, two black tags on it, and a pink pencil
scene.add(rss.box(name="test_sheet", half=(0.075, 0.105, 0.0003), at=(0.31, 0.13, Z + 0.0003), quat=yaw(0.35), mass=0.005, color=(1, 1, 1), friction=0.5, finish=Finish(roughness=0.85, texture=str(ASSETS / "test_sheet_marks.png"), uv_scale=(1 / 0.15, 1 / 0.21), uv_offset=(0.5, 0.5))))
FREE.append("test_sheet")
for k in range(2):
    scene.add(rss.box(name=f"black_tag_{k}", half=(0.022, 0.03, 0.0005), at=(0.315 + 0.008 * k, 0.14 + 0.004 * k, Z + 0.0006 + 0.0005 + 0.001 * k), quat=yaw(0.3 + 0.15 * k), mass=0.002, color=(0.06, 0.06, 0.07), friction=0.5))
    FREE.append(f"black_tag_{k}")
scene.add(rss.box(name="pink_pencil", half=(0.0035, 0.085, 0.0035), at=(0.40, 0.19, Z + 0.0035), quat=yaw(-0.23), mass=0.006, color=(0.92, 0.45, 0.55), friction=0.6))
FREE.append("pink_pencil")

# ---------------------------------------------------------------- DESLON instruction booklets (gray)
BOOK = (0.037, 0.057, 0.001)
BOOK_FIN = Finish(roughness=0.7, texture=str(ASSETS / "booklet_cover.png"), uv_scale=(1 / 0.074, 1 / 0.114), uv_offset=(0.5, 0.5))


def booklet_stack(prefix, n, x, y, a, fan):
    for k in range(n):
        name = f"{prefix}_{k + 1:02d}"
        scene.add(rss.box(name=name, half=BOOK, at=(x + fan[0] * k, y + fan[1] * k, Z + BOOK[2] * (2 * k + 1) + 0.0003 * k), quat=yaw(a), mass=0.008, color=(1, 1, 1), friction=0.5, finish=BOOK_FIN))
        FREE.append(name)


booklet_stack("manual_left", 12, -0.28, 0.15, -0.15, (-0.003, -0.0015))
booklet_stack("manual_right", 14, 0.29, 0.44, 0.10, (-0.0012, 0.0008))
booklet_stack("manual_far_right", 5, 0.56, 0.17, 0.35, (0.001, 0.001))


# two yellow rubber bands lying flat (rigid thin rings; a closed elastic loop is not a library kind)
for k, (x, y) in enumerate(((-0.40, 0.11), (-0.21, 0.35))):
    scene.add(rss.body(name=f"rubber_band_{k}", asset=str(ASSETS / "rubber_band.obj"), at=(x, y, Z + 0.0009), mass=0.001, color=(0.85, 0.70, 0.15), friction=0.8))
    FREE.append(f"rubber_band_{k}")

# ---------------------------------------------------------------- loose tag pile (from the opened tag bag)
TAG = (0.024, 0.035, 0.0006)
# a jumbled heap: three piles of tags, each tag turned a different way about its pile's centre
HEAPS = ((-0.055, 0.40), (0.035, 0.375), (0.015, 0.455))
for k in range(20):
    i, j = k % 3, k // 3
    hx_, hy_ = HEAPS[i]
    scene.add(rss.box(name=f"tag_{k:02d}", half=TAG, at=(hx_ + 0.004 * ((k * 3) % 3 - 1), hy_ + 0.004 * ((k * 5) % 3 - 1), Z + TAG[2] * (2 * j + 1) + 0.0002 * j), quat=yaw(0.35 * ((k * 7) % 5 - 2)), mass=0.002, color=(0.08, 0.08, 0.09) if k % 2 else WHITE, friction=0.5))
    FREE.append(f"tag_{k:02d}")


# ---------------------------------------------------------------- gray fabric drawstring pouch (cloth), top left
FABRIC = ClothMaterialSpec(tri_ke=1e4, tri_ka=1e4, tri_kd=0.02, edge_ke=0.0002, edge_kd=0.001, areal_density=0.22, particle_radius=0.0011, friction=0.5, contact_ke=1e4, contact_kd=10, zero_rest_angle=False)
scene.add(ClothSpec(name="gray_fabric_pouch", mesh="grid", size=(0.26, 0.20), cells=(13, 10), pose=(-0.76, 0.15, Z + 0.0025), quat=yaw(-0.35), material=FABRIC, color=(0.55, 0.55, 0.56), settle_frames=60, settle_substeps=10))
FREE.append("gray_fabric_pouch")



# ---------------------------------------------------------------- floor bin with twelve navy pouches
BX, BY = -0.42, -0.21
BH = 0.11  # bin wall half height
scene.add(rss.slab(name="pouch_bin_1", half=(0.20, 0.22, 0.004), at=(BX, BY, 0.45), color=(0.75, 0.75, 0.72)))
for nm, at, half in (("w", (BX - 0.204, BY, 0.45 + BH), (0.004, 0.22, BH)), ("e", (BX + 0.204, BY, 0.45 + BH), (0.004, 0.22, BH)),
                     ("n", (BX, BY + 0.224, 0.45 + BH), (0.208, 0.004, BH)), ("s", (BX, BY - 0.224, 0.45 + BH), (0.208, 0.004, BH))):
    scene.add(rss.slab(name=f"pouch_bin_1_{nm}", half=half, at=at, color=(0.80, 0.80, 0.78)))
scene.add(rss.slab(name="pouch_bin_1_stand", half=(0.20, 0.22, 0.223), at=(BX, BY, 0.223), color=(0.45, 0.40, 0.33)))
POUCH = (0.085, 0.065, 0.045)
k = 0
for layer in range(2):
    for i in range(2):
        for j in range(3):
            k += 1
            name = f"blue_pouch_{k:02d}"
            scene.add(rss.box(name=name, half=POUCH, at=(BX - 0.095 + 0.19 * i, BY - 0.14 + 0.14 * j, 0.454 + POUCH[2] + layer * (2 * POUCH[2] + 0.002)), mass=0.15, color=(1, 1, 1), friction=0.6, finish=Finish(roughness=0.5, texture=str(ASSETS / "pouch_strap.png"), uv_scale=(1 / 0.17, 1 / 0.13), uv_offset=(0.5, 0.5))))
            FREE.append(name)

# ---------------------------------------------------------------- camera: the operator's head camera
scene.add(rss.CameraSpec(name="ego", width=1280, height=720, fov_y=50, eye=(-0.06, -0.10, 1.40), look_at=(-0.03, 0.12, 0.75), up=(-0.42, 0.91, 0.0)))
scene.add(rss.CameraSpec(name="side", width=1280, height=720, fov_y=50, eye=(1.3, -1.1, 1.4), look_at=(0.0, 0.1, 0.75)))
