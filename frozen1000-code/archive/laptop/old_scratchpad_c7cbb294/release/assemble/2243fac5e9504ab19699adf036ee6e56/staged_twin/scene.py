# SPDX-License-Identifier: Apache-2.0
"""Clip bagging twin (egoinfinity 2243fac5e9504ab19699adf036ee6e56, benchmark eval_4).

Work-surface frame of bench_075: origin = bench-top centre, robot yam_bimanual at -x facing +x,
+y = the clip's left. The bench top stands in for the work table (red trim on its front edge).
Bags = rss.bag (two PE film walls sewn at the sides and bottom, the mouth open: an open pocket),
on SuperDex. Clips = free rigid boxes (small flat plastic loops/clips, 0.3 g). The white bin is a
rigid open container (static slabs: the clip never moves it).
"""
import math
from dataclasses import replace

from pathlib import Path

import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.bag import CANVAS

SOFT = rss.backend("superdex", substeps=2, feedback_dv_max=.2)
physics = (rss.SEAL_500HZ
           .with_backend("*", rss.backend("mujoco", use_mujoco_cpu=True, use_mujoco_contacts=True,
                                          enable_multiccd=True, nconmax=8192, njmax=8192))
           .with_backend("bag", SOFT))
scene = rss.Scene(cell="bench_075", name="clip_bagging", physics=physics,
                  render=replace(LAB, scenery="", key_intensity=1.5, ambient=(1.15, 1.15, 1.15)))

# Head camera of the person standing at the near (-x) edge, looking down onto the mat.
scene.add(rss.CameraSpec(name="ego", width=1280, height=720, fov_y=68,
                         eye=(.08, -.04, 1.36), look_at=(.76, .02, .76)))
scene.add(rss.robot("yam_bimanual"))


def q_z(a):
    return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))


rng = np.random.default_rng(2243)
ASSETS = Path(__file__).resolve().parent / "assets"
WHITE = (.93, .93, .90)
MAT_T = .002  # table_mat thickness; its top is the work surface for everything on it
TOP = MAT_T

# ---------------- room, table, mat -----------------
scene.add(rss.slab(name="floor", half=(1.5, 1.5, .005), at=(0, 0, -.755), color=(.55, .55, .55),
                   finish=Finish(roughness=.8)))
scene.add(rss.slab(name="back_wall", half=(.01, 1.0, .7), at=(.36, 0, .25), color=(.66, .80, .90),
                   finish=Finish(roughness=.9)))
# work_table: the bench top; its red cloth trim along the near edge
scene.add(rss.slab(name="work_table", half=(.004, .64, .03), at=(-.302, 0, -.03), color=(.80, .10, .12),
                   finish=Finish(roughness=.9)))
scene.add(rss.slab(name="table_mat", half=(.24, .40, MAT_T / 2), at=(.03, .02, MAT_T / 2), color=(1, 1, 1),
                   finish=Finish(roughness=.6, texture=str(ASSETS / "mat_floral.jpg"), uv_scale=(4, 5))))
# grey EVA foam walls: left one standing along the left table edge, right one at the far right corner
scene.add(rss.slab(name="left_foam_wall", half=(.30, .006, .45), at=(.02, .60, .45), color=(.48, .47, .45),
                   finish=Finish(roughness=.95)))
scene.add(rss.slab(name="right_foam_wall", half=(.15, .006, .35), at=(.20, -.66, .35), color=(.48, .47, .45),
                   finish=Finish(roughness=.95)))
# flattened cardboard box sheet on the right of the table (two layers of carton, 4 mm)
scene.add(rss.slab(name="cardboard_box_sheet", half=(.25, .13, .002), at=(.04, -.47, TOP + .002, *q_z(-.05)),
                   color=(.62, .48, .32), finish=Finish(roughness=.9)))
# white cable along the left side of the table (static scenery, never touched)
pts = [(-.30 + .04 * i, .45 + .015 * math.sin(i * .7)) for i in range(13)]
for i in range(len(pts) - 1):
    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
    ln = math.hypot(x1 - x0, y1 - y0)
    yaw = math.atan2(y1 - y0, x1 - x0)
    scene.add(rss.slab(name=f"white_cable_{i}", half=(ln / 2 + .001, .002, .002),
                       at=((x0 + x1) / 2, (y0 + y1) / 2, .002, *q_z(yaw)), color=(.95, .95, .95)))

# ---------------- white_bin: rigid open storage bin, far left on the mat -----------------
BIN_X, BIN_Y = .10, .23
BW, BD, BH, BT = .36, .26, .10, .006  # interior along y, along x, wall height, wall thickness
scene.add(rss.slab(name="white_bin", half=(BD / 2 + BT, BW / 2 + BT, BT / 2), at=(BIN_X, BIN_Y, TOP + BT / 2),
                   color=WHITE, finish=Finish(roughness=.35)))
for side, dx, dy, hx, hy in [("back", BD / 2 + BT / 2, 0, BT / 2, BW / 2 + BT),
                             ("front", -BD / 2 - BT / 2, 0, BT / 2, BW / 2 + BT),
                             ("left", 0, BW / 2 + BT / 2, BD / 2, BT / 2),
                             ("right", 0, -BW / 2 - BT / 2, BD / 2, BT / 2)]:
    scene.add(rss.slab(name=f"white_bin_{side}", half=(hx, hy, BH / 2), at=(BIN_X + dx, BIN_Y + dy, TOP + BT + BH / 2),
                       color=WHITE, finish=Finish(roughness=.35)))
