# SPDX-License-Identifier: Apache-2.0
"""egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba__claude: a real-to-sim twin, rebuilt on the live page on every save. The method: examples/live/AGENTS.md.

Sweep a crumpled tissue into a mini dustpan with a hand broom, on a black marble table (top-down phone clip).
Meshes come from make_assets.py (assets/). Scale: the phone's K (f = 1369 px) and a 15 cm dustpan pan give
0.357 mm/px at the table, the camera ~0.49 m above it. Image up = +x (away from the robot), image left = +y.
"""

import math
from pathlib import Path

import robosimstudio as rss
from robosimstudio_materials.soft import SoftMaterialSpec

HERE = Path(__file__).resolve().parent
A = HERE / "assets"
TOP = 0.020  # the marble table top's height above the bench


def yaw(deg):
    r = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(r), math.cos(r))


scene = rss.Scene(cell="bench_075", name="egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba__claude")
scene.add(rss.robot("yam_bimanual"))

# ---- support: black marble table top (static), texture = bare-marble crop of the first frame
scene.add(rss.body(name="table_1", static=True, at=(0.0, 0.0, TOP), friction=0.5,
                   asset=rss.AssetSpec(path=str(A / "table_top.obj"), texture=str(A / "marble.png"))))

# ---- destination: white plastic mini dustpan with a grey rubber lip (free rigid body; stays put in the clip)
scene.add(rss.body(
    name="dustpan_1",
    asset=rss.AssetSpec(path=str(A / "dustpan.obj"), material_colors=True,
                        collision_paths=tuple(str(A / f"dustpan_col_{k}.obj")
                                              for k in (A / "dustpan_parts.txt").read_text().split())),
    at=(0.190, -0.003, TOP),
    quat=yaw(-9.8),
    mass=0.085,
    friction=0.6,
))

# ---- tool: white plastic hand broom, grey bristles (rigid: the brief lists broom_1_bristles as rigid)
scene.add(rss.body(
    name="broom_1",
    asset=rss.AssetSpec(path=str(A / "broom.obj"), material_colors=True,
                        collision_paths=tuple(str(A / f"broom_col_{k}.obj")
                                              for k in ("bristles", "head", "handle"))),
    at=(-0.028, -0.064, TOP),
    quat=yaw(15.0),
    mass=0.065,
    friction=0.6,
))

# ---- target: crumpled white paper tissue -- a soft tet body with the wad's own twisted, lumpy shape
TISSUE = SoftMaterialSpec(young=1.5e4, poisson=0.25, density=25.0, friction=0.5, stiffness_damping=8.0e-3)
scene.add(rss.SoftSpec(
    name="tissue_1",
    asset=rss.AssetSpec(path=str(A / "tissue.npz")),
    pose=(0.065, 0.038, TOP + 0.002),
    material=TISSUE,
    color=(0.96, 0.96, 0.95),
))

# ---- background: the orange chair seat beside the table's left rim
scene.add(rss.slab(name="chair_seat", half=(0.30, 0.12, 0.006), at=(0.05, 0.358, 0.006), color=(0.85, 0.36, 0.08)))

# ---- the clip's camera: phone looking straight down, portrait 1440x1920, fov_y = 2 atan(960/1369.3)
scene.add(rss.CameraSpec(
    name="clip", width=720, height=960, fx=684.65, fy=684.65, cx=363.3, cy=479.6,
    eye=(0.68, 0.0, 0.75 + TOP + 0.49), look_at=(0.68, 0.0, 0.75 + TOP), up=(1.0, 0.0, 0.0),
))