# rim lip
scene.add(rss.slab(name="white_bin_rim", half=(.003, BW / 2 + BT + .004, .004),
                   at=(BIN_X - BD / 2 - BT - .003, BIN_Y, TOP + BT + BH - .004), color=WHITE))
BIN_FLOOR = TOP + BT
# packed_bags_in_bin: earlier filled bags in rows, the front-left slot left open (static context)
PB = []
for r in range(3):          # rows along x (back three quarters of the bin)
    for c in range(3):      # across y
        if r == 0 and c == 2:
            continue  # the receiving slot: front row, left
        PB.append((BIN_X - BD / 2 + .045 + .085 * r, BIN_Y - BW / 2 + .06 + .12 * c))
for k, (px, py) in enumerate(PB):
    scene.add(rss.slab(name=f"packed_bags_in_bin_{k}", half=(.04, .055, .012), at=(px, py, BIN_FLOOR + .012, *q_z(rng.uniform(-.1, .1))),
                       color=(.85, .55, .75), finish=Finish(roughness=.3, opacity=.6)))

# ---------------- bags: PE film pouches (open pocket, no seal) -----------------
BAG_L, BAG_W = .10, .07   # closed end to mouth, across
film = replace(CANVAS, thickness=.00005, areal_density=.05, shell_young=2e8, shell_poisson=.4,
               particle_radius=.002, friction=.35)
BAG_F = Finish(roughness=.2, opacity=.2, ior=1.49)


def bag(name, x, y, z, yaw, settle=100):
    return scene.add(rss.bag(name=name, size=(BAG_L, BAG_W), cells=(10, 7), at=(x, y, z), quat=q_z(yaw),
                             lip=.01, lip_angle=.35, material=film, mass_damping=5, settle_frames=settle,
                             color=(.95, .96, .97), finish=BAG_F, opacity=.2))


BAG_Z = TOP + .004
# bag_1: in front of the pile, its mouth facing the pile (+x)
bag("bag_1", -.13, .00, BAG_Z, 0.0)
# empty_bag_pile on the right of the mat: a stack of empty film bags. SuperDex does not collide one bag shell with
# another (a bag built 8 mm over another fell through it), so the lower bags of the stack, which the clip never
# touches, are static film sheets stacked flat (empty_bag_pile, 6 bags x 1.5 mm, slightly fanned), and the bags the
# person takes (bag_2, bag_3) lie on the top of the stack, side by side; two more loose bags beside it.
STACK_N, STACK_T = 6, .0015
for i in range(STACK_N):
    scene.add(rss.slab(name="empty_bag_pile" if i == 0 else f"empty_bag_pile_{i}", half=(.080, .056, STACK_T / 2),
                       at=(-.1125 + .002 * (i % 2), -.275 + .0015 * ((i * 7) % 3 - 1), TOP + STACK_T * (i + .5),
                           *q_z(.02 * ((i * 5) % 3 - 1))),
                       color=(.92, .93, .95), finish=Finish(roughness=.15, opacity=.35, ior=1.49)))
STACK_TOP = TOP + STACK_N * STACK_T
for name, x in (("bag_2", -.150), ("bag_3", -.075)):
    bag(name, x, -.275, STACK_TOP + .004, math.pi / 2)
for name, x in (("empty_bag_4", .012), ("empty_bag_5", .087)):
    bag(name, x, -.275, BAG_Z, math.pi / 2)

# ---------------- clip_pile and the three batches: free rigid clips -----------------
COLORS = [(.90, .10, .45), (.70, .15, .65), (.45, .20, .75), (.20, .45, .85), (.98, .50, .10), (.95, .80, .10)]
CLIP_HALF = (.006, .0022, .001)  # 12 x 4.4 x 2 mm flat plastic clip, lies on its broad face
CLIP_MASS = .00015
PX, PY = .07, -.075  # pile centre
spots = []
PITCH = .0145  # > the 12.8 mm diagonal of a clip at any yaw: >= 1.7 mm between clips
for ix in range(-9, 10):
    for iy in range(-9, 10):
        x = PX + ix * PITCH + (PITCH / 2 if iy % 2 else 0)
        y = PY + iy * PITCH
        if ((x - PX) / .125) ** 2 + ((y - PY) / .11) ** 2 > 1:
            continue
        spots.append((x, y))
order = rng.permutation(len(spots))
N_BATCH = 8
batches = {1: [], 2: [], 3: []}
pile = []
for n, k in enumerate(order):
    x, y = spots[k]
    b = n // N_BATCH + 1 if n < 3 * N_BATCH else 0
    name = f"clip_batch_{b}_{len(batches[b])}" if b else f"clip_pile_{len(pile):02d}"
    (batches[b] if b else pile).append(name)
    scene.add(rss.box(name=name, half=CLIP_HALF, at=(x, y, TOP + CLIP_HALF[2] + .0003), quat=q_z(rng.uniform(-math.pi, math.pi)),
                      mass=CLIP_MASS, friction=.5, color=COLORS[int(rng.integers(len(COLORS)))],
                      finish=Finish(roughness=.3)))
CLIP_BATCHES = batches
CLIP_PILE = pile

BUILD = {"use_cuda_graph": False}
